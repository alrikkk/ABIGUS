import pytest
import hashlib
import json
import struct
from app.core.container_format import build_container, parse_container

def test_container_round_trip():
    payload = b"This is my original file content"
    metadata= {
        "filename": "test.txt",
        "size": len(payload),
        "format": "txt"
    }



    container = build_container(metadata, payload)
    recovered_metadata, recovered_payload = parse_container(container)
    assert recovered_metadata == metadata
    assert recovered_payload == payload

def test_container_rejects_invalid_payload_type():
    metadata = {
        "filename": "test.txt",
        "size": 4,
        "format": "txt"
    }

    with pytest.raises(ValueError, match="Payload must be bytes"):
        build_container(metadata, "ABIG")

def test_parser_rejects_invalid_container_type():
    with pytest.raises(ValueError, match="Container must be bytes"):
        parse_container("ABIG")

def test_parser_rejects_truncated_container():
    with pytest.raises(ValueError, match="Container is too small"):
        parse_container(b"ABIG")

def test_parser_rejects_tampered_container():
    payload = b"Original payload"

    metadata = {
        "filename": "test.txt",
        "size": len(payload),
        "format": "txt"
    }

    container = build_container(metadata, payload)

    #this will create a mutable copy
    tampered_container = bytearray(container)

    #modifies the last byte of the payload
    tampered_container[-33] ^= 1

    with pytest.raises(ValueError, match = "Checksum Mismatch"):
        parse_container(bytes(tampered_container))

def test_parser_rejects_invalid_magic():
    payload = b"Original Payload"

    metadata = {
        "filename": "test.txt",
        "size": len(payload),
        "format": "txt"
    }

    container = bytearray(build_container(metadata, payload))

    #replacing the 4-byte magic identifier
    container[:4] = b"NOPE"

    #Recalculating the checksum so that the integrity verification passes
    container_data = bytes(container[:-32])
    new_checksum = hashlib.sha256(container_data).digest()
    container[-32:] = new_checksum

    with pytest.raises(ValueError, match = "Invalid ABIGUS container"):
        parse_container(bytes(container))

def test_build_container_rejects_path_transversal():
    payload = b"test"
    metadata = {
        "filename": "../../secret.pdf",
        "size": len(payload),
        "format": "pdf"
    }

    with pytest.raises(ValueError, match="directory path"):
        build_container(metadata, payload)

def test_build_container_rejects_empty_filename():
    payload = b"test"
    metadata = {
        "filename": "   ", #this is to test that strip func in the other main file
        "size": len(payload), #🤣
        "format": "txt"
    }

    with pytest.raises(ValueError, match = "Invalid filename"):
        build_container(metadata, payload)

def test_build_container_rejects_absolute_path():
    payload = b"test"
    metadata = {
        "filename": "/Users/someone/secret.pdf",
        "size": len(payload),
        "format": "pdf"
    }

    with pytest.raises(ValueError, match = "directory path"):
        build_container(metadata, payload)

def test_build_container_rejects_windows_path():
    payload = b"test"

    metadata = {
        "filename": "C:\\Users\\someone\\secret.pdf",
        "size": len(payload),
        "format": "pdf"
    }

    with pytest.raises(ValueError, match="directory path"):
        build_container(metadata, payload)
        
def test_build_container_rejects_windows_drive_relative_path():
    payload = b"test"
    metadata = {
        "filename": "C:secret.pdf",
        "size": len(payload),
        "format": "pdf"
    }

    with pytest.raises(ValueError, match="directory path"):
        build_container(metadata, payload)

@pytest.mark.parametrize(
    "filename",
    [
        "report.pdf",
        "my project.zip",
        "résumé.txt",
        "image_2026.png",
    ]
)
def test_build_container_accepts_valid_filenames(filename):
    payload = b"test"
    metadata = {
        "filename": filename,
        "size": len(payload),
        "format": "test"
    }

    container = build_container(metadata, payload)
    recovered_metadata, recovered_payload = parse_container(container)
    assert recovered_metadata["filename"] == filename
    assert recovered_payload == payload

@pytest.mark.parametrize(
    "missing_field",
    ["filename", "size", "format"]
)
def test_build_container_rejects_missing_metadata_fields(missing_field):
    payload =b"test"
    metadata = {
        "filename": "test.txt",
        "size": len(payload),
        "format": "txt"
    }
    metadata.pop(missing_field)
    with pytest.raises(ValueError, match=f"Metadata is missing: {missing_field}"):
        build_container(metadata, payload)

