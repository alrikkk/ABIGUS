"""Safe validation and streaming retrieval of public GitHub repository ZIP archives."""

import re
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

import httpx

from app.core.container_format import validate_filename

GITHUB_HOST = "github.com"
GITHUB_API_HOST = "api.github.com"
ALLOWED_ARCHIVE_REDIRECT_HOSTS = frozenset(
    {
        "api.github.com",
        "codeload.github.com",
        "objects.githubusercontent.com",
        "github.com",
    }
)
MAX_REDIRECTS = 3

_OWNER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
_REPO_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}$")
_ZIP_MAGIC_PREFIXES = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")


class GitHubImportError(Exception):
    """Error raised when importing a GitHub repository archive fails."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class GitHubRepoRef:
    """Validated public GitHub repository identifier."""

    owner: str
    repo: str

    @property
    def archive_filename(self) -> str:
        return validate_filename(f"{self.owner}-{self.repo}.zip")

    @property
    def zipball_api_url(self) -> str:
        return f"https://{GITHUB_API_HOST}/repos/{self.owner}/{self.repo}/zipball"


def parse_github_repo_url(raw_url: str) -> GitHubRepoRef:
    """Validate and parse a public GitHub repository URL into (owner, repo)."""
    if not isinstance(raw_url, str):
        raise GitHubImportError("Repository URL must be a string", status_code=400)

    cleaned = raw_url.strip()
    if not cleaned:
        raise GitHubImportError("Please enter a GitHub repository URL", status_code=400)

    if any(ord(ch) < 32 or ord(ch) == 127 for ch in cleaned):
        raise GitHubImportError("Repository URL contains invalid characters", status_code=400)

    parsed = urlsplit(cleaned)
    if parsed.scheme.lower() != "https":
        raise GitHubImportError(
            "Only HTTPS GitHub repository URLs are supported (https://github.com/owner/repository)",
            status_code=400,
        )

    if parsed.username is not None or parsed.password is not None:
        raise GitHubImportError("Invalid GitHub repository URL", status_code=400)

    if parsed.port is not None or (parsed.hostname or "").lower() != GITHUB_HOST:
        raise GitHubImportError(
            "URL must point to https://github.com/owner/repository",
            status_code=400,
        )

    if parsed.query or parsed.fragment:
        raise GitHubImportError(
            "Enter a root repository URL without query parameters or fragments",
            status_code=400,
        )

    segments = [segment for segment in parsed.path.split("/") if segment]
    if len(segments) != 2:
        raise GitHubImportError(
            "URL must match https://github.com/owner/repository",
            status_code=400,
        )

    owner, repo = segments
    if repo.endswith(".git") and len(repo) > 4:
        repo = repo[:-4]

    if not _OWNER_RE.match(owner):
        raise GitHubImportError("Invalid GitHub repository owner name", status_code=400)

    if repo in {".", ".."} or not _REPO_RE.match(repo) or ".." in repo:
        raise GitHubImportError("Invalid GitHub repository name", status_code=400)

    repo_ref = GitHubRepoRef(owner=owner, repo=repo)
    # Ensure derived ZIP filename passes ABIGUS filename safety checks.
    _ = repo_ref.archive_filename
    return repo_ref


def _validate_redirect_url(base_url: str, location: str) -> str:
    """Validate that a GitHub redirect stays on HTTPS and an official GitHub archive host."""
    if not location or not location.strip():
        raise GitHubImportError("GitHub returned an empty redirect target", status_code=502)

    resolved = urljoin(base_url, location.strip())
    parsed = urlsplit(resolved)
    hostname = (parsed.hostname or "").lower()

    if (
        parsed.scheme.lower() != "https"
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port is not None
        or hostname not in ALLOWED_ARCHIVE_REDIRECT_HOSTS
    ):
        raise GitHubImportError("GitHub returned an untrusted archive redirect", status_code=502)

    return resolved


def _is_rate_limited(response: httpx.Response) -> bool:
    if response.status_code == 429:
        return True
    if response.status_code == 403:
        remaining = response.headers.get("x-ratelimit-remaining")
        if remaining == "0":
            return True
        if "rate limit" in response.text.lower():
            return True
    return False


async def fetch_github_repo_zip(
    repo_url: str,
    max_bytes: int,
    timeout_seconds: float = 20.0,
    transport: httpx.AsyncBaseTransport | None = None,
) -> tuple[str, bytes]:
    """
    Validate a GitHub repository URL and download its ZIP archive via the GitHub REST API.

    Enforces max_bytes while streaming and validates redirects against an official GitHub allowlist.
    """
    repo_ref = parse_github_repo_url(repo_url)
    target_url = repo_ref.zipball_api_url

    timeout = httpx.Timeout(
        connect=min(5.0, timeout_seconds),
        read=timeout_seconds,
        write=min(5.0, timeout_seconds),
        pool=min(5.0, timeout_seconds),
    )

    api_headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ABIGUS-Repo-Import/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    try:
        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=False,
            transport=transport,
        ) as client:
            for redirect_count in range(MAX_REDIRECTS + 1):
                headers = api_headers if redirect_count == 0 else {"User-Agent": "ABIGUS-Repo-Import/1.0"}

                async with client.stream("GET", target_url, headers=headers) as response:
                    if response.status_code in {301, 302, 303, 307, 308}:
                        if redirect_count >= MAX_REDIRECTS:
                            raise GitHubImportError(
                                "Too many redirects while fetching repository archive",
                                status_code=502,
                            )
                        location = response.headers.get("location", "")
                        target_url = _validate_redirect_url(target_url, location)
                        continue

                    if response.status_code in {403, 429}:
                        await response.aread()
                        if _is_rate_limited(response):
                            raise GitHubImportError(
                                "GitHub API rate limit exceeded. Please try again later.",
                                status_code=429,
                            )
                        raise GitHubImportError(
                            "Repository is private or access was denied by GitHub.",
                            status_code=403,
                        )

                    if response.status_code == 404:
                        raise GitHubImportError(
                            "GitHub repository not found or it may be private.",
                            status_code=404,
                        )

                    if response.status_code == 409:
                        raise GitHubImportError(
                            "This GitHub repository is empty and has no archive to import.",
                            status_code=400,
                        )

                    if response.status_code != 200:
                        raise GitHubImportError(
                            f"GitHub returned status {response.status_code} while fetching the archive.",
                            status_code=502,
                        )

                    content_length_raw = response.headers.get("content-length")
                    if content_length_raw is not None:
                        try:
                            declared_size = int(content_length_raw)
                        except ValueError:
                            declared_size = -1
                        if declared_size > max_bytes:
                            raise GitHubImportError(
                                f"Repository archive exceeds the {max_bytes} byte limit.",
                                status_code=413,
                            )

                    chunks: list[bytes] = []
                    total_bytes = 0

                    async for chunk in response.aiter_bytes():
                        if not chunk:
                            continue
                        total_bytes += len(chunk)
                        if total_bytes > max_bytes:
                            raise GitHubImportError(
                                f"Repository archive exceeds the {max_bytes} byte limit.",
                                status_code=413,
                            )
                        chunks.append(chunk)

                    archive_bytes = b"".join(chunks)
                    if not archive_bytes or not archive_bytes.startswith(_ZIP_MAGIC_PREFIXES):
                        raise GitHubImportError(
                            "GitHub did not return a valid ZIP archive.",
                            status_code=502,
                        )

                    return repo_ref.archive_filename, archive_bytes

    except GitHubImportError:
        raise
    except httpx.TimeoutException as exc:
        raise GitHubImportError(
            "Timed out while downloading the repository archive from GitHub.",
            status_code=504,
        ) from exc
    except httpx.RequestError as exc:
        raise GitHubImportError(
            "Network error while contacting GitHub.",
            status_code=502,
        ) from exc

    raise GitHubImportError("Unable to retrieve repository archive from GitHub.", status_code=502)
