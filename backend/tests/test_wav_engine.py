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