# YouTube Automation Setup

This is the one-time setup for YouTube OAuth credentials shared by the
YouTube-specific workflows in this folder. The first workflow is an image
Community-post smoke test. See
[`IMAGE_POST_TEST.md`](IMAGE_POST_TEST.md) for pilot access, inputs, and
workflow run instructions.

## 1. Prepare the channel

1. Sign in to the Google account that owns or manages the target YouTube
   channel.
2. Confirm the channel is active and eligible for the feature you intend to
   test. The first test requires Community-post access.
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
   Google account for the YouTube channel as a test user. Testing-mode refresh
   tokens can expire after seven days for YouTube scopes; this is suitable
   only for an initial short test, not dependable scheduled automation.
5. Review the current publishing/verification prompts in the console.
   Complete any applicable OAuth verification before treating the token as a
   durable production credential. Keep this separate from YouTube's API
   compliance audit, which is currently only needed when requesting quota
   beyond the default allocation.
6. In **APIs & Services → Credentials**, create an OAuth client ID of type
   **Desktop app**. Download the JSON client configuration and keep it outside
   the repository.

## 3. Authorize the channel once on a trusted machine

The first authorization needs an interactive browser sign-in, so run the
folder's helper on a trusted local machine, not a GitHub-hosted runner. From
the repository root, install the component dependencies and authorize:

```text
python -m pip install -r social-media-automation/youtube-automation/requirements.txt
python social-media-automation/youtube-automation/authorize.py \
  --client-secrets /path/to/client_secret.json \
  --output /secure/path/youtube-oauth.json
```

The helper requests `youtube.force-ssl` for Community image posts and
`youtube.upload` for a future video uploader. It forces offline consent,
checks that Google returned a refresh token, and writes the minimal credentials
JSON with owner-only permissions. Keep the output outside the repository.
Never paste it into an issue, commit, log, artifact, or chat.

If a token expires or is revoked, re-authorize on the trusted machine and
replace the GitHub secret. Changing an app from Testing to another status does
not revive a token that has already expired.

## 4. Add GitHub Actions secrets

Open the repository's **Settings → Secrets and variables → Actions** and add
this repository or environment secret:

| Secret | Value |
|---|---|
| `YOUTUBE_OAUTH_CREDENTIALS` | Full contents of the generated `youtube-oauth.json` |

Use a protected GitHub Environment for production credentials if the
repository's approval settings are configured. Never put credentials in
workflow inputs, variables, checked-in files, or generated logs.

`common.py` reads this secret and refreshes access tokens through Google's
OAuth token endpoint. YouTube API calls use OAuth; an API key alone does not
grant permission to publish.

## Future video uploads

The same OAuth client can authorize a future `videos.insert` workflow because
the helper requests `youtube.upload`. Video upload, metadata validation,
privacy choices, resumable transfer, and retry/state handling are not
implemented by the image-post smoke test and need their own design and tests.

## Troubleshooting checkpoints

- **No refresh token / `invalid_grant`:** re-run local consent with offline
  access; check whether the app is still in Testing, the token was revoked, or
  the refresh token expired.
- **Wrong channel:** revoke the test authorization, sign in as the intended
  channel owner, and authorize again.
- **Image upload rejected:** check pilot access, channel eligibility, image
  format and size, and the exact API error from the workflow. Do not log
  authorization headers or token contents.

## Official references

- [OAuth 2.0 for YouTube Data API](https://developers.google.com/youtube/v3/guides/authentication)
- [Google OAuth app audience and testing status](https://support.google.com/cloud/answer/15549945)
- [Posts API image upload](https://developers.google.com/youtube/data/reference/rest/v3/posts/imageUpload)
- [Posts API insert](https://developers.google.com/youtube/data/reference/rest/v3/posts/insert)
