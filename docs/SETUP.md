# LOLMOTION setup

## Pipeline

LOLMOTION uses six operational agents:

1. **Trend & Growth Agent** (`TrendHunter` + `GrowthAnalyst`): finds trend inspiration and learns from approve/reject feedback. Trends are inspiration only, never permission to reuse a creator's clip.
2. **Comedy Writer** (`ComedyWriter`): creates original Persian stories with English subtitles. Gemini is optional; built-in stories are used without `GEMINI_API_KEY`.
3. **Voice Director** (`VoiceDirector`): chooses the voice and delivery style. The renderer prefers the local Persian Piper voice, then Edge TTS, then eSpeak as a last-resort fallback.
4. **Video Editor** (`VideoEditor` + `IllustrationGenerator`): generates each cinematic 2D storybook keyframe with Cloudflare Workers AI `@cf/black-forest-labs/flux-1-schnell`, adds a slow camera move, and keeps Persian and English caption zones separate. Illustration generation is fail-closed: a missing endpoint, quota failure, or invalid image rejects the video instead of silently substituting procedural/vector artwork.
5. **Quality Controller** (`QualityController`): checks rights flags, subtitles, dimensions, audio stream and duration; sends failed stories back for revision.
6. **QA & Bug-Fix Agent** (`BugFixer`): catches rendering exceptions, cleans up incomplete files belonging to the failed story, repairs malformed story/caption data, retries the pipeline up to three times, and writes `output/bugfix_report.json` for unresolved runtime incidents.

**Telegram Publishing Manager** is the delivery service, not a seventh creative agent: it sends accepted videos to Telegram for your approval.

## GitHub Actions secrets

Add repository Actions secrets `BOT_TOKEN` and `CHAT_ID`. Add repository Actions variable `CLOUDFLARE_AI_WORKER_URL` containing the base `https://...workers.dev` URL of the existing approval Worker (no trailing slash). `BOT_TOKEN` is reused to authenticate image requests; no additional Cloudflare API token is needed. `GEMINI_API_KEY` remains optional for fresh scripts only. Edge TTS needs network access during the workflow.

Run a manual test from GitHub → Actions → LOLMOTION Daily Content Factory. Start with `count=1`. The job runs tests, renders and reviews the video, then sends accepted output to Telegram.

## Telegram approval Worker

Deploy the updated `cloudflare-worker/index.js` to the existing approval Worker. Keep its existing KV binding `APPROVALS` and secrets `BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET` and `GITHUB_TOKEN`; keep variables `OWNER_CHAT_ID` and `GH_REPO=saeedmosavi613-lang/lolmotion`. Add a **Workers AI binding** named exactly `AI` to that Worker (the matching Wrangler setting is `[ai] binding = "AI"`). The new authenticated `POST /generate-image` endpoint calls `@cf/black-forest-labs/flux-1-schnell` with four steps. Set the GitHub Actions repository variable `CLOUDFLARE_AI_WORKER_URL` to the Worker base URL. Keep the existing Telegram webhook at `/telegram-webhook`; `/health` should still return `status: ok`.

Telegram decisions are stored in KV. The Worker also dispatches a GitHub feedback event; the feedback workflow adjusts persistent category weights. Publishing to TikTok is not enabled yet; that integration remains a separate final phase after account authorization.

## Rights and limitations

`data/licensed_assets.json` is intentionally empty. Real clips may only be added after their source and reuse permission are verified. The illustrated mode creates original AI storybook keyframes; it does not generate photorealistic footage or download viral clips. Trend discovery can inspire original scripts, but does not confer reuse rights.


## Automated Cloudflare Worker deployment

A guarded manual deployment workflow is available at `.github/workflows/deploy-cloudflare-worker.yml`. Before running it, configure these repository settings under GitHub → Settings → Secrets and variables → Actions:

- Secret `CLOUDFLARE_API_TOKEN`: a Cloudflare API token with permission to edit Workers Scripts and read Workers AI; grant only the account scope needed for this Worker.
- Variable `CLOUDFLARE_ACCOUNT_ID`: the 32-character Cloudflare account ID.
- Variable `CLOUDFLARE_KV_NAMESPACE_ID`: the 32-character ID of the existing KV namespace bound as `APPROVALS`.

Then run GitHub → Actions → Deploy LOLMOTION Cloudflare Worker → Run workflow. The workflow substitutes the KV ID only in its temporary runner copy; it does not commit the ID into the repository. After a successful deployment, verify `https://<worker-host>/health`, then set the repository variable `CLOUDFLARE_AI_WORKER_URL` to the Worker base URL and test image generation. This workflow does not itself configure Telegram secrets, set the Telegram webhook, or enable TikTok publishing. A workflow file being present is not evidence that deployment has occurred.


## Delivery model (final)

LOLMOTION sends the finished MP4 and its caption to the configured Telegram chat (`CHAT_ID`). The owner downloads the video from Telegram and uploads it manually to TikTok or any other platform. No TikTok API, account connection, or automatic publishing is required or planned. Telegram's inline action is only for approving/rejecting the content for feedback and workflow tracking; it does not publish anywhere.
