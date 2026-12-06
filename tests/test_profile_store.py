import json
import os
import sys
import time
from unittest.mock import MagicMock, patch

import pytest
import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from util import profile_store, spotify  # noqa: E402


SAMPLE_TRACK = {
    "currently_playing_type": "track",
    "name": "MONTAGEM ZORA",
    "uri": "spotify:track:123456",
    "duration_ms": 180_000,
    "artists": [{"name": "WUYS"}],
    "album": {
        "images": [
            {"url": "https://i.scdn.co/image/ab67616d0000b2730123456789"},
            {"url": "https://i.scdn.co/image/ab67616d00001e020123456789"},
        ]
    },
    "extra_private_field": "should-not-be-saved",
}


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


def test_profile_store_from_env_vars_and_opt_out():
    assert profile_store.profile_store_from_env({}) is None
    assert (
        profile_store.profile_store_from_env(
            {
                "KV_REST_API_URL": "https://kv.example.upstash.io/",
                "KV_REST_API_TOKEN": "tok_123",
                "PROFILE_STORE": "off",
            }
        )
        is None
    )
    assert (
        profile_store.profile_store_from_env(
            {
                "KV_REST_API_URL": "http://remote.example.com",
                "KV_REST_API_TOKEN": "tok_123",
            }
        )
        is None
    )

    kv_store = profile_store.profile_store_from_env(
        {
            "KV_REST_API_URL": "https://kv.example.upstash.io/",
            "KV_REST_API_TOKEN": "tok_kv",
            "PROFILE_STORE": "",
        }
    )
    assert kv_store is not None
    assert kv_store.endpoint == "https://kv.example.upstash.io"

    upstash_store = profile_store.profile_store_from_env(
        {
            "UPSTASH_REDIS_REST_URL": "https://upstash.example.io",
            "UPSTASH_REDIS_REST_TOKEN": "tok_upstash",
        }
    )
    assert upstash_store is not None

    local_store = profile_store.profile_store_from_env(
        {
            "KV_REST_API_URL": "http://localhost:8079",
            "KV_REST_API_TOKEN": "tok_local",
        }
    )
    assert local_store is not None


def test_sanitization_and_tampered_snapshot_rejection():
    clean = profile_store.sanitize_track_item(SAMPLE_TRACK)
    assert clean is not None
    assert "extra_private_field" not in clean
    assert clean["artists"] == [{"name": "WUYS"}]
    assert len(clean["album"]["images"]) == 2

    # Evil cover URL and non-Spotify URI are stripped/rejected.
    bad_cover = {
        **SAMPLE_TRACK,
        "album": {
            "images": [
                {"url": "https://evil.example/a.jpg"},
                {"url": "https://i.scdn.co/image/good"},
            ]
        },
    }
    cleaned_cover = profile_store.sanitize_track_item(bad_cover)
    assert cleaned_cover is not None
    assert cleaned_cover["album"]["images"] == [
        {"url": "https://i.scdn.co/image/good"}
    ]
    assert profile_store.sanitize_track_item({**SAMPLE_TRACK, "uri": "https://evil.com"}) is None

    now = time.time()
    raw_valid = json.dumps(
        {
            "v": 1,
            "uid": "user_1",
            "saved_at": now,
            "is_now_playing": True,
            "progress_ms": 10_000,
            "duration_ms": 180_000,
            "item": clean,
        }
    )
    assert profile_store.parse_stored_snapshot("user_1", raw_valid) is not None
    assert profile_store.parse_stored_snapshot("other_user", raw_valid) is None
    assert profile_store.parse_stored_snapshot("user_1", "{bad json") is None


def test_store_load_and_save_round_trip():
    saved_bodies = []

    def post_fn(url, headers=None, json=None, timeout=None):
        assert headers["Authorization"] == "Bearer tok_1"
        if json[0] == "SET":
            saved_bodies.append(json[2])
            return FakeResponse(200, {"result": "OK"})
        if json[0] == "GETEX":
            return FakeResponse(200, {"result": saved_bodies[-1] if saved_bodies else None})
        return FakeResponse(404, {})

    store = profile_store.UpstashProfileStore(
        "https://kv.example.upstash.io", "tok_1", post_fn=post_fn
    )
    store.save("u1", SAMPLE_TRACK, True, 45_000, 180_000, now=1_700_000_000.0)
    loaded = store.load("u1")
    assert loaded is not None
    assert loaded["uid"] == "u1"
    assert loaded["is_now_playing"] is True
    assert loaded["progress_ms"] == 45_000


