# YouTube Community image-post smoke test

This is a manual, one-off test of YouTube's image-post API from GitHub Actions.
It uploads one repository image, then optionally creates a public Community
image post. It does not generate images or videos, use the LTX-2 GPU
experiment, or change the Instagram carousel pipeline.

## Important API access limitation

YouTube documents image posts through
[`posts.imageUpload`](https://developers.google.com/youtube/data/reference/rest/v3/posts/imageUpload)
and [`posts.insert`](https://developers.google.com/youtube/data/reference/rest/v3/posts/insert).
The methods are currently in a **restricted pilot** for approved Google Cloud
projects; the official reference says broader public API access is planned
for 2027. Having a YouTube channel or enabling YouTube Data API v3 does not
guarantee access. A permission or API-availability error is useful test
evidence, not a workflow bug.

## Prerequisites

1. Have a YouTube channel that can publish Community posts.
2. Create or choose a Google Cloud project, enable YouTube Data API v3, and
   confirm that the project has access to the Posts API pilot.
3. Configure OAuth for the Google account that owns or can publish to the
   channel. Create an OAuth refresh token with the
   `https://www.googleapis.com/auth/youtube.force-ssl` scope. An API key alone
   cannot publish a post.
4. In the repository's **Settings → Secrets and variables → Actions**, add:

   | Secret | Value |
   |---|---|
   | `YOUTUBE_CLIENT_ID` | OAuth client ID |
   | `YOUTUBE_CLIENT_SECRET` | OAuth client secret |
   | `YOUTUBE_REFRESH_TOKEN` | Offline refresh token authorized for the channel |

   Keep these values in Actions secrets; do not put them in the workflow, the
   script, or a checked-in file.

## Run the test

1. Open **Actions → Test YouTube image post → Run workflow**.
2. Enter the channel ID, a repository-relative image path, and optional post
   text. The default image is the existing
   `social-media-automation/carousel-images/t1/slide_1.png`.
3. Leave **Actually publish a public Community image post** unchecked for the
   first run. This refreshes OAuth and uploads the image to YouTube to check
   credentials and pilot access, but does **not** create a public post.
4. Only after the upload-only run succeeds, rerun with the publish option
   checked to create a real post. This is a public side effect.

Supported images are PNG, JPEG, GIF, or WebP, up to 16 MB. Each run uploads
the image again; upload tokens are channel-specific and should not be reused.

## Reading failures

- OAuth `invalid_grant` or `invalid_client`: check the refresh token, OAuth
  client, and the account that authorized the token.
- `403`, `accessNotConfigured`, or an unavailable/unknown Posts method: check
  that YouTube Data API v3 is enabled and that this Google Cloud project has
  been approved for the restricted Posts API pilot.
- Channel or posting permission errors: verify the channel ID and that the
  OAuth account can publish to that channel.
- An image-upload error: check the repository-relative file path, format,
  and 16 MB limit.

The workflow is manual-only and never publishes unless the publish option is
explicitly checked. If the Google project cannot access the pilot, the next
fallback is a short video upload; it is a separate API workflow and is not
part of this image-post test.
