import hashlib
import json
import pytest
import struct
import zipfile
from PIL import Image
from pathlib import Path
from app.core.container_format import VERSION, parse_container
from app.core.file_storage import (
    recover_bytes_from_carrier,
    recover_file,
    recover_file_from_png,
    recover_file_from_wav,
    store_bytes_in_carrier,
    store_file,
    store_file_as_png,
    store_file_as_wav,
)
from app.engines.png_engine import encode_to_png, decode_from_png
from app.engines.wav_engine import decode_from_wav


@pytest.mark.parametrize(
    "original_data",
    [
        b"%PDF-1.7\nABIGUS storage test\n\x00\x01\x02",
        bytes(range(256)),
        bytes(range(256)) * 4096,
    ],
    ids=["small-file", "all-byte-values", "one-megabyte"]
)

def test_file_storage_round_trip(tmp_path, original_data):
    #creating paths inside pytests's temporary directory
    original_file = tmp_path / "sample.pdf"
    png_file = tmp_path / "sample.png"
    recovered_dir = tmp_path / "recovered"

    #write the original file
    original_file.write_bytes(original_data)

    #storing the file inside a PNG carrier
    store_file_as_png(str(original_file), str(png_file))

    #recovering the original file
    recovered_file = recover_file_from_png(
        str(png_file), 
        str(recovered_dir)
    )

    #verifying byte-for-byte recovery
    assert recovered_file.read_bytes() == original_data
    assert recovered_file.name == "sample.pdf"

def test_real_pdf_round_trip(tmp_path):
    #locating the real PDF fixture
    fixture_path = Path(__file__).parent / "fixtures" / "sample.pdf"

    #Reading the original PDF bytes
    original_data = fixture_path.read_bytes()
    png_file = tmp_path / "sample.png"
    recovered_dir = tmp_path / "recovered"

    #Storing the PDF inside a PNG carrier
    store_file_as_png(str(fixture_path), str(png_file))

    #Recoving the PDF
    recovered_file = recover_file_from_png(str(png_file), str(recovered_dir))

    #verifying byte-for-byte recovery
    assert recovered_file.read_bytes() == original_data

    #Verify that the recovered file is still idendtifiable as a PDF
    assert recovered_file.read_bytes().startswith(b"%PDF-")
    assert recovered_file.name == "sample.pdf"


def test_multiple_real_file_formats_round_trip(tmp_path):
    # Create a plain-text file
    text_file = tmp_path / "sample.txt"
    text_file.write_text("ABIGUS can store different file formats!")

    # Create a genuine JPEG image using Pillow
    jpeg_file = tmp_path / "sample.jpg"
    image = Image.new("RGB", (32, 32), color=(255, 0, 0))
    image.save(jpeg_file, format="JPEG")

    # Create a genuine ZIP archive
    zip_file = tmp_path / "sample.zip"
    with zipfile.ZipFile(zip_file, "w") as archive:
        archive.writestr("hello.txt", "Hello from ABIGUS!")

    # Test each file through the PNG storage pipeline
    for source_file in [text_file, jpeg_file, zip_file]:
        original_data = source_file.read_bytes()

        png_file = tmp_path / f"{source_file.stem}.png"
        recovered_dir = tmp_path / f"recovered_{source_file.stem}"

        store_file_as_png(str(source_file), str(png_file))

        recovered_file = recover_file_from_png(
            str(png_file),
            str(recovered_dir)
        )

        # Verify exact byte-for-byte recovery
        assert recovered_file.read_bytes() == original_data
        assert recovered_file.name == source_file.name


def test_corrupted_container_is_rejected(tmp_path):
    original_file = tmp_path / "sample.txt"
    png_file = tmp_path / "sample.png"
    corrupted_png = tmp_path / "corrupted.png"
    recovered_dir = tmp_path / "recovered"

    original_file.write_bytes(b"%PDF-1.7\nABIGUS corruption test")

    #Storing the original file
    store_file_as_png(str(original_file), str(png_file))

    #Extracting the ABIGUS container from PNG
    container = bytearray(decode_from_png(png_file.read_bytes()))

    #Modifying the last payload byte, leaving the checksum untouched
    container[-33] ^= 0x01

    #Re-encodeing the modified container as a valid PNG
    corrupted_png.write_bytes(encode_to_png(bytes(container)))

    #Recovery must reject the corrupted container ahh condition
    with pytest.raises(ValueError, match="Checksum Mismatch"):
        recover_file_from_png(str(corrupted_png), str(recovered_dir))


def _build_raw_container_unchecked(metadata: dict, payload: bytes) -> bytes:
    """Construct a checksum-valid container bypassing build_container validation."""
    metadata_bytes = json.dumps(metadata).encode("utf-8")
    header = struct.pack(">4sBI", b"ABIG", 1, len(metadata_bytes))
    container_data = header + metadata_bytes + payload
    checksum = hashlib.sha256(container_data).digest()
    return container_data + checksum


@pytest.mark.parametrize(
    "malicious_filename",
    [
        "../important.txt",
        "../../important.txt",
        "/tmp/important.txt",
        "nested/file.txt",
        "nested\\file.txt",
        "C:secret.pdf",
        "C:\\Users\\someone\\secret.pdf",
        "",
        "   ",
        ".",
        "..",
        "\x00",
        "bad\x00name.txt",
        "bad\nname.txt",
        "bad\rname.txt",
        "\x1b[31mfile.txt",
    ],
)
def test_recovery_rejects_unsafe_filenames(tmp_path, malicious_filename):
    png_file = tmp_path / "malicious.png"
    recovered_dir = tmp_path / "recovered"
    original_data = b"ABIGUS security test"

    metadata = {
        "filename": malicious_filename,
        "size": len(original_data),
        "format": "txt",
    }

    container = _build_raw_container_unchecked(metadata, original_data)
    png_file.write_bytes(encode_to_png(container))

    with pytest.raises(ValueError, match="Invalid filename"):
        recover_file_from_png(str(png_file), str(recovered_dir))


