# YouTube Automation: Use Case and End-to-End Flow

This document explains what the YouTube code does today, why each part exists, how to set it up, and what is still only a proposal. It is the operational guide for the current **manual Community image-post smoke test**; it is not a guide to an implemented video publisher.

> **Branch/path note:** this file is on the `youtube-automation-plan` branch. In that branch the parent directory is currently spelled `social-media-automatio` (one `n` missing). The workflow inputs and scripts use that same path. The current `main` branch has `social-media-automation/` and does not contain this YouTube module or its workflow. Do not copy the commands below to `main` unchanged; first decide whether to merge/rename the module and update its workflow paths together.

## 1. Use case and boundaries

The first use case is to manually check whether a configured Google account can upload one repository image to YouTube's Community-post image endpoint. If that upload works, a separate explicit choice can create a **public** Community image post.

This test is intentionally narrow:

- It uses an image already checked into the repository; it does not generate an image or video.
- It does not publish to Instagram or Facebook and does not use the LTX-2 GPU experiment.
- It has no schedule, queue, database, duplicate suppression, or persistent upload/post record.
- It uploads an image on every run. When `publish_post` is false, it stops after image upload and does not create a post. When true, it calls the post-creation endpoint in that same run.
- Community image posting is subject to YouTube's restricted Posts API pilot. Enabling YouTube Data API v3 and having a channel do not, by themselves, guarantee access. See the [image-post API reference](https://developers.google.com/youtube/data/reference/rest/v3/posts/imageUpload) and [post insert reference](https://developers.google.com/youtube/data/reference/rest/v3/posts/insert).

The future `videos.insert` uploader described in `README.md` is **not implemented** by this smoke test. Video creation, resumable transfer, privacy selection, metadata, state recovery, scheduling, and retries all need separate implementation and validation.

## 2. Architecture at a glance

```text
Operator
  │ selects channel, repository image, caption, and publish_post=false/true
  ▼
GitHub Actions: workflow_dispatch
  │ checkout + Python 3.12 + install requirements
  │ pass YOUTUBE_OAUTH_CREDENTIALS secret and dispatch inputs as environment
  ▼
test_image_post.py
  ├─ validate channel input
  ├─ resolve image inside repository; check file, extension-derived MIME type, and <=16 MiB
  ├─ common.get_access_token()
  │    └─ exchange OAuth refresh token at Google's token endpoint
  ├─ POST image bytes to YouTube posts.imageUpload
  │    └─ receive imageUploadToken (temporary, used immediately)
  └─ if publish_post=true:
       POST posts.insert with channel, caption, and imageUploadToken
       └─ report returned post ID
```

The workflow requires only `contents: read`: the image is read from the checkout, and this test does not commit state or upload media to Git. Unlike the Instagram carousel flow, no public raw-image URL is needed—the script sends image bytes directly to the YouTube image-upload endpoint.

### Why each component exists

| Component | Purpose | Why it is separate |
|---|---|---|
| `.github/workflows/youtube-image-post-test.yml` | Manual dispatch, collects inputs, installs dependencies, injects secrets, starts the script | GitHub Actions provides a repeatable, auditable run without putting credentials on a hosted runner interactively. |
| `authorize.py` | One-time browser-based Google OAuth consent on a trusted local machine | A human channel owner must grant access; a service account or API key is not a substitute. The resulting refresh credential is then stored as a GitHub secret. |
| `common.py` | Validates the credential JSON, exchanges refresh token for a short-lived access token, and turns API errors into useful failures | Shared YouTube authentication and endpoint handling belongs here, rather than in platform-specific publishing code. Future YouTube workflows can reuse it. |
| `test_image_post.py` | Validates and uploads one local image, then optionally creates its Community post | Keeps image-specific validation and the two-step Posts API operation separate from authentication. |
| `requirements.txt` | Pins supported dependency ranges for Google OAuth helper and HTTP requests | Makes local authorization and the Actions runtime install the same small dependency set. |
| `YOUTUBE_OAUTH_CREDENTIALS` Actions secret | Holds JSON containing `client_id`, `client_secret`, and `refresh_token` | Secrets are not committed to Git or passed as visible workflow inputs. The workflow exchanges the refresh token at run time. |

