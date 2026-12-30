"""
ListenBrainz API integration module.

Uses the public ListenBrainz API to fetch currently playing or recently
played tracks. Free, and needs no API key for public profiles.
Requires environment variable:
    - LISTENBRAINZ_USERNAME: The ListenBrainz username to fetch tracks for
"""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import requests

from .config import listenbrainz_config
from .exceptions import APIError, NoTracksError
from .lastfm import DEFAULT_AUDIO_FEATURES, _fetch_album_art_from_deezer


def is_configured() -> bool:
    """Check if the ListenBrainz username is set."""
    return listenbrainz_config.is_configured()


def _get_listens(endpoint: str) -> list[dict[str, Any]]:
    """
    Fetch listens for the configured user.

    Args:
        endpoint: "playing-now" or "listens"

    Raises:
        APIError: If the request fails
    """
    username = quote(listenbrainz_config.username, safe="")
    try:
        response = requests.get(
            f"{listenbrainz_config.api_url}/user/{username}/{endpoint}",
            params={"count": 1} if endpoint == "listens" else None,
            timeout=10,
        )
        if response.status_code == 204:
            return []
        if not response.ok:
            raise APIError("ListenBrainz", response.status_code, response.text)
        return response.json().get("payload", {}).get("listens", [])
    except requests.RequestException as e:
        raise APIError("ListenBrainz", 0, str(e)) from e


def _get_album_art_url(metadata: dict[str, Any]) -> str:
    """Find cover art: Deezer first (fast), then the Cover Art Archive."""
    url = _fetch_album_art_from_deezer(
        metadata.get("artist_name", ""), metadata.get("track_name", "")
    )
    if url:
        return url

    mapping = metadata.get("mbid_mapping") or {}
    release_mbid = mapping.get("caa_release_mbid")
    caa_id = mapping.get("caa_id")
    if release_mbid and caa_id:
        return f"https://coverartarchive.org/release/{release_mbid}/{caa_id}-250.jpg"
    return ""


def _get_track_url(metadata: dict[str, Any]) -> str:
    """Find the track's Spotify URL, falling back to a Spotify search."""
    info = metadata.get("additional_info") or {}
    mapping = metadata.get("mbid_mapping") or {}
    candidates = [info.get("spotify_id"), info.get("origin_url")]
    candidates += [rel.get("url") for rel in mapping.get("url_rels") or []]
    for url in candidates:
        if url and url.startswith("https://open.spotify.com/"):
            return url

    query = f"{metadata.get('artist_name', '')} {metadata.get('track_name', '')}"
    return f"https://open.spotify.com/search/{quote(query.strip(), safe='')}"


def get_now_playing() -> dict[str, Any]:
    """
    Get the currently playing or most recently played track.

    Returns the same normalized structure as the other service modules.

    Raises:
        NoTracksError: If no tracks are available
        APIError: If the API request fails
    """
    listens = _get_listens("playing-now")
    is_playing = bool(listens)
    if not listens:
        listens = _get_listens("listens")
    if not listens:
        raise NoTracksError("ListenBrainz")

    metadata = listens[0].get("track_metadata", {})
    mapping = metadata.get("mbid_mapping") or {}
    artist_mbids = mapping.get("artist_mbids") or []

    return {
        "is_playing": is_playing,
        "track_name": metadata.get("track_name") or "Unknown Track",
        "artist_name": metadata.get("artist_name") or "Unknown Artist",
        "album_name": metadata.get("release_name") or "Unknown Album",
        "album_art_url": _get_album_art_url(metadata),
        "track_url": _get_track_url(metadata),
        "artist_url": (
            f"https://listenbrainz.org/artist/{artist_mbids[0]}/" if artist_mbids else ""
        ),
        "audio_features": DEFAULT_AUDIO_FEATURES.copy(),
    }