def test_recovery_does_not_overwrite_existing_file(tmp_path):
    original_file = tmp_path / "sample.pdf"
    png_file = tmp_path / "sample.png"
    recovered_dir = tmp_path / "recovered"

    original_data = b"Original ABIGUS file"
    existing_data = b"Do not overwrite this file"

    original_file.write_bytes(original_data)
    store_file_as_png(str(original_file), str(png_file))

    recovered_dir.mkdir()
    existing_file = recovered_dir / "sample.pdf"
    existing_file.write_bytes(existing_data)

    with pytest.raises(FileExistsError):
        recover_file_from_png(str(png_file), str(recovered_dir))

    assert existing_file.read_bytes() == existing_data


@pytest.mark.parametrize(
    "original_data",
    [
        b"%PDF-1.7\nABIGUS WAV storage test\n\x00\x01\x02",
        bytes(range(256)),
        b"odd-len",
    ],
    ids=["small-file", "all-byte-values", "odd-length"],
)
def test_wav_file_storage_round_trip(tmp_path, original_data):
    original_file = tmp_path / "archive.zip"
    wav_file = tmp_path / "archive.wav"
    recovered_dir = tmp_path / "recovered"

    original_file.write_bytes(original_data)
    store_file_as_wav(str(original_file), str(wav_file))

    recovered_file = recover_file_from_wav(str(wav_file), str(recovered_dir))
    assert recovered_file.read_bytes() == original_data
    assert recovered_file.name == "archive.zip"


def test_wav_real_pdf_and_zip_round_trip(tmp_path):
    fixture_path = Path(__file__).parent / "fixtures" / "sample.pdf"
    zip_file = tmp_path / "bundle.zip"
    with zipfile.ZipFile(zip_file, "w") as archive:
        archive.writestr("doc.txt", "ABIGUS WAV archive test")

    for source_file in [fixture_path, zip_file]:
        original_data = source_file.read_bytes()
        wav_file = tmp_path / f"{source_file.stem}.wav"
        recovered_dir = tmp_path / f"recovered_{source_file.stem}"

        store_file_as_wav(str(source_file), str(wav_file))
        recovered_file = recover_file_from_wav(str(wav_file), str(recovered_dir))

        assert recovered_file.read_bytes() == original_data
        assert recovered_file.name == source_file.name


def test_wav_recovery_does_not_overwrite_existing_file(tmp_path):
    original_file = tmp_path / "notes.txt"
    wav_file = tmp_path / "notes.wav"
    recovered_dir = tmp_path / "recovered"

    original_file.write_bytes(b"new content")
    store_file_as_wav(str(original_file), str(wav_file))

    recovered_dir.mkdir()
    existing = recovered_dir / "notes.txt"
    existing.write_bytes(b"keep me")

    with pytest.raises(FileExistsError):
        recover_file_from_wav(str(wav_file), str(recovered_dir))

    assert existing.read_bytes() == b"keep me"


def test_recover_file_autodetects_png_and_wav(tmp_path):
    src = tmp_path / "payload.bin"
    payload = bytes(range(256))
    src.write_bytes(payload)

    png_carrier = tmp_path / "out.png"
    wav_carrier = tmp_path / "out.wav"
    store_file(src, png_carrier, "png")
    store_file(src, wav_carrier, "wav")

    rec_png = recover_file(png_carrier, tmp_path / "rec_png")
    rec_wav = recover_file(wav_carrier, tmp_path / "rec_wav")

    assert rec_png.read_bytes() == payload
    assert rec_wav.read_bytes() == payload


def test_metadata_includes_container_version(tmp_path):
    payload = b"versioned payload"
    png_bytes = store_bytes_in_carrier(payload, "report.pdf", "png")
    wav_bytes = store_bytes_in_carrier(payload, "report.pdf", "wav")

    png_meta, png_out = parse_container(decode_from_png(png_bytes))
    wav_meta, wav_out = parse_container(decode_from_wav(wav_bytes))

    assert png_meta["version"] == VERSION
    assert wav_meta["version"] == VERSION
    assert png_out == payload
    assert wav_out == payload


def test_missing_source_and_carrier_files_raise_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        store_file_as_png(str(tmp_path / "does_not_exist.txt"), str(tmp_path / "out.png"))

    with pytest.raises(FileNotFoundError):
        recover_file_from_wav(str(tmp_path / "missing.wav"), str(tmp_path / "out"))


def test_store_file_rejects_oversized_source_before_reading(tmp_path):
    large_file = tmp_path / "big.bin"
    large_file.write_bytes(b"0" * 1024)

    with pytest.raises(ValueError, match="exceeds maximum allowed size"):
        store_file(large_file, tmp_path / "out.png", "png", max_bytes=512)


def test_recover_bytes_rejects_unrecognized_carrier():
    with pytest.raises(ValueError, match="Unsupported or unrecognized carrier format"):
        recover_bytes_from_carrier(b"NOT_A_CARRIER_FORMAT")