def test_build_container_rejects_boolean_size():
    payload =b"x"

    metadata = {
        "filename": "test.txt",
        "size": True,
        "format": "txt"
    }

    with pytest.raises(ValueError, match="Invalid metadata file size"):
        build_container(metadata, payload)

@pytest.mark.parametrize(
    ("field", "invalid_value", "expected_error"),
    [
        ("filename", None, "Invalid filename"),
        ("filename", 123, "Invalid filename"),
        ("format", None, "invalid file format"),
        ("format", 123, "invalid file format"),
    ]
)
def test_build_container_rejects_invalid_metadata_types(field, invalid_value, expected_error):
    payload = b"test"
    metadata = {
        "filename": "test.txt",
        "size": len(payload),
        "format": "txt"
    }
    field

    metadata[field] = invalid_value
    with pytest.raises(ValueError, match = expected_error):
        build_container(metadata, payload)

def test_parser_rejects_invalid_metadata():
    payload =b"test"
    metadata = {
        "filename": "../secret.pdf:",
        "size": len(payload),
        "format": "pdf"
    }

    #to covert the metadata into JSON bytes
    metadata_bytes = json.dumps(metadata).encode("utf-8")
    #constructing a valid ABIG header
    header = struct.pack(
        ">4sBI",
        b"ABIG",
        1,
        len(metadata_bytes)
    )

    #combining the header,metadata and payload
    container_data = header + metadata_bytes + payload
    #generating a vllid checksum
    checksum = hashlib.sha256(container_data).digest()
    container = container_data + checksum
    
    with pytest.raises(ValueError, match ="directory path"):
        parse_container(container)

@pytest.mark.parametrize(
    "missing_field",
    ["filename", "size", "format"]
)
def test_parser_rejects_missing_metadata_fields(missing_field):
    payload = b"test"

    metadata = {
        "filename": "test.txt",
        "size": len(payload),
        "format": "txt"
    }
    metadata.pop(missing_field)
    metadata_bytes = json.dumps(metadata).encode("utf-8")

    header = struct.pack(
        ">4sBI",
        b"ABIG",
        1,
        len(metadata_bytes)
    )

    container_data = header + metadata_bytes + payload
    checksum = hashlib.sha256(container_data).digest()
    container = container_data + checksum

    with pytest.raises(
        ValueError,
        match = f"Metadata is missing: {missing_field}"
    ):
        parse_container(container)

def test_parser_rejects_none_dictionary_metadata():
    payload = b"test"

    #This is vlaid Json, buts its root is a list not a dict
    metadata_bytes = json.dumps(
        ["secret.pdf", len(payload), "pdf"]
    ).encode("utf-8")

    #now manually contructing the ABIGUS header
    header = struct.pack(
        ">4sBI",
        b"ABIG",
        1,
        len(metadata_bytes)
    )

    #combining header, metadata adn the payload
    container_data = header + metadata_bytes + payload 

    #to generate a valid cheksum

    checksum = hashlib.sha256(container_data).digest()
    container = container_data + checksum

    with pytest.raises(ValueError, match="Metadata must be a dictionary"):
        parse_container(container)

def test_parser_rejects_malformed_json_metadata():
    payload = b"test"
    # Deliberate malformed Json
    metadata_bytes = b'{"filename": '
    
    header = struct.pack(
        ">4sBI",
        b"ABIG",
        1,
        len(metadata_bytes)
    )

    #constructing a container with a valid checksum
    container_data = header + metadata_bytes + payload 
    checksum = hashlib.sha256(container_data).digest()
    container = container_data + checksum

    with pytest.raises(ValueError, match="Invalid container metadata"):
        parse_container(container)


@pytest.mark.parametrize(
    "unsafe_filename",
    [
        "bad\x00.txt",
        "\x00",
        "bad\n.txt",
        "bad\r.txt",
        "bad\t.txt",
        "bad\x7f.txt",
        "bad\x85.txt",
    ],
)
def test_build_and_parse_reject_control_chars_in_filename(unsafe_filename):
    payload = b"test"
    metadata = {
        "filename": unsafe_filename,
        "size": len(payload),
        "format": "txt",
    }

    with pytest.raises(ValueError, match="Invalid filename"):
        build_container(metadata, payload)

    metadata_bytes = json.dumps(metadata).encode("utf-8")
    header = struct.pack(">4sBI", b"ABIG", 1, len(metadata_bytes))
    container_data = header + metadata_bytes + payload
    checksum = hashlib.sha256(container_data).digest()

    with pytest.raises(ValueError, match="Invalid filename"):
        parse_container(container_data + checksum)


