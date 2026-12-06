# One-time YouTube image-post test setup

This manual test checks whether a GitHub Actions job can upload one image to a
YouTube Community post. It does not generate video or connect to Instagram.
By default, the job uploads the image but does not publish a post. Public
publishing is an explicit workflow choice.

## Important API access limitation

YouTube documents image posts through
[`posts.imageUpload`](https://developers.google.com/youtube/data/reference/rest/v3/posts/imageUpload)
and [`posts.insert`](https://developers.google.com/youtube/data/reference/rest/v3/posts/insert).
These methods are currently in a restricted pilot for approved Google Cloud
projects; broader public access is planned for 2027. Enabling YouTube Data API
v3 does not guarantee Posts API access. A permission or API-availability
error is a finding from this experiment, not necessarily a code defect.

## Google Cloud and channel setup

1. Use the Google account that owns or can publish to the intended channel.
   The channel must be able to create Community posts.
2. Select or create a Google Cloud project and enable **YouTube Data API v3**.
3. Confirm that the project has been approved for the restricted YouTube Posts
   API pilot.
4. Configure the Google OAuth consent screen and add the channel-owning Google
   account as a test user if the app is in Testing.
5. Create an OAuth client ID with type **Desktop app** and download its client
   JSON. Do not put that file in the repository.

## Authorize once on a trusted machine

Use the helper in this folder to grant channel access and create the small
credential JSON needed by the workflow. From the repository root, install the
component dependencies and run:

```bash
python -m pip install -r social-media-automation/youtube-automation/requirements.txt
python social-media-automation/youtube-automation/authorize.py \
  --client-secrets /path/to/client_secret.json \
  --output /secure/path/youtube-oauth.json
```

The helper opens a browser for Google sign-in and requests:

- `youtube.force-ssl` for Community image posts.
- `youtube.upload` for a future YouTube video uploader using the same OAuth
  client and refresh-token pattern.

The output JSON contains the OAuth client ID, client secret, and refresh token.
Keep it outside the repository, do not print or share it, and do not commit it.
If Google returns no refresh token, revoke the app's access and authorize
again.

## Add the GitHub secret

In repository **Settings → Secrets and variables → Actions**, add this
repository secret:

| Secret | Value |
|---|---|
| `YOUTUBE_OAUTH_CREDENTIALS` | Full contents of `youtube-oauth.json` |

This one secret is read by `common.py`. That module performs the shared OAuth
refresh request and handles API errors without printing credentials. The
image test and future YouTube-specific workflows should reuse this module;
Instagram credentials and Meta API code are not involved.

## Run the workflow

1. Open **Actions → Test YouTube image post → Run workflow**.
2. Enter the channel ID. The default repository image is
   `social-media-automation/carousel-images/t1/slide_1.png`.
3. Leave the publish option unchecked for the first run. This checks OAuth and
   image-upload access without creating a public post.
4. If upload succeeds and you want to test the complete flow, run again with
   the publish option checked. That creates a public Community post.

Images must be PNG, JPEG, GIF, or WebP and no larger than 16 MB.

## Interpret common failures

- **`invalid_grant` / `invalid_client`:** check that the secret JSON is
  complete, the refresh token has not expired or been revoked, and the same
  OAuth client was used.
- **403, unknown method, or API unavailable:** verify YouTube Data API v3 is
  enabled and the Google Cloud project has Posts API pilot access.
- **Channel/post permission failure:** confirm the channel ID and that the
  OAuth account can create Community posts for that channel.
- **Image rejected:** verify the repository-relative path, supported format,
  and 16 MB limit.

Do not rerun with publishing enabled to retry an ambiguous post-creation
result until you have checked the channel; the first request may have
succeeded.
