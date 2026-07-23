import asyncio
import ipaddress
import socket
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import httpx

SUPPORTED_EXTENSIONS = {".wav", ".mp3", ".ogg", ".m4a", ".flac"}


class AudioInputError(ValueError):
    """Raised when an audio input is unsafe or unsupported."""


def validate_filename(filename: str) -> str:
    name = Path(filename or "audio.wav").name
    if Path(name).suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise AudioInputError(
            "Unsupported audio format. Use WAV, MP3, OGG, M4A, or FLAC."
        )
    return name


def _is_public_ip(value: str) -> bool:
    ip = ipaddress.ip_address(value)
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


async def validate_public_https_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise AudioInputError("Only public HTTPS audio URLs are allowed.")
    try:
        records = await asyncio.to_thread(
            socket.getaddrinfo, parsed.hostname, 443, type=socket.SOCK_STREAM
        )
    except socket.gaierror as exc:
        raise AudioInputError("Audio URL hostname could not be resolved.") from exc
    addresses = {record[4][0] for record in records}
    if not addresses or not all(_is_public_ip(address) for address in addresses):
        raise AudioInputError("Private or local network URLs are not allowed.")
    validate_filename(parsed.path)
    return url


async def save_upload(
    *, data: bytes, filename: str, max_bytes: int
) -> Path:
    validate_filename(filename)
    if not data:
        raise AudioInputError("Audio file is empty.")
    if len(data) > max_bytes:
        raise AudioInputError("Audio file exceeds the configured size limit.")
    suffix = Path(filename).suffix.lower()
    handle = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        handle.write(data)
        return Path(handle.name)
    finally:
        handle.close()


async def download_audio(
    *, url: str, max_bytes: int, timeout_seconds: int
) -> Path:
    await validate_public_https_url(url)
    suffix = Path(urlparse(url).path).suffix.lower()
    handle = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    path = Path(handle.name)
    handle.close()
    total = 0
    try:
        async with httpx.AsyncClient(
            timeout=timeout_seconds, follow_redirects=False
        ) as client:
            async with client.stream("GET", url) as response:
                response.raise_for_status()
                content_type = response.headers.get("content-type", "")
                if content_type and not (
                    content_type.startswith("audio/")
                    or content_type == "application/octet-stream"
                ):
                    raise AudioInputError("URL did not return audio content.")
                with path.open("wb") as output:
                    async for chunk in response.aiter_bytes():
                        total += len(chunk)
                        if total > max_bytes:
                            raise AudioInputError(
                                "Remote audio exceeds the configured size limit."
                            )
                        output.write(chunk)
        if total == 0:
            raise AudioInputError("Remote audio is empty.")
        return path
    except Exception:
        path.unlink(missing_ok=True)
        raise

