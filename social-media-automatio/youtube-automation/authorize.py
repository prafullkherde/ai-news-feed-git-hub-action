"""One-time local OAuth consent helper for YouTube automation."""

import argparse
import json
import os
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube.upload",
]


def main():
    parser = argparse.ArgumentParser(
        description="Authorize the YouTube channel and save refresh credentials locally."
    )
    parser.add_argument(
        "--client-secrets",
        required=True,
        help="Path to the OAuth Desktop client JSON downloaded from Google Cloud.",
    )
    parser.add_argument(
        "--output",
        default="youtube-oauth.json",
        help="Output file path (default: youtube-oauth.json in the current directory).",
    )
    args = parser.parse_args()

    client_secrets = Path(args.client_secrets).expanduser().resolve()
    output = Path(args.output).expanduser().resolve()
    if not client_secrets.is_file():
        parser.error(f"OAuth client JSON does not exist: {client_secrets}")

    repository_root = Path(__file__).resolve().parents[2]
    if output == repository_root or repository_root in output.parents:
        parser.error("Choose an output path outside the checked-out repository.")

    flow = InstalledAppFlow.from_client_secrets_file(
        str(client_secrets),
        scopes=SCOPES,
    )
    credentials = flow.run_local_server(
        port=0,
        access_type="offline",
        prompt="consent",
    )
    if not credentials.refresh_token:
        raise RuntimeError(
            "Google returned no refresh token. Revoke the app's access and authorize again."
        )

    output.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(
        {
            "client_id": credentials.client_id,
            "client_secret": credentials.client_secret,
            "refresh_token": credentials.refresh_token,
        },
        indent=2,
    ) + "\n"
    descriptor = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as credentials_file:
        credentials_file.write(payload)
    print(f"OAuth credentials saved to {output}; do not commit or share this file.")


if __name__ == "__main__":
    main()
