"""Manually test uploading one image to a YouTube Community post."""

import mimetypes
import os
from pathlib import Path

import requests

from common import (
    IMAGE_UPLOAD_URL,
    POST_INSERT_URL,
    ensure_api_success,
    get_access_token,
)

MAX_IMAGE_BYTES = 16 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}


def resolve_image(image_path):
    repository_root = Path(__file__).resolve().parents[2]
    path = (repository_root / image_path).resolve()
    try:
        path.relative_to(repository_root)
    except ValueError as error:
        raise RuntimeError("Image path must stay inside the checked-out repository") from error

    if not path.is_file():
        raise RuntimeError(f"Image file does not exist: {image_path}")
    if path.stat().st_size > MAX_IMAGE_BYTES:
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
    ensure_api_success(response, "image upload")

    upload_token = response.json().get("imageUploadToken")
    if not upload_token:
        raise RuntimeError("Image upload response did not contain imageUploadToken")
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
    ensure_api_success(response, "post creation")
    post_id = response.json().get("id")
    if not post_id:
        raise RuntimeError("Post creation response did not contain a post ID")
    print(f"Community image post published successfully (post ID: {post_id}).")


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
