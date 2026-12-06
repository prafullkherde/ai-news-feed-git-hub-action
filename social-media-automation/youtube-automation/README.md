# YouTube Automation

This folder owns YouTube-specific code and documentation. The first
implementation is a manual GitHub Actions smoke test for uploading one image
to a YouTube Community post. It is separate from Instagram and does not
generate video.

## What exists today

The repository is a set of independent GitHub Actions and Python automations.
The Instagram carousel pipeline is a separate platform flow:

```text
scheduled/manual workflow → Python entry point → generate/render content
                         → publish through platform API → commit small state
```

Instagram-specific generation, Meta credentials, public image hosting, and
queue state are not shared with YouTube. Keep YouTube code in this folder.

The separate LTX-2 GPU work under `social-media-automation/ltx2-video-gpu/`
is an experiment with unresolved end-to-end setup; it is not a
production-ready video-generation service and is not required for this image
test.

YouTube is different in one useful way: `videos.insert` uploads the media file
directly, so the YouTube uploader does not need to publish the video file at a
public raw-content URL or commit large video files to this repository.

## Reusable YouTube pieces

`common.py` owns shared OAuth token refresh, YouTube API error handling, and
the endpoint constants used by this test:

| Constant | Used for |
|---|---|
| `TOKEN_URL` | Exchange a stored OAuth refresh token for an access token |
| `IMAGE_UPLOAD_URL` | Upload an image for a Community post |
| `POST_INSERT_URL` | Create the Community post using the image upload token |
| `YOUTUBE_API_BASE_URL` | Base for future YouTube Data API endpoints |

Future YouTube features should reuse `common.py` and the credentials produced
by [`authorize.py`](authorize.py), rather than duplicating OAuth refresh logic
or adding credentials to the Instagram workflow. A future video uploader can
reuse the OAuth client and refresh-token pattern, but needs its own `videos.insert`
upload implementation.

See [`SETUP.md`](SETUP.md) for one-time Google OAuth and GitHub secret setup,
and [`IMAGE_POST_TEST.md`](IMAGE_POST_TEST.md) for the image-test run steps.

## Current image-post smoke test

The workflow is `.github/workflows/youtube-image-post-test.yml`. It accepts a
channel ID, image path, and optional caption. By default, it uploads the image
only; creating a public Community post requires explicitly selecting the
publish option.

