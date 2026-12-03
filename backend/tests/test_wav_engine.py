import io
import wave

#helper for cutom WAV
def create_test_wav(channels=1, sample_width=2, sample_rate=44100):
    output = io.BytesIO()
    with wave.open(output, "wb") as wav_file:
       wav_file.setnchannels(channels)
       wav_file.setsampwidth(sample_width)
       wav_file.setframerate(sample_rate)
       wav_file.writeframes(b"\x00" * 16)
    return output.getvalue() 



import pytest 
from app.engines.wav_engine import encode_to_wav, decode_from_wav

def test_wav_round_trip():
    """testting the encoding and decoding of the wav file"""
    original_data = b"Hello ABIGUS! This is out first WAV storage test."

    wav_data = encode_to_wav(original_data)
    recovered_data = decode_from_wav(wav_data)

    assert recovered_data == original_data

@pytest.mark.parametrize(
    "original_data",
    [
        b"\x00\x01\x02\x03\x04\x05",
        bytes(range(256)),
        b"%PDF-1.7\x00\xff\xfe binary PDF data",
        b"PK\x03\x04\x00\x00\xff\xfe ZIP-like data",
    ],
)

#testing types here
def test_wav_binary_round_trip(original_data):
    wav_data = encode_to_wav(original_data)
    recovered_data = decode_from_wav(wav_data)

    assert recovered_data == original_data

#testing odd-length data
def test_wav_odd_length_round_trip():
    original_data = b"ABIGUS123"

    assert len(original_data) % 2 != 0

    wav_data = encode_to_wav(original_data)
    recovered_data = decode_from_wav(wav_data)

    assert recovered_data == original_data

def test_encode_rejects_non_bytes():
    with pytest.raises(TypeError, match="Container must be bytes"):
        encode_to_wav("hello")

def test_encode_rejects_empty_data():
    with pytest.raises(ValueError, match="Container cannot be empty"):
        encode_to_wav(b"")

def test_decode_rejects_non_bytes():
    with pytest.raises(TypeError, match="WAV data must be bytes"):
        decode_from_wav("not bytes")

def test_decode_rejects_empty_data():
    with pytest.raises(ValueError, match="WAV data cannot be empty"):
        decode_from_wav(b"")

def test_decode_rejects_invalid_wav():
    with pytest.raises(ValueError, match="Invalid or currupted WAV file"):
        decode_from_wav(b"this is not a WAV file")

def test_decode_rejects_invalid_channel_count():
    wav_data = create_test_wav(channels=2)

    with pytest.raises(ValueError, match="Invalid WAV channel count"):
        decode_from_wav(wav_data)

def test_decode_rejects_invalid_sample_width():
    wav_data = create_test_wav(sample_width=1)

    with pytest.raises(ValueError, match="Invalid WAV sample width"):
        decode_from_wav(wav_data)

def test_decode_rejects_invalid_sample_rate():
    wav_data = create_test_wav(sample_rate=22050)

    with pytest.raises(ValueError, match="Invalid WAV sample rate"):
        decode_from_wav(wav_data)