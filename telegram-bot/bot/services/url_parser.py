from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)


class UnsupportedUrlError(Exception):
    pass


class UnsupportedPlaylistError(Exception):
    pass


class UnsupportedStoriesError(Exception):
    pass


@dataclass(slots=True)
class ParsedUrl:
    url: str
    platform: str  # "youtube" | "instagram" | "pinterest"


def extract_first_url(text: str | None) -> str | None:
    if not text:
        return None
    match = URL_RE.search(text)
    if not match:
        return None
    return match.group(0).rstrip(".,!?;:)]}")


def parse_supported_url(raw_url: str) -> ParsedUrl:
    parsed = urlparse(raw_url)
    host = (parsed.hostname or "").lower()
    path = parsed.path or ""

    if host.startswith("www."):
        host = host[4:]

    # YouTube
    if host in {"youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be", "youtube-nocookie.com"}:
        if host != "youtu.be" and path.rstrip("/") == "/playlist":
            raise UnsupportedPlaylistError()
        if host != "youtu.be" and path.startswith("/live") and len(path.strip("/").split("/")) < 2:
            raise UnsupportedUrlError()
        # Normalize watch URLs by keeping single video parameter when list= is attached
        if host != "youtu.be" and path == "/watch":
            qs = parse_qs(parsed.query)
            if "v" not in qs and "list" in qs:
                raise UnsupportedPlaylistError()
        return ParsedUrl(url=raw_url, platform="youtube")

    # Instagram
    if host in {"instagram.com", "m.instagram.com", "instagr.am"}:
        if "/stories/" in path.lower():
            raise UnsupportedStoriesError()
        return ParsedUrl(url=raw_url, platform="instagram")

    # Pinterest (pinterest.com, pin.it, regional pinterest.* domains)
    if host == "pin.it" or host == "pinterest.com" or host.endswith(".pinterest.com") or host.startswith("pinterest."):
        return ParsedUrl(url=raw_url, platform="pinterest")

    raise UnsupportedUrlError()
