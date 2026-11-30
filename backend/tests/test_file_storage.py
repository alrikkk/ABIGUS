import pytest
import zipfile
from PIL import Image
from pathlib import Path
from app.core.file_storage import store_file_as_png, recover_file_from_png
from app.engines.png_engine import encode_to_png, decode_from_png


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