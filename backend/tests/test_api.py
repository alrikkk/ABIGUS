import hashlib
import io
import json
import struct
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import Settings, get_settings
from app.engines.png_engine import decode_from_png, encode_to_png
from app.engines.wav_engine import decode_from_wav, encode_to_wav
from app.main import create_app

client = TestClient(create_app())


def _build_raw_container(metadata: dict, payload: bytes) -> bytes:
    metadata_bytes = json.dumps(metadata).encode("utf-8")
    header = struct.pack(">4sBI", b"ABIG", 1, len(metadata_bytes))
    container_data = header + metadata_bytes + payload
    checksum = hashlib.sha256(container_data).digest()
    return container_data + checksum


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "abigus"
    assert body["container_version"] == 1


def test_list_carriers_endpoint():
    response = client.get("/api/carriers")
    assert response.status_code == 200
    body = response.json()
    assert body["max_encode_bytes"] > 0
    assert body["max_decode_bytes"] > 0
    names = [c["name"] for c in body["carriers"]]
    assert names == ["png", "wav"]


def test_png_encode_and_decode_round_trip_pdf():
    fixture_pdf = Path(__file__).parent / "fixtures" / "sample.pdf"
    original_bytes = fixture_pdf.read_bytes()

    encode_resp = client.post(
        "/api/encode",
        data={"carrier": "png"},
        files={"file": ("sample.pdf", original_bytes, "application/pdf")},
    )
    assert encode_resp.status_code == 200
    assert encode_resp.headers["content-type"].startswith("image/png")
    assert encode_resp.headers["x-abigus-carrier"] == "png"
    assert "sample.png" in encode_resp.headers["content-disposition"]
    assert encode_resp.content.startswith(b"\x89PNG\r\n\x1a\n")

    decode_resp = client.post(
        "/api/decode",
        files={"file": ("sample.png", encode_resp.content, "image/png")},
    )
    assert decode_resp.status_code == 200
    assert decode_resp.content == original_bytes
    assert decode_resp.headers["x-abigus-carrier"] == "png"
    assert decode_resp.headers["x-abigus-filename"] == "sample.pdf"
    assert decode_resp.headers["x-abigus-integrity"] == "sha256-verified"
    assert "sample.pdf" in decode_resp.headers["content-disposition"]


def test_wav_encode_and_decode_round_trip_zip():
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as archive:
        archive.writestr("hello.txt", "ABIGUS API WAV ZIP test!")
    original_bytes = zip_buffer.getvalue()

    encode_resp = client.post(
        "/api/encode",
        data={"carrier": "wav"},
        files={"file": ("archive.zip", original_bytes, "application/zip")},
    )
    assert encode_resp.status_code == 200
    assert encode_resp.headers["content-type"].startswith("audio/wav")
    assert encode_resp.headers["x-abigus-carrier"] == "wav"
    assert "archive.wav" in encode_resp.headers["content-disposition"]
    assert encode_resp.content[:4] == b"RIFF"

    decode_resp = client.post(
        "/api/decode",
        data={"carrier": "wav"},
        files={"file": ("archive.wav", encode_resp.content, "audio/wav")},
    )
    assert decode_resp.status_code == 200
    assert decode_resp.content == original_bytes
    assert decode_resp.headers["x-abigus-carrier"] == "wav"
    assert decode_resp.headers["x-abigus-filename"] == "archive.zip"
    assert decode_resp.headers["x-abigus-integrity"] == "sha256-verified"


def test_decode_ignores_misleading_extension_and_mime_type():
    payload = b"hello bytes"
    encode_resp = client.post(
        "/api/encode",
        data={"carrier": "png"},
        files={"file": ("note.txt", payload, "text/plain")},
    )
    assert encode_resp.status_code == 200

    # Upload PNG bytes disguised with .wav extension and audio/wav MIME
    decode_resp = client.post(
        "/api/decode",
        files={"file": ("disguised.wav", encode_resp.content, "audio/wav")},
    )
    assert decode_resp.status_code == 200
    assert decode_resp.content == payload
    assert decode_resp.headers["x-abigus-carrier"] == "png"


