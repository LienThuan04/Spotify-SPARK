"""Durable "last good track snapshot" fallback store for Spotify-SPARK.

Backed by Upstash Redis / Vercel KV over its REST API (`requests` only, zero
extra runtime dependencies). Activates automatically when
`KV_REST_API_URL`/`KV_REST_API_TOKEN` or
`UPSTASH_REDIS_REST_URL`/`UPSTASH_REDIS_REST_TOKEN` are set; setting
`PROFILE_STORE=off` disables it cleanly.

Normal renders always fetch the live track from Spotify first and persist
the result so any transient `429` rate limit, `5xx`, timeout, or Firestore
error falls back cleanly to the last known good track without blocking
live track switches.

Entries store only public display fields (track/episode title, artist/show,
Spotify URI, duration/progress, and allowlisted Spotify CDN artwork URLs) —
never OAuth tokens, emails, or arbitrary payload data.
"""

from __future__ import annotations

import copy
import json
import math
import os
import time
from urllib.parse import urlparse

import requests

TRACK_STORE_TTL_SECONDS = 7 * 24 * 60 * 60
FRESH_TTL_SECONDS = 25
STALE_PLAYING_MAX_AGE_SECONDS = 180
LOAD_TIMEOUT_SECONDS = 0.8
SAVE_TIMEOUT_SECONDS = 1.5
KEY_PREFIX = "spark:track:v1:"

ALLOWED_IMAGE_HOSTS = ("i.scdn.co", "mosaic.scdn.co")
ALLOWED_IMAGE_SUFFIXES = (".scdn.co", ".spotifycdn.com")


def _is_allowed_store_url(raw_url: str) -> bool:
    try:
        parsed = urlparse(raw_url)
    except Exception:
        return False
    if not parsed.hostname or parsed.username or parsed.password:
        return False
    if parsed.scheme == "https":
        return True
    return parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1")


def _is_allowed_image_url(raw_url: object) -> str | None:
    if not isinstance(raw_url, str) or len(raw_url) > 2048:
        return None
    try:
        parsed = urlparse(raw_url)
    except Exception:
        return None
    host = (parsed.hostname or "").lower()
    if (
        parsed.scheme != "https"
        or not host
        or parsed.username
        or parsed.password
        or parsed.port is not None
    ):
        return None
    if host in ALLOWED_IMAGE_HOSTS or host.endswith(ALLOWED_IMAGE_SUFFIXES):
        return raw_url
    return None


def _sanitize_images(images: object) -> list[dict[str, str]]:
    if not isinstance(images, list):
        return []
    out: list[dict[str, str]] = []
    for entry in images[:4]:
        if not isinstance(entry, dict):
            continue
        url = _is_allowed_image_url(entry.get("url"))
        if url:
            out.append({"url": url})
    return out


def _as_int(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value) or value < 0:
        return None
    return int(value)


def sanitize_track_item(item: object) -> dict | None:
    """Keep only public card fields and allowlisted Spotify CDN artwork URLs."""
    if not isinstance(item, dict):
        return None
    name = item.get("name")
    uri = item.get("uri")
    if not isinstance(name, str) or not name.strip():
        return None
    if not isinstance(uri, str) or not uri.startswith("spotify:"):
        return None

    kind = item.get("currently_playing_type")
    if kind not in ("track", "episode"):
        kind = "episode" if isinstance(item.get("show"), dict) else "track"

    sanitized: dict = {
        "currently_playing_type": kind,
        "name": name[:300],
        "uri": uri[:300],
    }
    duration_ms = _as_int(item.get("duration_ms"))
    if duration_ms is not None:
        sanitized["duration_ms"] = duration_ms

    if kind == "episode":
        show = item.get("show")
        publisher = (
            show.get("publisher")
            if isinstance(show, dict) and isinstance(show.get("publisher"), str)
            else ""
        )
        if not publisher.strip():
            return None
        sanitized["show"] = {"publisher": publisher[:200]}
        sanitized["images"] = _sanitize_images(item.get("images"))
    else:
        artists = item.get("artists")
        if not isinstance(artists, list) or not artists:
            return None
        first_artist = artists[0]
        artist_name = (
            first_artist.get("name")
            if isinstance(first_artist, dict)
            and isinstance(first_artist.get("name"), str)
            else ""
        )
        if not artist_name.strip():
            return None
        sanitized["artists"] = [{"name": artist_name[:200]}]
        album = item.get("album")
        album_images = album.get("images") if isinstance(album, dict) else None
        sanitized["album"] = {"images": _sanitize_images(album_images)}

    return sanitized


