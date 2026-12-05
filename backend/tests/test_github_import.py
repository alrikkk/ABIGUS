import io
import zipfile

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.routes import get_github_transport
from app.core.config import Settings, get_settings
from app.core.github_import import GitHubImportError, parse_github_repo_url
from app.main import create_app


def _make_sample_zip(content: str = "hello from github repo") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        archive.writestr("repo-main/README.md", content)
    return buf.getvalue()


def _create_mock_client(handler, *, max_encode_bytes: int = 1024 * 1024) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(
        max_encode_bytes=max_encode_bytes,
        max_decode_bytes=2 * max_encode_bytes,
        cors_origins=("http://localhost:5173",),
        github_timeout_seconds=5.0,
    )
    app.dependency_overrides[get_github_transport] = lambda: httpx.MockTransport(handler)
    return TestClient(app)


@pytest.mark.parametrize(
    ("url", "expected_owner", "expected_repo"),
    [
        ("https://github.com/octocat/Hello-World", "octocat", "Hello-World"),
        ("https://github.com/octocat/Hello-World/", "octocat", "Hello-World"),
        ("https://github.com/octocat/Hello-World.git", "octocat", "Hello-World"),
        ("  https://github.com/alrikkk/ABIGUS  ", "alrikkk", "ABIGUS"),
    ],
)
def test_parse_valid_github_repo_urls(url, expected_owner, expected_repo):
    ref = parse_github_repo_url(url)
    assert ref.owner == expected_owner
    assert ref.repo == expected_repo
    assert ref.archive_filename == f"{expected_owner}-{expected_repo}.zip"
    assert ref.zipball_api_url == f"https://api.github.com/repos/{expected_owner}/{expected_repo}/zipball"


@pytest.mark.parametrize(
    "bad_url",
    [
        "",
        "   ",
        "http://github.com/octocat/Hello-World",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "https://evil.com/octocat/Hello-World",
        "https://github.com.evil.com/octocat/Hello-World",
        "https://127.0.0.1/octocat/Hello-World",
        "https://localhost/octocat/Hello-World",
        "https://github.com:8080/octocat/Hello-World",
        "https://user:pass@github.com/octocat/Hello-World",
        "https://api.github.com/repos/octocat/Hello-World",
        "https://github.com/octocat",
        "https://github.com/octocat/Hello-World/tree/main",
        "https://github.com/octocat/Hello-World?tab=readme",
        "https://github.com/octocat/Hello-World#readme",
        "https://github.com/../Hello-World",
        "https://github.com/octocat/..",
        "https://github.com/octocat/bad..repo",
        "https://github.com/-badowner/repo",
        "https://github.com/octocat/bad\x00repo",
    ],
)
def test_parse_rejects_invalid_and_malicious_urls(bad_url):
    with pytest.raises(GitHubImportError) as exc_info:
        parse_github_repo_url(bad_url)
    assert exc_info.value.status_code == 400


def test_import_github_zip_handles_redirect_and_preserves_exact_bytes():
    expected_zip = _make_sample_zip("exact bytes preserved")
    requested_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested_urls.append(str(request.url))
        if request.url.host == "api.github.com":
            assert str(request.url) == "https://api.github.com/repos/octocat/Hello-World/zipball"
            return httpx.Response(
                302,
                headers={"Location": "https://codeload.github.com/octocat/Hello-World/legacy.zip/main"},
            )
        if request.url.host == "codeload.github.com":
            return httpx.Response(
                200,
                content=expected_zip,
                headers={"Content-Type": "application/zip"},
            )
        raise AssertionError(f"Unexpected host: {request.url.host}")

    client = _create_mock_client(handler)
    resp = client.post(
        "/api/import/github",
        json={"url": "https://github.com/octocat/Hello-World"},
    )

    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/zip")
    assert resp.headers["x-abigus-filename"] == "octocat-Hello-World.zip"
    assert resp.content == expected_zip
    assert requested_urls == [
        "https://api.github.com/repos/octocat/Hello-World/zipball",
        "https://codeload.github.com/octocat/Hello-World/legacy.zip/main",
    ]