def test_encode_rejects_invalid_carrier():
    response = client.post(
        "/api/encode",
        data={"carrier": "csv"},
        files={"file": ("note.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 400
    assert "Unsupported carrier" in response.json()["detail"]


def test_encode_and_decode_reject_empty_upload():
    enc = client.post(
        "/api/encode",
        data={"carrier": "png"},
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert enc.status_code == 400
    assert "empty" in enc.json()["detail"].lower()

    dec = client.post(
        "/api/decode",
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert dec.status_code == 400
    assert "empty" in dec.json()["detail"].lower()


def test_encode_rejects_missing_file():
    response = client.post("/api/encode", data={"carrier": "png"})
    assert response.status_code == 422


def test_decode_rejects_unrecognized_file_type():
    response = client.post(
        "/api/decode",
        files={"file": ("fake.png", b"not a png or wav", "image/png")},
    )
    assert response.status_code == 415


def test_decode_rejects_carrier_mismatch():
    enc = client.post(
        "/api/encode",
        data={"carrier": "png"},
        files={"file": ("note.txt", b"abc", "text/plain")},
    )
    resp = client.post(
        "/api/decode",
        data={"carrier": "wav"},
        files={"file": ("note.png", enc.content, "image/png")},
    )
    assert resp.status_code == 400
    assert "png, not wav" in resp.json()["detail"]


def test_decode_rejects_plain_non_abigus_png():
    image = Image.new("RGB", (16, 16), color=(10, 20, 30))
    buf = io.BytesIO()
    image.save(buf, format="PNG")

    response = client.post(
        "/api/decode",
        files={"file": ("regular.png", buf.getvalue(), "image/png")},
    )
    assert response.status_code == 400


def test_encode_and_decode_reject_oversized_upload():
    limited_app = create_app()
    limited_app.dependency_overrides[get_settings] = lambda: Settings(
        max_encode_bytes=64,
        max_decode_bytes=128,
        cors_origins=("http://localhost:5173",),
    )
    limited_client = TestClient(limited_app)

    enc = limited_client.post(
        "/api/encode",
        data={"carrier": "png"},
        files={"file": ("big.bin", b"A" * 65, "application/octet-stream")},
    )
    assert enc.status_code == 413

    dec = limited_client.post(
        "/api/decode",
        files={"file": ("big.png", b"\x89PNG\r\n\x1a\n" + b"B" * 130, "image/png")},
    )
    assert dec.status_code == 413


def test_decode_rejects_corrupted_container_in_png_and_wav():
    # PNG with corrupted payload byte
    enc_png = client.post(
        "/api/encode",
        data={"carrier": "png"},
        files={"file": ("data.bin", b"integrity test", "application/octet-stream")},
    )
    container_png = bytearray(decode_from_png(enc_png.content))
    container_png[-33] ^= 0xFF
    corrupted_png = encode_to_png(bytes(container_png))

    resp_png = client.post(
        "/api/decode",
        files={"file": ("corrupted.png", corrupted_png, "image/png")},
    )
    assert resp_png.status_code == 400
    assert "Checksum Mismatch" in resp_png.json()["detail"]

    # WAV with corrupted checksum byte
    enc_wav = client.post(
        "/api/encode",
        data={"carrier": "wav"},
        files={"file": ("data.bin", b"integrity test", "application/octet-stream")},
    )
    container_wav = bytearray(decode_from_wav(enc_wav.content))
    container_wav[-1] ^= 0xFF
    corrupted_wav = encode_to_wav(bytes(container_wav))

    resp_wav = client.post(
        "/api/decode",
        files={"file": ("corrupted.wav", corrupted_wav, "audio/wav")},
    )
    assert resp_wav.status_code == 400
    assert "Checksum Mismatch" in resp_wav.json()["detail"]


def test_encode_rejects_unsafe_upload_filename():
    boundary = "abigustestboundary"
    for bad_name in ["../../evil.pdf", "bad\x00.txt", "C:evil.txt", "nested\\evil.txt"]:
        raw_body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="carrier"\r\n\r\n'
            f"png\r\n"
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{bad_name}"\r\n'
            f"Content-Type: application/octet-stream\r\n\r\n"
            f"payload\r\n"
            f"--{boundary}--\r\n"
        ).encode("utf-8")
        resp = client.post(
            "/api/encode",
            content=raw_body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        assert resp.status_code == 400
        assert "Invalid filename" in resp.json()["detail"]


def test_decode_rejects_unsafe_container_filename():
    payload = b"malicious payload"
    for bad_name in ["../../evil.txt", "bad\x00.txt", "bad\r\n.txt"]:
        raw_container = _build_raw_container(
            {"filename": bad_name, "size": len(payload), "format": "txt"},
            payload,
        )
        png_bytes = encode_to_png(raw_container)
        resp = client.post(
            "/api/decode",
            files={"file": ("malicious.png", png_bytes, "image/png")},
        )
        assert resp.status_code == 400
        assert "Invalid filename" in resp.json()["detail"]


def test_cors_allows_frontend_dev_origin():
    resp = client.options(
        "/api/encode",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert resp.status_code == 200
    assert resp.headers["access-control-allow-origin"] == "http://localhost:5173"
