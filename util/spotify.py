from base64 import b64encode

from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())

import json
import os
import random

import requests

SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_SECRET_ID = os.getenv("SPOTIFY_SECRET_ID")
BASE_URL = os.getenv("BASE_URL")

REDIRECT_URI = "{}/callback".format(BASE_URL)

# scope user-read-currently-playing,user-read-recently-played
SPOTIFY_URL_REFRESH_TOKEN = "https://accounts.spotify.com/api/token"
SPOTIFY_URL_NOW_PLAYING = "https://api.spotify.com/v1/me/player/currently-playing?additional_types=track,episode"
SPOTIFY_URL_RECENTLY_PLAY = (
    "https://api.spotify.com/v1/me/player/recently-played?limit=10"
)

SPOTIFY_URL_GENERATE_TOKEN = "https://accounts.spotify.com/api/token"
SPOTIFY_URL_USER_INFO = "https://api.spotify.com/v1/me"
REQUEST_TIMEOUT = 6


class InvalidTokenError(Exception):
    pass


class SpotifyUpstreamError(Exception):
    pass


def get_authorization():

    return b64encode(f"{SPOTIFY_CLIENT_ID}:{SPOTIFY_SECRET_ID}".encode()).decode(
        "ascii"
    )


def generate_token(authorization_code):

    data = {
        "grant_type": "authorization_code",
        "redirect_uri": REDIRECT_URI,
        "code": authorization_code,
    }

    headers = {"Authorization": f"Basic {get_authorization()}"}

    response = requests.post(
        SPOTIFY_URL_GENERATE_TOKEN,
        data=data,
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    response_json = response.json()

    return response_json


def refresh_token(refresh_token):

    data = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
    }

    headers = {"Authorization": f"Basic {get_authorization()}"}

    try:
        response = requests.post(
            SPOTIFY_URL_REFRESH_TOKEN,
            data=data,
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise SpotifyUpstreamError(str(exc)) from exc

    if response.status_code == 429 or response.status_code >= 500:
        raise SpotifyUpstreamError(
            f"Spotify token refresh HTTP {response.status_code}"
        )

    try:
        response_json = response.json()
    except ValueError as exc:
        raise SpotifyUpstreamError("Invalid Spotify token refresh JSON") from exc

    return response_json


def get_user_profile_raw(access_token):
    """Return the raw Response object for flexible error handling by callers."""
    headers = {"Authorization": f"Bearer {access_token}"}
    return requests.get(
        SPOTIFY_URL_USER_INFO, headers=headers, timeout=REQUEST_TIMEOUT
    )


def get_user_profile(access_token):

    headers = {"Authorization": f"Bearer {access_token}"}

    response = requests.get(
        SPOTIFY_URL_USER_INFO, headers=headers, timeout=REQUEST_TIMEOUT
    )
    response_json = response.json()

    return response_json


def _parse_player_response(response):
    if response.status_code == 204:
        return {}
    if response.status_code == 401:
        raise InvalidTokenError("Spotify access token rejected (401)")
    if response.status_code in (403, 429) or response.status_code >= 500:
        raise SpotifyUpstreamError(f"Spotify API HTTP {response.status_code}")

    try:
        payload = response.json()
    except ValueError as exc:
        raise SpotifyUpstreamError("Invalid Spotify JSON response") from exc

    if not isinstance(payload, dict):
        raise SpotifyUpstreamError("Unexpected Spotify payload")
    if "error" in payload:
        raise SpotifyUpstreamError(str(payload["error"]))
    return payload


def get_recently_play(access_token):

    headers = {"Authorization": f"Bearer {access_token}"}

    try:
        response = requests.get(
            SPOTIFY_URL_RECENTLY_PLAY, headers=headers, timeout=REQUEST_TIMEOUT
        )
    except requests.RequestException as exc:
        raise SpotifyUpstreamError(str(exc)) from exc

    return _parse_player_response(response)


def get_now_playing(access_token):

    headers = {"Authorization": f"Bearer {access_token}"}

    try:
        response = requests.get(
            SPOTIFY_URL_NOW_PLAYING, headers=headers, timeout=REQUEST_TIMEOUT
        )
    except requests.RequestException as exc:
        raise SpotifyUpstreamError(str(exc)) from exc

    return _parse_player_response(response)
