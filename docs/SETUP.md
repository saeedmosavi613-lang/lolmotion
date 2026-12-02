# LOLMOTION setup

## Pipeline

LOLMOTION uses six operational agents:

1. **Trend & Growth Agent** (`TrendHunter` + `GrowthAnalyst`): finds trend inspiration and learns from approve/reject feedback. Trends are inspiration only, never permission to reuse a creator's clip.
2. **Comedy Writer** (`ComedyWriter`): creates original Persian stories with English subtitles. Gemini is optional; built-in stories are used without `GEMINI_API_KEY`.
3. **Voice Director** (`VoiceDirector`): chooses the voice and delivery style. The renderer prefers the local Persian Piper voice, then Edge TTS, then eSpeak as a last-resort fallback.
4. **Video Editor** (`VideoEditor` + `IllustrationGenerator`): creates cinematic 2D storybook keyframes when the configured Gemini image model is available, preserves character continuity, adds a slow camera move, and keeps Persian and English caption zones separate. If image generation is unavailable, the existing procedural animation is used.
5. **Quality Controller** (`QualityController`): checks rights flags, subtitles, dimensions, audio stream and duration; sends failed stories back for revision.
6. **QA & Bug-Fix Agent** (`BugFixer`): catches rendering exceptions, cleans up incomplete files belonging to the failed story, repairs malformed story/caption data, retries the pipeline up to three times, and writes `output/bugfix_report.json` for unresolved runtime incidents.

**Telegram Publishing Manager** is the delivery service, not a seventh creative agent: it sends accepted videos to Telegram for your approval.

## GitHub Actions secrets

Add repository Actions secrets `BOT_TOKEN` and `CHAT_ID`. Add `GEMINI_API_KEY` for fresh scripts and optional image generation. Optional repository variable `GEMINI_MODEL` selects the text model; `GEMINI_IMAGE_MODEL` selects the image-capable model and defaults to `gemini-2.0-flash-preview-image-generation`. Image generation also depends on the Google API key having access to that model; when it is unavailable, the renderer safely falls back to procedural animation. Without a Gemini key, built-in stories and procedural animation are used. Edge TTS needs network access during the workflow.

Run a manual test from GitHub → Actions → LOLMOTION Daily Content Factory. Start with `count=1`. The job runs tests, renders and reviews the video, then sends accepted output to Telegram.

## Telegram approval Worker

Deploy `cloudflare-worker/index.js` as a Cloudflare Worker. Create a KV namespace and bind it as `APPROVALS`; replace the placeholder namespace ID in `cloudflare-worker/wrangler.toml`. Configure Worker secrets `BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET` (32+ random characters) and `GITHUB_TOKEN` (fine-grained token with Contents read/write). Configure variables `OWNER_CHAT_ID` and `GH_REPO=saeedmosavi613-lang/lolmotion`. Set the Telegram webhook to `https://YOUR-WORKER/telegram-webhook` with the same `secret_token`. `/health` should return `status: ok`.

Telegram decisions are stored in KV. The Worker also dispatches a GitHub feedback event; the feedback workflow adjusts persistent category weights. Publishing to TikTok is not enabled yet; that integration remains a separate final phase after account authorization.

## Rights and limitations

`data/licensed_assets.json` is intentionally empty. Real clips may only be added after their source and reuse permission are verified. The illustrated mode creates original AI storybook keyframes; it does not generate photorealistic footage or download viral clips. Trend discovery can inspire original scripts, but does not confer reuse rights.
