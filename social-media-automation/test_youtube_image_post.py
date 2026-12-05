"""One-off smoke test for YouTube Community image posts."""

import mimetypes
import os
from pathlib import Path

import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
IMAGE_UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/posts/image"
POST_INSERT_URL = "https://www.googleapis.com/youtube/v3/posts"
MAX_IMAGE_BYTES = 16 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}


def fail_for_api_error(response, operation):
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


def get_access_token():
    credentials = {
        "client_id": os.environ.get("YOUTUBE_CLIENT_ID"),
        "client_secret": os.environ.get("YOUTUBE_CLIENT_SECRET"),
        "refresh_token": os.environ.get("YOUTUBE_REFRESH_TOKEN"),
    }
    missing = [key for key, value in credentials.items() if not value]
    if missing:
        names = ", ".join(f"YOUTUBE_{key.upper()}" for key in missing)
        raise RuntimeError(f"Missing required GitHub Actions secrets: {names}")

    response = requests.post(
        TOKEN_URL,
        data={
            **credentials,
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    fail_for_api_error(response, "OAuth token refresh")
    access_token = response.json().get("access_token")
    if not access_token:
        raise RuntimeError("Google OAuth response did not contain an access_token")
    return access_token


def resolve_image(image_path):
    workspace = Path(__file__).resolve().parents[1]
    path = (workspace / image_path).resolve()
    try:
        path.relative_to(workspace)
    except ValueError as exc:
        raise RuntimeError("Image path must stay inside the checked-out repository") from exc

    if not path.is_file():
        raise RuntimeError(f"Image file does not exist: {image_path}")

    size = path.stat().st_size
    if size > MAX_IMAGE_BYTES:
        raise RuntimeError("Image exceeds YouTube's 16 MB upload limit")

    content_type = mimetypes.guess_type(path.name)[0]
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise RuntimeError("Image must be PNG, JPEG, GIF, or WebP")
    return path, content_type


def upload_image(access_token, channel_id, image_path):
    path, content_type = resolve_image(image_path)
    with path.open("rb") as image_file:
        response = requests.post(
            IMAGE_UPLOAD_URL,
            params={"channelId": channel_id},
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": content_type,
            },
            data=image_file,
            timeout=120,
        )
    fail_for_api_error(response, "image upload")

    upload_token = response.json().get("imageUploadToken")
    if not upload_token:
        raise RuntimeError("YouTube image upload response did not contain imageUploadToken")
    print(f"Image upload succeeded ({path.name}, {path.stat().st_size} bytes).")
    return upload_token


def create_image_post(access_token, channel_id, upload_token, caption):
    body = {
        "snippet": {"channelId": channel_id},
        "attachments": {"imageAttachments": [{"uploadToken": upload_token}]},
    }
    if caption:
        body["snippet"]["textDisplay"] = caption

    response = requests.post(
        POST_INSERT_URL,
        params={"part": "snippet,attachments"},
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        json=body,
        timeout=30,
    )
    fail_for_api_error(response, "post creation")
    post = response.json()
    post_id = post.get("id")
    if not post_id:
        raise RuntimeError("YouTube post response did not contain a post ID")
    print(f"Community image post published successfully (post ID: {post_id}).")
    return post_id


def main():
    channel_id = os.environ.get("YOUTUBE_CHANNEL_ID", "").strip()
    if not channel_id:
        raise RuntimeError("Set the workflow's channel_id input")

    image_path = os.environ.get(
        "YOUTUBE_IMAGE_PATH",
        "social-media-automation/carousel-images/t1/slide_1.png",
    )
    caption = os.environ.get("YOUTUBE_POST_CAPTION", "").strip()
    publish_post = os.environ.get("YOUTUBE_PUBLISH_POST", "false").lower() == "true"

    access_token = get_access_token()
    upload_token = upload_image(access_token, channel_id, image_path)
    if not publish_post:
        print("Upload-only test complete; no public post was created.")
        return

    create_image_post(access_token, channel_id, upload_token, caption)


if __name__ == "__main__":
    try:
        main()
    except (requests.RequestException, RuntimeError) as error:
        raise SystemExit(str(error)) from error