def parse_stored_snapshot(uid: str, raw: object) -> dict | None:
    """Validate one stored envelope for `uid`; anything unexpected reads as a miss."""
    if not isinstance(uid, str) or not uid or not isinstance(raw, str):
        return None
    try:
        body = json.loads(raw)
    except Exception:
        return None
    if not isinstance(body, dict) or body.get("v") != 1 or body.get("uid") != uid:
        return None
    saved_at = body.get("saved_at")
    if (
        isinstance(saved_at, bool)
        or not isinstance(saved_at, (int, float))
        or not math.isfinite(saved_at)
        or saved_at <= 0
    ):
        return None

    raw_item = body.get("item")
    if raw_item is None:
        item = None
    else:
        item = sanitize_track_item(raw_item)
        if item is None:
            return None

    return {
        "v": 1,
        "uid": uid,
        "saved_at": float(saved_at),
        "is_now_playing": bool(body.get("is_now_playing", False)) and item is not None,
        "progress_ms": _as_int(body.get("progress_ms")) if item is not None else None,
        "duration_ms": _as_int(body.get("duration_ms")) if item is not None else None,
        "item": item,
    }


class UpstashProfileStore:
    def __init__(self, url: str, token: str, post_fn=None):
        self.endpoint = url.rstrip("/")
        self.token = token
        self._post = post_fn or requests.post

    def _command(self, args: list, timeout_seconds: float):
        response = self._post(
            self.endpoint,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
            json=args,
            timeout=timeout_seconds,
        )
        if response.status_code != 200:
            raise RuntimeError(f"Store HTTP {response.status_code}")
        payload = response.json()
        if not isinstance(payload, dict) or payload.get("error"):
            raise RuntimeError(str((payload or {}).get("error", "Invalid response")))
        return payload.get("result")

    def load(self, uid: str) -> dict | None:
        try:
            raw = self._command(
                ["GETEX", KEY_PREFIX + uid, "EX", TRACK_STORE_TTL_SECONDS],
                LOAD_TIMEOUT_SECONDS,
            )
            return parse_stored_snapshot(uid, raw)
        except Exception:
            return None

    def save(
        self,
        uid: str,
        item: dict | None,
        is_now_playing: bool,
        progress_ms: int | None,
        duration_ms: int | None,
        now: float | None = None,
    ) -> None:
        try:
            clean_item = sanitize_track_item(item) if item is not None else None
            if item is not None and clean_item is None:
                return
            envelope = {
                "v": 1,
                "uid": uid,
                "saved_at": float(time.time() if now is None else now),
                "is_now_playing": bool(is_now_playing) and clean_item is not None,
                "progress_ms": _as_int(progress_ms) if clean_item is not None else None,
                "duration_ms": _as_int(duration_ms) if clean_item is not None else None,
                "item": clean_item,
            }
            self._command(
                [
                    "SET",
                    KEY_PREFIX + uid,
                    json.dumps(envelope, separators=(",", ":")),
                    "EX",
                    TRACK_STORE_TTL_SECONDS,
                ],
                SAVE_TIMEOUT_SECONDS,
            )
        except Exception:
            # Fail-open: cache persistence must never break card rendering.
            pass


def profile_store_from_env(env=None, post_fn=None) -> UpstashProfileStore | None:
    """Return the configured store, or `None` when disabled or credentials are missing."""
    source = os.environ if env is None else env
    if (source.get("PROFILE_STORE") or "").strip().lower() == "off":
        return None
    url = (
        source.get("KV_REST_API_URL") or source.get("UPSTASH_REDIS_REST_URL") or ""
    ).strip()
    token = (
        source.get("KV_REST_API_TOKEN") or source.get("UPSTASH_REDIS_REST_TOKEN") or ""
    ).strip()
    if not url or not token or not _is_allowed_store_url(url):
        return None
    return UpstashProfileStore(url, token, post_fn=post_fn)


def snapshot_to_song_info(
    snapshot: dict,
    show_offline: bool,
    now: float | None = None,
    stale_fallback: bool = False,
):
    """Convert a cached snapshot into `(item, is_now_playing, progress_ms, duration_ms, is_fresh)`."""
    current_ts = time.time() if now is None else float(now)
    age_s = max(0.0, current_ts - float(snapshot["saved_at"]))
    is_fresh = age_s < FRESH_TTL_SECONDS

    raw_item = snapshot.get("item")
    item = copy.deepcopy(raw_item) if isinstance(raw_item, dict) else None
    is_now_playing = bool(snapshot.get("is_now_playing")) and item is not None
    progress_ms = snapshot.get("progress_ms")
    duration_ms = snapshot.get("duration_ms")

    if is_now_playing and item is not None:
        if progress_ms is not None:
            progress_ms = progress_ms + int(age_s * 1000)
        if (
            duration_ms is not None
            and progress_ms is not None
            and progress_ms >= duration_ms
        ) or (stale_fallback and age_s > STALE_PLAYING_MAX_AGE_SECONDS):
            is_now_playing = False
            progress_ms = None

    if not is_now_playing and show_offline:
        return None, False, None, None, is_fresh
    if item is None:
        return None, False, None, None, is_fresh
    return item, is_now_playing, progress_ms, duration_ms, is_fresh