@pytest.mark.parametrize(
    "unsafe_format",
    [
        "   ",
        "pd\x00f",
        "pd\nf",
        "pd\rf",
        "dir/pdf",
        "dir\\pdf",
    ],
)
def test_build_and_parse_reject_unsafe_format(unsafe_format):
    payload = b"test"
    metadata = {
        "filename": "test.pdf",
        "size": len(payload),
        "format": unsafe_format,
    }

    with pytest.raises(ValueError, match="invalid file format"):
        build_container(metadata, payload)

    metadata_bytes = json.dumps(metadata).encode("utf-8")
    header = struct.pack(">4sBI", b"ABIG", 1, len(metadata_bytes))
    container_data = header + metadata_bytes + payload
    checksum = hashlib.sha256(container_data).digest()

    with pytest.raises(ValueError, match="invalid file format"):
        parse_container(container_data + checksum)


def test_parser_rejects_unsupported_header_version():
    payload = b"test"
    metadata_bytes = json.dumps(
        {"filename": "test.txt", "size": len(payload), "format": "txt"}
    ).encode("utf-8")
    header = struct.pack(">4sBI", b"ABIG", 99, len(metadata_bytes))
    container_data = header + metadata_bytes + payload
    checksum = hashlib.sha256(container_data).digest()

    with pytest.raises(ValueError, match="Unsupported ABIGUS Version"):
        parse_container(container_data + checksum)


def test_build_and_parse_reject_unsupported_metadata_version():
    payload = b"test"
    metadata = {
        "filename": "test.txt",
        "size": len(payload),
        "format": "txt",
        "version": 99,
    }

    with pytest.raises(ValueError, match="Unsupported ABIGUS Version"):
        build_container(metadata, payload)

    metadata_bytes = json.dumps(metadata).encode("utf-8")
    header = struct.pack(">4sBI", b"ABIG", 1, len(metadata_bytes))
    container_data = header + metadata_bytes + payload
    checksum = hashlib.sha256(container_data).digest()

    with pytest.raises(ValueError, match="Unsupported ABIGUS Version"):
        parse_container(container_data + checksum)


def test_parser_rejects_invalid_metadata_length():
    payload = b"test"
    metadata_bytes = json.dumps(
        {"filename": "test.txt", "size": len(payload), "format": "txt"}
    ).encode("utf-8")
    header = struct.pack(">4sBI", b"ABIG", 1, len(metadata_bytes) + 500)
    container_data = header + metadata_bytes + payload
    checksum = hashlib.sha256(container_data).digest()

    with pytest.raises(ValueError, match="Metadata extends beyond container data"):
        parse_container(container_data + checksum)


def test_build_and_parse_reject_incorrect_payload_size():
    payload = b"test"
    metadata = {"filename": "test.txt", "size": len(payload) + 5, "format": "txt"}

    with pytest.raises(ValueError, match="Payload size does not match metadata"):
        build_container(metadata, payload)

    metadata_bytes = json.dumps(metadata).encode("utf-8")
    header = struct.pack(">4sBI", b"ABIG", 1, len(metadata_bytes))
    container_data = header + metadata_bytes + payload
    checksum = hashlib.sha256(container_data).digest()

    with pytest.raises(ValueError, match="Payload size does not match metadata"):
        parse_container(container_data + checksum)


def test_build_rejects_negative_size():
    metadata = {"filename": "test.txt", "size": -1, "format": "txt"}
    with pytest.raises(ValueError, match="Invalid metadata file size"):
        build_container(metadata, b"")


def test_parser_rejects_non_utf8_metadata():
    payload = b"test"
    metadata_bytes = b"\xff\xfe\xfd"
    header = struct.pack(">4sBI", b"ABIG", 1, len(metadata_bytes))
    container_data = header + metadata_bytes + payload
    checksum = hashlib.sha256(container_data).digest()

    with pytest.raises(ValueError, match="Invalid container metadata"):
        parse_container(container_data + checksum)