def test_get_song_info_always_fetches_live_track_and_updates_store():
    from api import view

    live_payload = {
        "currently_playing_type": "track",
        "progress_ms": 12_000,
        "item": {
            **SAMPLE_TRACK,
            "name": "Amor Na Praia",
            "artists": [{"name": "Flame Runner"}],
            "uri": "spotify:track:999999",
            "duration_ms": 88_000,
        },
    }
    mock_store = MagicMock()

    with patch("api.view.profile_store.profile_store_from_env", return_value=mock_store), patch(
        "api.view.get_access_token", return_value="access_ok"
    ) as mock_tok, patch("api.view.spotify.get_now_playing", return_value=live_payload):
        item, is_playing, progress_ms, duration_ms = view.get_song_info("u_live", False)

    assert item["name"] == "Amor Na Praia"
    assert is_playing is True
    assert progress_ms == 12_000
    assert duration_ms == 88_000
    mock_tok.assert_called_once_with("u_live")
    mock_store.load.assert_not_called()
    mock_store.save.assert_called_once()
    saved_args = mock_store.save.call_args[0]
    assert saved_args[1]["name"] == "Amor Na Praia"


def test_get_song_info_falls_back_to_stale_store_on_spotify_429():
    from api import view

    stale_snapshot = {
        "v": 1,
        "uid": "u_rate",
        "saved_at": time.time() - 120,
        "is_now_playing": True,
        "progress_ms": 20_000,
        "duration_ms": 180_000,
        "item": profile_store.sanitize_track_item(SAMPLE_TRACK),
    }
    mock_store = MagicMock()
    mock_store.load.return_value = stale_snapshot

    with patch("api.view.profile_store.profile_store_from_env", return_value=mock_store), patch(
        "api.view.get_access_token", return_value="access_ok"
    ), patch(
        "api.view.spotify.get_now_playing",
        side_effect=spotify.SpotifyUpstreamError("Spotify API HTTP 429"),
    ):
        item, is_playing, progress_ms, duration_ms = view.get_song_info("u_rate", False)

    assert item["name"] == "MONTAGEM ZORA"
    assert is_playing is True
    assert 139_000 <= progress_ms <= 145_000
    assert duration_ms == 180_000


def test_get_song_info_show_offline_preserves_cached_recent_track_and_re_raises_revoked():
    from api import view

    cached_snapshot = {
        "v": 1,
        "uid": "u_off",
        "saved_at": time.time() - 60,
        "is_now_playing": False,
        "progress_ms": None,
        "duration_ms": 180_000,
        "item": profile_store.sanitize_track_item(SAMPLE_TRACK),
    }
    mock_store = MagicMock()
    mock_store.load.return_value = cached_snapshot

    with patch("api.view.profile_store.profile_store_from_env", return_value=mock_store), patch(
        "api.view.get_access_token", return_value="access_ok"
    ), patch("api.view.spotify.get_now_playing", return_value={}):
        res = view.get_song_info("u_off", True)

    assert res == (None, False, None, None)
    mock_store.load.assert_not_called()
    mock_store.save.assert_not_called()

    # Revoked token still raises InvalidTokenError instead of silently serving stale track.
    with patch("api.view.profile_store.profile_store_from_env", return_value=mock_store), patch(
        "api.view.get_access_token", return_value=None
    ):
        with pytest.raises(spotify.InvalidTokenError):
            view.get_song_info("u_off", False)


def test_spotify_upstream_error_mapping():
    with patch(
        "util.spotify.requests.get",
        return_value=FakeResponse(429, {"error": {"status": 429}}),
    ):
        with pytest.raises(spotify.SpotifyUpstreamError):
            spotify.get_now_playing("tok")

    with patch(
        "util.spotify.requests.get",
        return_value=FakeResponse(401, {"error": {"status": 401}}),
    ):
        with pytest.raises(spotify.InvalidTokenError):
            spotify.get_now_playing("tok")

    with patch(
        "util.spotify.requests.get",
        side_effect=requests.Timeout("timed out"),
    ):
        with pytest.raises(spotify.SpotifyUpstreamError):
            spotify.get_recently_play("tok")
