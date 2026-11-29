import pytest
from pathlib import Path
from app.core.container_format import build_container, parse_container
from app.engines.png_engine import encode_to_png, decode_from_png
from app.core.container_format import build_container


def store_file_as_png(
    source_path: str,
    output_path: str
) -> None:

    source = Path(source_path)
    output = Path(output_path)

    # Read the original file
    original_data = source.read_bytes()

    # Create metadata
    metadata = {
        "filename": source.name,
        "size": len(original_data),
        "format": source.suffix.lstrip(".").lower() or "bin"
    }

    # Build the ABIGUS container
    container = build_container(metadata, original_data)

    # Encode the container into PNG
    png_data = encode_to_png(container)

    # Save the PNG
    output.write_bytes(png_data)


def recover_file_from_png(
    png_path: str,
    output_directory: str
) -> Path:
    # Read the PNG carrier
    png_file = Path(png_path)
    output_dir = Path(output_directory)

    png_data = png_file.read_bytes()

    # Decode the PNG to recover the ABIGUS container
    container = decode_from_png(png_data)

    # Extract metadata and original file bytes
    metadata, original_data = parse_container(container)

    # Create the output directory if needed
    output_dir.mkdir(parents=True, exist_ok=True)

    #validate the filename stored in the container
    filename = metadata.get("filename")

    if (
        not isinstance(filename, str)
        or not filename
        or filename in {".", ".."}
        or "/" in filename
        or "\\" in filename
        or "\x00" in filename
    ):
        raise ValueError("Invalid filename in container metadata")

    #Reeconstructing the original filename
    output_file = output_dir / filename

    #preventing accidental overwriting of existing files
    with output_file.open("xb") as recovered_file:
        recovered_file.write(original_data)   

    return output_file

#mal file name test
@pytest.mark.parametrize(
    "malicious_filename",
    [
         "../important.txt",
        "../../important.txt",
        "/tmp/important.txt",
        "nested/file.txt",
        "nested\\file.txt",
        "",
        ".",
        "..",
        "\x00",
    ],   
)

def test_recovery_rejects_unsafe_filenames(tmp_path, malicious_filename):
    png_file = tmp_path / "malicious.png"
    recovered_dir = tmp_path / "recovered"
    original_data = b"ABIGUS security test"

    #building the container with an unsafe filename
    metadata = {
        "filename": malicious_filename,
        "size": len(original_data),
        "format": "txt",
    }

    container = build_container(metadata, original_data)

    #storing the container inside an Valid PNG
    png_file.write_bytes(encode_to_png(container))

    #Recovery must reject unsafe filename
    with pytest.raises(ValueError, match="Invalid filename"):
        recover_file_from_png(str(png_file), str(recovered_dir))

def test_recovery_does_not_overwrite_existing_file(tmp_path):
    original_file = tmp_path / "sample.pdf"
    png_file = tmp_path / "sample.png"
    recovered_dir = tmp_path / "recovered"

    #og data
    original_data = b"Original ABIGUS file"
    existing_data = b"Do not overwrite this file"

    original_file.write_bytes(original_data)

    #storing the original file
    store_file_as_png(str(original_file), str(png_file))

    #creating an existing file with the same recovered filename
    recovered_dir.mkdir()
    existing_file = recovered_dir / "sample.pdf"
    existing_file.write_bytes(existing_data)

    #recovery must refuse to overwrite it
    with pytest.raises(FileExistsError):
        recover_file_from_png(str(png_file), str(recovered_dir))

    #verifying the existing file remained unchanged
    assert existing_file.read_bytes() == existing_data