"""File and byte-level storage/recovery helpers connecting ABIGUS containers to carrier engines."""

from pathlib import Path
from typing import Any

from app.core.container_format import (
    VERSION,
    build_container,
    parse_container,
    validate_filename,
)
from app.engines.registry import detect_carrier, get_carrier

DEFAULT_MAX_PAYLOAD_BYTES = 50 * 1024 * 1024  # 50 MiB
DEFAULT_MAX_CARRIER_BYTES = 100 * 1024 * 1024  # 100 MiB


def build_file_metadata(filename: str, payload_size: int) -> dict[str, Any]:
    """Construct validated ABIGUS metadata for a file payload."""
    safe_name = validate_filename(filename)
    return {
        "filename": safe_name,
        "size": payload_size,
        "format": Path(safe_name).suffix.lstrip(".").lower() or "bin",
        "version": VERSION,
    }


def store_bytes_in_carrier(data: bytes, filename: str, carrier_type: str) -> bytes:
    """Wrap raw bytes + metadata in an ABIGUS container and encode into the chosen carrier."""
    if not isinstance(data, bytes):
        raise ValueError("Payload must be bytes")

    spec = get_carrier(carrier_type)
    metadata = build_file_metadata(filename, len(data))
    container = build_container(metadata, data)
    return spec.encode(container)


def recover_bytes_from_carrier(
    carrier_data: bytes,
    carrier_type: str | None = None,
) -> tuple[dict[str, Any], bytes]:
    """Decode a carrier, verify container integrity/checksum, and return (metadata, bytes)."""
    if not isinstance(carrier_data, bytes):
        raise ValueError("Carrier data must be bytes")
    if not carrier_data:
        raise ValueError("Carrier data cannot be empty")

    if carrier_type is not None:
        spec = get_carrier(carrier_type)
    else:
        spec = detect_carrier(carrier_data)
        if spec is None:
            raise ValueError("Unsupported or unrecognized carrier format")

    container = spec.decode(carrier_data)
    metadata, original_data = parse_container(container)
    validate_filename(metadata.get("filename"))
    return metadata, original_data


def _read_file_bounded(path: Path, max_bytes: int | None, label: str) -> bytes:
    """Validate path exists as a regular file within size bounds before reading."""
    if not path.exists():
        raise FileNotFoundError(f"{label} not found: {path}")
    if not path.is_file():
        raise IsADirectoryError(f"{label} is not a regular file: {path}")

    file_size = path.stat().st_size
    if max_bytes is not None and file_size > max_bytes:
        raise ValueError(
            f"{label} exceeds maximum allowed size of {max_bytes} bytes ({file_size} bytes)"
        )

    return path.read_bytes()


def store_file(
    source_path: str | Path,
    output_path: str | Path,
    carrier_type: str,
    max_bytes: int | None = DEFAULT_MAX_PAYLOAD_BYTES,
) -> Path:
    """Read source_path safely, encode into carrier_type, and write to output_path."""
    source = Path(source_path)
    output = Path(output_path)

    original_data = _read_file_bounded(source, max_bytes, "Source file")
    carrier_bytes = store_bytes_in_carrier(original_data, source.name, carrier_type)

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(carrier_bytes)
    return output


def recover_file(
    carrier_path: str | Path,
    output_directory: str | Path,
    carrier_type: str | None = None,
    overwrite: bool = False,
    max_bytes: int | None = DEFAULT_MAX_CARRIER_BYTES,
) -> Path:
    """Decode carrier_path, verify SHA-256 integrity, and safely write recovered file."""
    carrier_file = Path(carrier_path)
    output_dir = Path(output_directory)

    carrier_data = _read_file_bounded(carrier_file, max_bytes, "Carrier file")
    metadata, original_data = recover_bytes_from_carrier(carrier_data, carrier_type)

    filename = validate_filename(metadata.get("filename"))
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / filename
    if output_file.resolve().parent != output_dir.resolve():
        raise ValueError("Invalid filename: must not escape output directory")

    mode = "wb" if overwrite else "xb"
    with output_file.open(mode) as recovered_file:
        recovered_file.write(original_data)

    return output_file


def store_file_as_png(source_path: str, output_path: str) -> None:
    """Store source_path inside a PNG carrier at output_path."""
    store_file(source_path, output_path, "png")


def recover_file_from_png(png_path: str, output_directory: str) -> Path:
    """Recover the original file from a PNG carrier into output_directory."""
    return recover_file(png_path, output_directory, "png")


def store_file_as_wav(source_path: str, output_path: str) -> None:
    """Store source_path inside a WAV carrier at output_path."""
    store_file(source_path, output_path, "wav")


def recover_file_from_wav(wav_path: str, output_directory: str) -> Path:
    """Recover the original file from a WAV carrier into output_directory."""
    return recover_file(wav_path, output_directory, "wav")