YouTube documents Community image posts using
[`posts.imageUpload`](https://developers.google.com/youtube/data/reference/rest/v3/posts/imageUpload)
followed by [`posts.insert`](https://developers.google.com/youtube/data/reference/rest/v3/posts/insert).
These methods are currently available only to approved pilot projects, with
broader public access planned for 2027. Enabling YouTube Data API v3 alone does
not guarantee access; see the test guide for setup and error interpretation.

## Later phase: video upload (not implemented)

After the image access experiment, a separate video feature could start with a
**manual, one-video-at-a-time uploader** for a finished video file.
Use YouTube's resumable upload API, record the returned video ID, and initially
upload as **private or unlisted**. Do not enable a cron schedule or automatic
public publishing until authentication, metadata, video processing, and state
recovery have been tested end to end.

This separates YouTube authentication and publishing from video creation. Once
uploads are reliable, a later phase can connect an approved video renderer.
Shorts and long-form can both use the same upload API, but the content,
rendering, metadata, and review requirements differ.

### Proposed video flow

```text
manual GitHub Actions dispatch
  → validate selected queue item and metadata
  → render or obtain finished video (later phase)
  → validate file, duration, dimensions, and audio
  → authenticate with stored OAuth refresh token
  → resumable videos.insert upload with explicit privacy status
  → save video ID, upload status, and source fingerprint
  → summarize result in the workflow run
```

Use the repository's existing conventions where they fit: Python entry point,
GitHub Actions workflow, a small JSON queue/state file, manual dispatch for
testing, and a commit of state after the run. Do **not** copy Instagram's public
image hosting step or its Meta token setup.

### Video feature requirements

1. **Google Cloud setup:** a project with YouTube Data API v3 enabled and a
   Google OAuth 2.0 Desktop client authorized by the owner of the target
   YouTube channel.
2. **OAuth credentials:** a client configuration and a user token containing
   a refresh token for the `youtube.upload` scope. A service-account key is not
   a substitute for channel-owner OAuth.
3. **Upload implementation:** Python using Google's API client, resumable
   media upload, transient-error backoff, and explicit handling for an
   ambiguous upload result. Never log access or refresh tokens.
4. **Video and metadata input:** a finished media file plus title, description,
   tags, category ID, privacy status, and the required audience/disclosure
   decisions. Validate the file before starting an upload.
5. **Queue/state:** one record per source video with a stable item ID, source
   fingerprint, status, timestamps, and returned YouTube video ID. Do not
   automatically retry an upload whose result is unknown; reconcile it first
   to avoid accidental duplicates.
6. **GitHub Actions:** `workflow_dispatch` first, concurrency protection,
   least-privilege repository permissions, secure GitHub Actions secrets, and
   an explicit privacy-status input. Add a schedule only after manual runs are
   proven.
7. **Content production:** decide whether the first content is Shorts,
   long-form, or both. The current carousel and LTX-2 code do not yet provide a
   verified YouTube-ready video pipeline.
8. **Operational checks:** test private/unlisted uploads, processing status,
   token renewal, failed/interrupted uploads, state commits, and recovery after
   a successful upload whose workflow later fails.

## Folder responsibilities

```text
social-media-automation/youtube-automation/
  README.md                 # scope, shared YouTube code, and future video notes
  SETUP.md                  # one-time Google OAuth and GitHub secret setup
  IMAGE_POST_TEST.md        # image smoke-test instructions and limitations
  authorize.py              # local one-time OAuth consent helper
  common.py                 # shared OAuth refresh and API error handling
  test_image_post.py        # image upload and optional post creation
  requirements.txt          # YouTube component dependencies
```

The workflow file lives in the repository-level `.github/workflows/` folder,
as required by GitHub Actions. Do not store OAuth files, refresh tokens, or
client secrets in Git.

## Decisions needed before video-generation work

- **Format:** Shorts, long-form, or both. Current YouTube guidance classifies
  square or vertical videos up to three minutes as Shorts.
- **Creation method:** render simple motion/text over existing carousel ideas,
  add narration, or wait for the LTX-2 GPU path to pass a separate end-to-end
  test.
- **Publishing policy:** keep all uploads private/unlisted for review, or allow
  public publishing only through an explicit manual choice.
- **Schedule and volume:** select a cadence only after observing successful
  upload and processing times, quota, and cost.

## Important safeguards and constraints

- `videos.insert` requires OAuth; an API key alone cannot upload. Use the
  narrow `https://www.googleapis.com/auth/youtube.upload` scope.
- Keep media private/unlisted during tests. Require an explicit privacy choice
  for any public post.
- The default YouTube Data API allocation currently includes 100
  `videos.insert` calls per day per project. Check the live quota page before
  launch; higher quota requests require YouTube's compliance process.
- Google OAuth external apps left in Testing can issue refresh tokens that
  expire after seven days for these non-basic scopes. Resolve the app audience
  and publishing status before relying on scheduled runs; re-consent is needed
  after a token expires or is revoked.
- YouTube's current upload guide says unverified API projects are not restricted
  to private uploads; an API compliance audit is not needed for public or
  unlisted uploads within the default quota. Do not confuse that API audit with
  any separate OAuth consent-screen verification requirement.
- Observe YouTube's terms, copyright rules, community guidelines, and
  applicable altered/synthetic-content, made-for-kids, and paid-promotion
  disclosure requirements.

## References reviewed

- [Official YouTube Data API upload guide](https://developers.google.com/youtube/data/guides/uploading_a_video)
- [Official `videos.insert` reference](https://developers.google.com/youtube/v3/docs/videos/insert)
- [YouTube API quota and compliance audits](https://developers.google.com/youtube/data/guides/quota_and_compliance_audits)
- [Official Google YouTube API Python samples](https://github.com/youtube/api-samples/tree/master/python), including `upload_video.py`; use as implementation reference rather than copying an unreviewed community workflow.
- [Community GitHub Actions uploader reviewed](https://github.com/sh20raj-dump/youtube-remote-uploader); its remote-download/batch pattern is illustrative, but it is not the authority for OAuth, API policy, or reliable retry/state handling.
- [YouTube Shorts duration and format guidance](https://support.google.com/youtube/answer/15424877)
