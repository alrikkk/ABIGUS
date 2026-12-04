"""Extensible registry and dispatcher for ABIGUS carrier engines."""

from dataclasses import dataclass
from typing import Callable

from app.engines.png_engine import decode_from_png, encode_to_png
from app.engines.wav_engine import decode_from_wav, encode_to_wav

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def _is_png_bytes(data: bytes) -> bool:
    return data.startswith(PNG_MAGIC)


def _is_wav_bytes(data: bytes) -> bool:
    return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE"


@dataclass(frozen=True)
class CarrierSpec:
    """Metadata and codec hooks for a supported ABIGUS carrier format."""

    name: str
    display_name: str
    extension: str
    media_type: str
    description: str
    encode: Callable[[bytes], bytes]
    decode: Callable[[bytes], bytes]
    detect: Callable[[bytes], bool]


_CARRIERS: dict[str, CarrierSpec] = {}


def register_carrier(spec: CarrierSpec) -> None:
    """Register a carrier specification by its normalized lowercase name."""
    key = spec.name.strip().lower()
    if not key:
        raise ValueError("Carrier name cannot be empty")
    _CARRIERS[key] = spec


def get_carrier(carrier_type: str) -> CarrierSpec:
    """Return the registered CarrierSpec for carrier_type or raise ValueError."""
    if not isinstance(carrier_type, str) or not carrier_type.strip():
        raise ValueError("Carrier type must be a non-empty string")
    key = carrier_type.strip().lower()
    if key not in _CARRIERS:
        supported = ", ".join(sorted(_CARRIERS))
        raise ValueError(f"Unsupported carrier type '{carrier_type}'. Supported: {supported}")
    return _CARRIERS[key]


def list_carriers() -> list[CarrierSpec]:
    """Return all registered carrier specifications in deterministic order."""
    return [_CARRIERS[name] for name in sorted(_CARRIERS)]


def detect_carrier(data: bytes) -> CarrierSpec | None:
    """Identify the carrier format from leading magic bytes, or None if unrecognized."""
    if not isinstance(data, bytes) or not data:
        return None
    for spec in list_carriers():
        if spec.detect(data):
            return spec
    return None


register_carrier(
    CarrierSpec(
        name="png",
        display_name="PNG Image",
        extension=".png",
        media_type="image/png",
        description="Encodes container bytes as raw 24-bit RGB pixels inside a lossless PNG image.",
        encode=encode_to_png,
        decode=decode_from_png,
        detect=_is_png_bytes,
    )
)

register_carrier(
    CarrierSpec(
        name="wav",
        display_name="WAV Audio",
        extension=".wav",
        media_type="audio/wav",
        description="Encodes container bytes as 44.1 kHz mono 16-bit uncompressed PCM samples in a WAV file.",
        encode=encode_to_wav,
        decode=decode_from_wav,
        detect=_is_wav_bytes,
    )
)