def test_import_github_rejects_unsafe_redirect_target():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            302,
            headers={"Location": "http://169.254.169.254/latest/meta-data/"},
        )

    client = _create_mock_client(handler)
    resp = client.post(
        "/api/import/github",
        json={"url": "https://github.com/octocat/Hello-World"},
    )

    assert resp.status_code == 502
    assert "untrusted" in resp.json()["detail"].lower()


def test_import_github_missing_or_private_repo_returns_404():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"message": "Not Found"})

    client = _create_mock_client(handler)
    resp = client.post(
        "/api/import/github",
        json={"url": "https://github.com/octocat/does-not-exist"},
    )

    assert resp.status_code == 404
    assert "not found" in resp.json()["detail"].lower()


def test_import_github_rate_limit_returns_429():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            headers={"X-RateLimit-Remaining": "0"},
            json={"message": "API rate limit exceeded"},
        )

    client = _create_mock_client(handler)
    resp = client.post(
        "/api/import/github",
        json={"url": "https://github.com/octocat/Hello-World"},
    )

    assert resp.status_code == 429
    assert "rate limit" in resp.json()["detail"].lower()


def test_import_github_rejects_oversized_content_length_and_streaming():
    # Case 1: oversized declared Content-Length
    def handler_header(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"Content-Length": "9999"},
            content=b"PK\x03\x04" + b"0" * 100,
        )

    client_header = _create_mock_client(handler_header, max_encode_bytes=128)
    resp_header = client_header.post(
        "/api/import/github",
        json={"url": "https://github.com/octocat/Hello-World"},
    )
    assert resp_header.status_code == 413

    # Case 2: no Content-Length header, aborted mid-stream when streamed bytes exceed limit
    class ChunkedZipStream(httpx.AsyncByteStream):
        def __init__(self) -> None:
            self.chunks_yielded = 0

        async def __aiter__(self):
            self.chunks_yielded += 1
            yield b"PK\x03\x04" + b"A" * 60
            self.chunks_yielded += 1
            yield b"B" * 60
            self.chunks_yielded += 1
            yield b"C" * 60  # Exceeds 128 bytes; stream must abort before chunk 4
            self.chunks_yielded += 1
            yield b"D" * 5000

    stream = ChunkedZipStream()

    def handler_stream(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=stream)

    client_stream = _create_mock_client(handler_stream, max_encode_bytes=128)
    resp_stream = client_stream.post(
        "/api/import/github",
        json={"url": "https://github.com/octocat/Hello-World"},
    )
    assert resp_stream.status_code == 413
    assert stream.chunks_yielded == 3


def test_import_github_handles_timeout_and_network_errors():
    def handler_timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    def handler_network(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection failed", request=request)

    client_timeout = _create_mock_client(handler_timeout)
    resp_timeout = client_timeout.post(
        "/api/import/github",
        json={"url": "https://github.com/octocat/Hello-World"},
    )
    assert resp_timeout.status_code == 504
    assert "timed out" in resp_timeout.json()["detail"].lower()

    client_network = _create_mock_client(handler_network)
    resp_network = client_network.post(
        "/api/import/github",
        json={"url": "https://github.com/octocat/Hello-World"},
    )
    assert resp_network.status_code == 502
    assert "network error" in resp_network.json()["detail"].lower()


@pytest.mark.parametrize("carrier", ["png", "wav"])
def test_imported_github_zip_encodes_and_recovers_byte_for_byte(carrier):
    expected_zip = _make_sample_zip("round-trip via github import")

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=expected_zip)

    client = _create_mock_client(handler)

    import_resp = client.post(
        "/api/import/github",
        json={"url": "https://github.com/octocat/Hello-World"},
    )
    assert import_resp.status_code == 200
    filename = import_resp.headers["x-abigus-filename"]
    assert filename == "octocat-Hello-World.zip"

    encode_resp = client.post(
        "/api/encode",
        data={"carrier": carrier},
        files={"file": (filename, import_resp.content, "application/zip")},
    )
    assert encode_resp.status_code == 200

    decode_resp = client.post(
        "/api/decode",
        files={"file": (f"carrier.{carrier}", encode_resp.content, "application/octet-stream")},
    )
    assert decode_resp.status_code == 200
    assert decode_resp.content == expected_zip
    assert decode_resp.headers["x-abigus-filename"] == "octocat-Hello-World.zip"
    assert decode_resp.headers["x-abigus-integrity"] == "sha256-verified"
