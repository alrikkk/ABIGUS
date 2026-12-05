"""FastAPI route handlers for ABIGUS encoding, decoding, and discovery."""

import re
from pathlib import Path
from typing import Annotated
from urllib.parse import quote

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from pydantic import BaseModel

from app.core.config import Settings, get_settings
from app.core.container_format import VERSION, validate_filename
from app.core.file_storage import recover_bytes_from_carrier, store_bytes_in_carrier
from app.core.github_import import GitHubImportError, fetch_github_repo_zip
from app.engines.registry import detect_carrier, get_carrier, list_carriers

router = APIRouter(prefix="/api", tags=["abigus"])

UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1 MiB


class PayloadTooLargeError(Exception):
    """Raised when a streamed upload exceeds the configured byte limit."""


class GitHubImportRequest(BaseModel):
    """Request payload for importing a public GitHub repository archive."""

    url: str


def get_github_transport() -> httpx.AsyncBaseTransport | None:
    """Dependency hook allowing tests to inject a mock HTTPX transport."""
    return None


async def _read_upload_bounded(upload: UploadFile, max_bytes: int) -> bytes:
    """Read an UploadFile incrementally while enforcing max_bytes before full allocation."""
    chunks: list[bytes] = []
    total = 0

    while True:
        chunk = await upload.read(UPLOAD_CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise PayloadTooLargeError(
                f"Uploaded file exceeds maximum allowed size of {max_bytes} bytes"
            )
        chunks.append(chunk)

    return b"".join(chunks)


def _content_disposition(filename: str) -> str:
    """Build an injection-safe Content-Disposition attachment header value."""
    safe_name = validate_filename(filename)
    ascii_fallback = re.sub(r'[^A-Za-z0-9._ -]', "_", safe_name).strip(" .") or "download.bin"
    utf8_encoded = quote(safe_name, safe="")
    return f'attachment; filename="{ascii_fallback}"; filename*=UTF-8\'\'{utf8_encoded}'


@router.get("/health")
def health_check() -> dict[str, object]:
    """Confirm the backend service is running."""
    return {
        "status": "ok",
        "service": "abigus",
        "container_version": VERSION,
    }


@router.get("/carriers")
def get_supported_carriers(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, object]:
    """Return metadata about currently supported carrier formats and upload limits."""
    return {
        "max_encode_bytes": settings.max_encode_bytes,
        "max_decode_bytes": settings.max_decode_bytes,
        "carriers": [
            {
                "name": spec.name,
                "display_name": spec.display_name,
                "extension": spec.extension,
                "media_type": spec.media_type,
                "description": spec.description,
            }
            for spec in list_carriers()
        ],
    }


@router.post("/encode")
async def encode_file(
    settings: Annotated[Settings, Depends(get_settings)],
    file: UploadFile = File(...),
    carrier: str = Form(...),
) -> Response:
    """Wrap an uploaded file in an ABIGUS container and encode it into the chosen carrier."""
    try:
        spec = get_carrier(carrier)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must include a filename",
        )

    try:
        original_filename = validate_filename(file.filename)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    try:
        payload_bytes = await _read_upload_bounded(file, settings.max_encode_bytes)
    except PayloadTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=str(exc),
        ) from exc
    finally:
        await file.close()

    if not payload_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file cannot be empty",
        )

    try:
        carrier_bytes = store_bytes_in_carrier(payload_bytes, original_filename, spec.name)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    stem = Path(original_filename).stem or "abigus_payload"
    download_filename = f"{stem}{spec.extension}"

    headers = {
        "Content-Disposition": _content_disposition(download_filename),
        "X-Abigus-Carrier": spec.name,
        "X-Abigus-Filename": quote(download_filename, safe=""),
        "X-Abigus-Original-Filename": quote(original_filename, safe=""),
        "X-Abigus-Original-Size": str(len(payload_bytes)),
        "X-Abigus-Carrier-Size": str(len(carrier_bytes)),
    }
    return Response(content=carrier_bytes, media_type=spec.media_type, headers=headers)


@router.post("/decode")
async def decode_carrier(
    settings: Annotated[Settings, Depends(get_settings)],
    file: UploadFile = File(...),
    carrier: str | None = Form(default=None),
) -> Response:
    """Decode an uploaded carrier, verify its SHA-256 container integrity, and return the original file."""
    explicit_spec = None
    if carrier is not None and carrier.strip():
        try:
            explicit_spec = get_carrier(carrier)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    try:
        carrier_bytes = await _read_upload_bounded(file, settings.max_decode_bytes)
    except PayloadTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=str(exc),
        ) from exc
    finally:
        await file.close()

    if not carrier_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded carrier file cannot be empty",
        )

    detected_spec = detect_carrier(carrier_bytes)
    if detected_spec is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unrecognized carrier format. Upload a valid ABIGUS PNG or WAV file.",
        )

    if explicit_spec is not None and explicit_spec.name != detected_spec.name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Uploaded file is {detected_spec.name}, not {explicit_spec.name}",
        )

    try:
        metadata, original_bytes = recover_bytes_from_carrier(carrier_bytes, detected_spec.name)
        recovered_filename = validate_filename(metadata["filename"])
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    headers = {
        "Content-Disposition": _content_disposition(recovered_filename),
        "X-Abigus-Carrier": detected_spec.name,
        "X-Abigus-Filename": quote(recovered_filename, safe=""),
        "X-Abigus-Original-Size": str(len(original_bytes)),
        "X-Abigus-Format": str(metadata["format"]),
        "X-Abigus-Integrity": "sha256-verified",
    }
    return Response(
        content=original_bytes,
        media_type="application/octet-stream",
        headers=headers,
    )


@router.post("/import/github")
async def import_github_repository(
    payload: GitHubImportRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    transport: Annotated[httpx.AsyncBaseTransport | None, Depends(get_github_transport)],
) -> Response:
    """Fetch a public GitHub repository's ZIP archive safely and return it unchanged."""
    try:
        archive_filename, archive_bytes = await fetch_github_repo_zip(
            payload.url,
            max_bytes=settings.max_encode_bytes,
            timeout_seconds=settings.github_timeout_seconds,
            transport=transport,
        )
    except GitHubImportError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    headers = {
        "Content-Disposition": _content_disposition(archive_filename),
        "X-Abigus-Filename": quote(archive_filename, safe=""),
        "X-Abigus-Original-Size": str(len(archive_bytes)),
    }
    return Response(content=archive_bytes, media_type="application/zip", headers=headers)
