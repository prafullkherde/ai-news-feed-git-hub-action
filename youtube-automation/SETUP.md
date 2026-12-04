# YouTube Upload Setup

This guide prepares Google and GitHub credentials for the planned uploader.
There is no YouTube workflow in this repository yet, so adding credentials
alone will not start uploads.

## 1. Prepare the channel

1. Sign in to the Google account that owns or manages the target YouTube
   channel.
2. Confirm the channel is created, active, and able to upload videos in YouTube
   Studio.
3. Decide which channel/account should own the uploads. OAuth consent is
   granted by a real Google user; do not use a service account as a shortcut.

## 2. Create and configure a Google Cloud project

1. Open [Google Cloud Console](https://console.cloud.google.com/) and create a
   dedicated project (or select an existing project reserved for this
   automation).
2. In **APIs & Services → Library**, enable **YouTube Data API v3**.
3. In **Google Auth Platform / OAuth consent screen**, configure the app name,
   support email, audience, and contact details requested by the current
   console. If the console offers **Personal** mode and only your own account
   needs access, assess that option first; Google's current guidance says
   Personal mode is not subject to the 7-day test-user token expiry or OAuth
   verification requirement.
4. If you use an External audience and leave the app in Testing, add the
   Google account for the YouTube channel as a test user. Testing-mode
   refresh tokens can expire after seven days for the YouTube upload scope;
   this is suitable only for an initial short test, not dependable scheduled
   automation.
5. Review the current publishing/verification prompts in the console.
   Complete any applicable OAuth verification before treating the token as a
   durable production credential. Keep this separate from YouTube's API
   compliance audit, which is currently only needed when requesting quota
   beyond the default allocation.
6. In **APIs & Services → Credentials**, create an OAuth client ID of type
   **Desktop app**. Download the JSON client configuration and keep it outside
   the repository.

## 3. Authorize the channel once on a trusted machine

The first authorization needs an interactive browser sign-in, so perform it
locally rather than trying to open a browser inside a GitHub-hosted runner.
Use the official Google Python client libraries and request only:

```text
https://www.googleapis.com/auth/youtube.upload
```

The one-time helper should use an offline OAuth flow and force consent when
needed so Google returns a refresh token. Confirm that the resulting authorized
user credentials include a refresh token, then store the client configuration
and token JSON securely. Do not paste either file into an issue, commit, log,
artifact, or chat. Do not print the token JSON while troubleshooting.

If a token expires or is revoked, re-authorize on the trusted machine and
replace the GitHub secret. Changing an app from Testing to another status does
not revive a token that has already expired.

## 4. Add GitHub Actions secrets

After the uploader workflow exists, open the repository's **Settings → Secrets
and variables → Actions** and add these repository or environment secrets:

| Secret | Value |
|---|---|
| `YOUTUBE_CLIENT_SECRETS_JSON` | Full contents of the downloaded OAuth Desktop client JSON |
| `YOUTUBE_TOKEN_JSON` | Authorized user token JSON, including the refresh token |

Use a protected GitHub Environment for production credentials if the
repository's approval settings are configured. Never put secrets in workflow
inputs, variables, checked-in files, or generated logs. The uploader should
write secret JSON to a temporary file with restrictive permissions, use it,
and remove it on exit.

No YouTube API key is needed for an OAuth-authenticated upload. An API key
does not grant permission to upload.

## 5. Prepare the video and metadata

For each upload, prepare:

- The video file in a supported format, with valid video and audio streams.
- A title and description within YouTube's current limits.
- Tags and a valid category ID, if used.
- An explicit `private`, `unlisted`, or `public` privacy status; testing should
  begin as private or unlisted.
- Audience and disclosure decisions, including made-for-kids, paid promotion,
  and altered/synthetic content where applicable.
- For a Short, square or vertical framing and a duration of at most three
  minutes under current Shorts guidance.

Validate local media metadata (for example with `ffprobe`) before upload.
Respect rights to all footage, audio, imagery, and generated assets.

## 6. First workflow runs (after implementation)

1. Add a manually dispatched workflow only; do not add `schedule` yet.
2. Use a small, approved test video and upload it as **private** or
   **unlisted**.
3. Confirm the workflow reports the returned video ID and saves that ID in the
   queue state.
4. Check YouTube Studio for the correct channel, metadata, processing result,
   privacy status, thumbnail, and any restrictions.
5. Re-run the workflow against the same queue item and confirm the state
   prevents a second upload.
6. Test an expired/revoked-token failure and a network interruption using a
   non-production test, and verify that an ambiguous result is reconciled
   rather than blindly uploaded a second time.
7. Only after these checks, decide whether to permit public uploads or enable a
   schedule. Keep public publishing an explicit choice.

## Troubleshooting checkpoints

- **No refresh token / `invalid_grant`:** re-run local consent with offline
  access; check whether the app is still in Testing, the token was revoked, or
  the refresh token expired.
- **Wrong channel:** revoke the test authorization, sign in as the intended
  channel owner, and authorize again.
- **Upload rejected:** check YouTube Studio/channel eligibility, media format,
  metadata, current API quota, and the exact API error from the workflow. Do
  not log authorization headers or token contents.
- **Video uploaded but workflow failed later:** check YouTube Studio and
  reconcile the video ID/state before rerunning. The API does not provide an
  idempotency key that makes a blind retry safe.

## Official references

- [Upload a video](https://developers.google.com/youtube/data/guides/uploading_a_video)
- [OAuth 2.0 for YouTube Data API](https://developers.google.com/youtube/v3/guides/authentication)
- [Google OAuth app audience and testing status](https://support.google.com/cloud/answer/15549945)
- [Quota and compliance audits](https://developers.google.com/youtube/data/guides/quota_and_compliance_audits)
- [Shorts upload eligibility](https://support.google.com/youtube/answer/15424877)
