"""Shared OAuth and API helpers for YouTube automation."""

import json
import os

import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
YOUTUBE_API_BASE_URL = "https://www.googleapis.com/youtube/v3"
IMAGE_UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/posts/image"
POST_INSERT_URL = f"{YOUTUBE_API_BASE_URL}/posts"


def get_access_token():
    """Exchange the configured OAuth refresh token for an access token."""
    raw_credentials = os.environ.get("YOUTUBE_OAUTH_CREDENTIALS")
    if not raw_credentials:
        raise RuntimeError("Missing YOUTUBE_OAUTH_CREDENTIALS GitHub Actions secret")

    try:
        credentials = json.loads(raw_credentials)
    except json.JSONDecodeError as error:
        raise RuntimeError("YOUTUBE_OAUTH_CREDENTIALS must contain valid JSON") from error

    required = ("client_id", "client_secret", "refresh_token")
    missing = [key for key in required if not credentials.get(key)]
    if missing:
        raise RuntimeError(
            "OAuth credentials JSON is missing: " + ", ".join(missing)
        )

    response = requests.post(
        TOKEN_URL,
        data={
            "client_id": credentials["client_id"],
            "client_secret": credentials["client_secret"],
            "refresh_token": credentials["refresh_token"],
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    ensure_api_success(response, "OAuth token refresh")
    access_token = response.json().get("access_token")
    if not access_token:
        raise RuntimeError("Google OAuth response did not contain an access_token")
    return access_token


def ensure_api_success(response, operation):
    """Raise a readable error for a failed Google or YouTube API response."""
    if response.ok:
        return

    try:
        error = response.json().get("error", {})
        detail = error.get("message", response.text[:500])
        reasons = [
            item.get("reason")
            for item in error.get("errors", [])
            if item.get("reason")
        ]
        if reasons:
            detail = f"{', '.join(reasons)}: {detail}"
    except (ValueError, AttributeError):
        detail = response.text[:500]

    raise RuntimeError(f"YouTube {operation} failed ({response.status_code}): {detail}")
