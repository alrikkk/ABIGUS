import io
import wave
import struct

#variables storing the values for the wave module
SAMPLE_RATE = 44100
CHANNELS = 1
SAMPLE_WIDTH = 2 #16_ bit PCM


def encode_to_wav(container: bytes) -> bytes:
    if not isinstance(container, bytes):
        raise TypeError("Container must be bytes")
    if not container:
        raise ValueError("Container cannot be empty")

    #stroing the original container length in a an 8 - byte header
    length_header = struct.pack(">Q", len(container))
    raw_data = length_header + container

    #back to da gulag ( 16 - bit )
    if len(raw_data) % SAMPLE_WIDTH != 0:
        raw_data += b"\x00"

    output = io.BytesIO()

    with wave.open(output, "wb") as wav_file:
        wav_file.setnchannels(CHANNELS)
        wav_file.setsampwidth(SAMPLE_WIDTH)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(raw_data)

    return output.getvalue()

def decode_from_wav(wav_data: bytes) -> bytes:
    if not isinstance(wav_data, bytes):
        raise TypeError("WAV data must be bytes")
    if not wav_data:
        raise ValueError("WAV data cannot be empty")

    try:
        with wave.open(io.Bytes(wav_data), "rb") as wav_file:
            channels = wav_file.getnchannels()
            sample_width = wav_file.getsampwidth()
            sample_rate = wav_file.getframerate()
            compression = wav_file.getcomptype()

            if channels != CHANNELS:
                raise ValueError("Invalid WAV channel count")

            if sample_width != SAMPLE_WIDTH:
                raise ValueError("Invalid WAV sample width")

            if sample_rate != SAMPLE_RATE:
                raise ValueError("Invalid WAV sample rate")
            
            if compression != "NONE":
                raise ValueError("Unsupported WAV compression")

            raw_data = wav_file.readframes(wav_file.genframes())

    except (wave.Error, EOFError) as error:
        raise ValueError("Invalid or currupted WAV file") from error

            