## 3. One-time setup: where credentials and inputs come from

### A. Prepare the channel and Google Cloud project

1. Sign in with the Google account that owns or has publishing rights for the intended YouTube channel. Confirm the channel is eligible to create Community posts.
2. In [Google Cloud Console](https://console.cloud.google.com/), select or create the project that will own this integration.
3. Enable **YouTube Data API v3** in **APIs & Services → Library**.
4. Configure the OAuth consent screen / Google Auth Platform. Add the channel-owning Google account as a test user if the app audience is External and its publishing status is Testing. Check Google's current consent-screen rules before relying on a long-lived token; Testing-mode refresh tokens for non-basic scopes can expire after seven days.
5. Create an OAuth client ID with application type **Desktop app** and download its client JSON. Keep it outside the repository. The client JSON is input to local authorization; it is not the GitHub Actions secret by itself.
6. Separately confirm whether the Google Cloud project has access to the restricted YouTube Posts API pilot. If not, the image-post calls may fail even when OAuth works. Pilot eligibility cannot be fixed by changing the script or adding an API key.

The authorization helper requests `youtube.force-ssl` for Community-post operations and `youtube.upload` to allow a future video uploader to reuse the same OAuth client. The current smoke test only uses the Community image-post path; it does not upload videos.

### B. Authorize locally once

On a trusted machine with the repository checked out, install the component requirements and run the helper from the repository root:

```bash
python -m pip install -r social-media-automatio/youtube-automation/requirements.txt
python social-media-automatio/youtube-automation/authorize.py \
  --client-secrets /path/to/client_secret.json \
  --output /secure/path/youtube-oauth.json
```

A browser opens for Google sign-in and consent. Choose the account that can publish to the intended channel. `authorize.py` requests offline consent, requires Google to return a refresh token, writes only the client ID, client secret, and refresh token, and creates the output file with owner-only permissions. Its output path must be **outside the checked-out repository**. It creates the file exclusively, so select a new output filename if it already exists.

The helper's output file is sensitive. Do not commit, print, attach, or paste it into a chat, issue, workflow log, or artifact.

### C. Store credentials in GitHub Actions

In the repository, open **Settings → Secrets and variables → Actions → New repository secret** and add:

| Name | Value |
|---|---|
| `YOUTUBE_OAUTH_CREDENTIALS` | The complete contents of `youtube-oauth.json`, including its JSON braces and the three fields above |

The workflow currently has no `environment:` declaration, so use a repository secret as shown. If you choose an environment secret, add the matching `environment:` to the job and configure its protection rules before relying on it. Do not put this JSON in a workflow input, repository variable, checked-in file, or workflow output. At run time, `common.py` reads this secret and obtains a short-lived access token from `https://oauth2.googleapis.com/token`; the refresh token itself is not an access token and is not sent to YouTube API endpoints as a bearer token.

If Google returns `invalid_grant`, the token has expired or been revoked, or the OAuth client has changed, authorize again locally and replace the Actions secret. Changing the consent-screen status does not revive an already expired token.

## 4. Manual run: exact sequence

1. **Choose an input image.** Commit an image inside this repository and note its repository-relative path (not an absolute machine path). The script accepts PNG, JPEG, GIF, or WebP and rejects files larger than 16 MiB. The default on this branch is `social-media-automatio/carousel-images/t1/slide_1.png`; check that the file exists on the selected branch before dispatching.
2. **Get the channel ID.** Use the channel's ID (not its display name or `@handle`); find it in YouTube Studio's channel settings/advanced settings or the channel's official details. Confirm the OAuth-authorized Google account can publish to that same channel. The workflow does not discover or verify the channel ID for you.
3. **Open Actions → Test YouTube image post → Run workflow.** This workflow is manual-only (`workflow_dispatch`). It does not run on a cron schedule.
4. **Fill the inputs.** Set `channel_id`; set `image_path` if not using the default; optionally enter `caption`; leave `publish_post` unchecked for the first run.
5. **Observe the upload-only run.** Actions checks out the selected branch, sets up Python 3.12, installs `requirements.txt`, and runs `test_image_post.py`. The script exchanges the refresh token for an access token, validates the path and file, uploads the image, and expects an `imageUploadToken`. With `publish_post=false`, it stops here and reports that no post was created. This is still a real upload request to YouTube, not a local dry run.
6. **Check the result and pilot access.** A successful upload confirms credentials and upload endpoint access, but not that post creation will succeed. An OAuth, channel-permission, or Posts API pilot error is a stop condition; diagnose it before trying the publish step.
7. **Publish only when intended.** To exercise the complete flow, dispatch again with `publish_post=true`. The new run uploads the image again, then calls `posts.insert` with the channel ID, optional caption, and the new upload token. This creates a public Community post; it is an externally visible side effect.
8. **Verify on YouTube.** Check the intended channel's Community posts. The workflow reports the post ID after success, but does not save it to a queue, Git file, database, or durable artifact.

### Workflow inputs and runtime mapping

| Dispatch input | Required/default | Used as |
|---|---|---|
| `channel_id` | Required | `YOUTUBE_CHANNEL_ID`; target channel for both API calls |
| `image_path` | Required; defaults to the branch's carousel slide path | `YOUTUBE_IMAGE_PATH`; repository-relative local file path |
| `caption` | Optional | `YOUTUBE_POST_CAPTION`; supplied as `snippet.textDisplay` only when non-empty |
| `publish_post` | Required boolean; defaults to `false` | `YOUTUBE_PUBLISH_POST`; controls whether `posts.insert` runs after image upload |
| GitHub secret `YOUTUBE_OAUTH_CREDENTIALS` | Required secret | Read by `common.get_access_token()`; never a dispatch input |

## 5. What the code actually implements (recheck)

The following was checked against the workflow, helper, API client, setup docs, and current branch contents. “Implemented” here means present in source; it does not mean that YouTube pilot access or an end-to-end live API run has been proven.

| Requirement | Status | Evidence / qualification |
|---|---|---|
| Manual-only workflow and explicit inputs | **Implemented** | `.github/workflows/youtube-image-post-test.yml` uses `workflow_dispatch`, requires channel/image inputs, accepts caption, defaults publishing to false, and has no schedule. |
| Least-privilege GitHub repository token | **Implemented** | Workflow declares `permissions: contents: read`; no repository write or state commit is needed. |
| Local interactive OAuth authorization | **Implemented** | `authorize.py` uses a Desktop OAuth client, browser consent, offline access, and requires a refresh token. It refuses to write inside the repository and sets owner-only file permissions. |
| Secret-based credentials and runtime token refresh | **Implemented** | `common.py` requires valid `YOUTUBE_OAUTH_CREDENTIALS` JSON and exchanges the refresh token at Google's OAuth endpoint. Missing fields and API failures raise explicit errors. |
| Image path containment, existence, size, supported type | **Implemented with limits** | `test_image_post.py` resolves paths under the checked-out repository, checks the file exists, limits size to 16 MiB, and derives allowed MIME type from the filename. It does not inspect the actual image bytes or verify the channel before upload. |
| Upload-only safety mode | **Implemented** | `publish_post=false` still performs OAuth and `posts.imageUpload`, then returns before `posts.insert`. This is not a no-network dry run. |
| Optional public post creation | **Implemented, pilot-dependent** | `publish_post=true` calls `posts.insert` after upload. It can create a public post; pilot and channel permissions are external prerequisites. |
| Future YouTube video upload | **Not implemented** | `youtube.upload` scope is requested for future reuse, but this code has no `videos.insert`, media upload, metadata validation, privacy selection, or resumable upload. |
| Scheduling, content generation, queue/state, duplicate handling | **Not implemented** | The workflow is dispatch-only. No item queue, post ledger, durable post ID, deduplication, or automatic schedule exists. |
| Automatic retries and ambiguous-result recovery | **Not implemented** | There is no retry/backoff or reconciliation. If a post request times out after YouTube accepted it, inspect the channel before rerunning with publishing enabled to avoid a duplicate. |
| Automated tests / proven live end-to-end behavior | **Not present in this module** | The workflow is a manual smoke test; no dedicated unit-test suite or successful pilot-backed end-to-end result is encoded here. A failed pilot request may indicate access restrictions, not a code defect. |

### Practical gaps to resolve before unattended or production use

- **Pilot dependency:** obtain Posts API pilot access for the Google Cloud project before expecting Community image posts to work.
- **No channel lookup:** the supplied channel ID is not verified against the OAuth identity before upload.
- **Weak image-content verification:** MIME type is inferred from the file name; malformed or mismatched bytes are not proactively decoded.
- **No durable result state:** the returned post ID is printed only. A workflow failure after publication leaves no built-in record to prevent a duplicate.
- **No retry or recovery policy:** add request-specific retry rules and reconciliation before any automated repetition; blind retries of post creation are unsafe.
- **No video pipeline:** decide format, rendering, metadata, privacy review, and state handling separately before implementing `videos.insert`.
- **Branch/path consistency:** this branch's module and workflow use the misspelled directory. If moving or merging to `main`, update every workflow path, default image input, docs command, and code-relative path expectation as one change.

## 6. Failure diagnosis

| Symptom | Check |
|---|---|
| Missing secret / invalid JSON / missing fields | Confirm the complete generated JSON is stored under the exact secret name `YOUTUBE_OAUTH_CREDENTIALS`. Do not paste the secret into logs to debug it. |
| `invalid_grant` or `invalid_client` | Re-authorize using the same Desktop client, correct Google account, and a valid refresh token; check token expiry/revocation and OAuth app status. |
| 403, unknown method, or API unavailable | Confirm YouTube Data API v3 is enabled and separately confirm the project's Posts API pilot approval. |
| Channel or permission error | Confirm the channel ID and that the Google account used in OAuth can create Community posts for that channel. |
| Image not found or rejected | Confirm the image is committed on the workflow's selected ref, the path is repository-relative and inside the repo, and the filename maps to PNG/JPEG/GIF/WebP under 16 MiB. |
| Workflow fails after a publish request or response is ambiguous | Check the channel's Community tab before another publish-enabled run. Do not blindly retry; the first request may have succeeded. |

API errors are surfaced by `common.ensure_api_success()` and the script exits with a failure message. Avoid adding debug output for access tokens, refresh tokens, OAuth client secrets, or authorization headers.

## 7. References

### In this repository

- [`README.md`](README.md) — scope and future video design boundaries.
- [`SETUP.md`](SETUP.md) — Google Cloud/OAuth setup and GitHub secret setup.
- [`IMAGE_POST_TEST.md`](IMAGE_POST_TEST.md) — concise manual run and API access troubleshooting.
- [`authorize.py`](authorize.py) — local consent and credential-file creation.
- [`common.py`](common.py) — OAuth refresh and API error handling.
- [`test_image_post.py`](test_image_post.py) — image validation and API sequence.
- [Workflow](../../.github/workflows/youtube-image-post-test.yml) — actual dispatch inputs and runtime configuration.

### Official external references

- [YouTube Data API authentication](https://developers.google.com/youtube/v3/guides/authentication)
- [Google OAuth app audience and publishing status](https://support.google.com/cloud/answer/15549945)
- [YouTube Community image upload: `posts.imageUpload`](https://developers.google.com/youtube/data/reference/rest/v3/posts/imageUpload)
- [Create a Community post: `posts.insert`](https://developers.google.com/youtube/data/reference/rest/v3/posts/insert)
- [YouTube channel ID help](https://support.google.com/youtube/answer/3250431)
- [Future video upload guide: `videos.insert`](https://developers.google.com/youtube/v3/docs/videos/insert)
