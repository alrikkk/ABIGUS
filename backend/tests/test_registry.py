import pytest

from app.engines.registry import (
    _CARRIERS,
    CarrierSpec,
    detect_carrier,
    get_carrier,
    list_carriers,
    register_carrier,
)


def test_list_carriers_includes_png_and_wav():
    names = [carrier.name for carrier in list_carriers()]
    assert names == ["png", "wav"]


def test_get_carrier_is_case_insensitive():
    assert get_carrier("PNG").name == "png"
    assert get_carrier("  wav ").name == "wav"


def test_get_carrier_rejects_unsupported_type():
    with pytest.raises(ValueError, match="Unsupported carrier type"):
        get_carrier("csv")


def test_detect_carrier_identifies_png_and_wav():
    png_spec = get_carrier("png")
    wav_spec = get_carrier("wav")

    png_bytes = png_spec.encode(b"ABIGUS test")
    wav_bytes = wav_spec.encode(b"ABIGUS test")

    assert detect_carrier(png_bytes).name == "png"
    assert detect_carrier(wav_bytes).name == "wav"
    assert detect_carrier(b"random data") is None


def test_register_carrier_extensibility():
    custom_spec = CarrierSpec(
        name="mock_test",
        display_name="Mock Carrier",
        extension=".mock",
        media_type="application/octet-stream",
        description="Test carrier",
        encode=lambda data: b"MOCK" + data,
        decode=lambda data: data[4:],
        detect=lambda data: data.startswith(b"MOCK"),
    )

    try:
        register_carrier(custom_spec)
        resolved = get_carrier("mock_test")
        encoded = resolved.encode(b"payload")
        assert detect_carrier(encoded).name == "mock_test"
        assert resolved.decode(encoded) == b"payload"
    finally:
        _CARRIERS.pop("mock_test", None)
