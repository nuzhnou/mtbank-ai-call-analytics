import socket

import pytest

from mtbank_ai.audio import (
    AudioInputError,
    save_upload,
    validate_filename,
    validate_public_https_url,
)


def test_validate_filename_rejects_unknown_format():
    with pytest.raises(AudioInputError, match="Unsupported"):
        validate_filename("payload.exe")


@pytest.mark.asyncio
async def test_save_upload_enforces_size_limit():
    with pytest.raises(AudioInputError, match="size limit"):
        await save_upload(data=b"abc", filename="call.wav", max_bytes=2)


@pytest.mark.asyncio
async def test_url_validation_rejects_private_address(monkeypatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))
        ],
    )

    with pytest.raises(AudioInputError, match="Private"):
        await validate_public_https_url("https://example.com/call.wav")


@pytest.mark.asyncio
async def test_url_validation_accepts_public_https(monkeypatch):
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))
        ],
    )

    assert (
        await validate_public_https_url("https://example.com/call.ogg")
        == "https://example.com/call.ogg"
    )

