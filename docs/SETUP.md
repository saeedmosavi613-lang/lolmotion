# LOLMOTION setup

## Pipeline

1. Trend Hunter reads public Google Trends headlines for inspiration and mixes them with editorial comedy categories. It never treats a trend as permission to reuse a creator's clip.
2. Comedy Writer creates original Persian scripts. Optional Gemini generation is enabled with `GEMINI_API_KEY`; otherwise the original built-in stories are used.
3. Voice Director chooses a Persian neural voice to suit the story.
4. Video Editor renders a vertical 9:16 MP4 with Persian narration and English subtitles.
5. Quality Controller checks rights flags, subtitle completeness, actual dimensions, audio stream and duration. Failed scripts are sent back for revision, up to two retries.
6. Publishing Manager sends accepted videos to Telegram with approve/reject buttons.
7. Growth Analyst ranks categories using feedback weights updated by Telegram decisions.

## GitHub Actions secrets

Add repository Actions secrets `BOT_TOKEN` and `CHAT_ID`. Add `GEMINI_API_KEY` only if you want fresh Gemini scripts. Optional repository variable `GEMINI_MODEL` defaults to `gemini-2.5-flash`. Without a Gemini key, fallback stories are used. Edge TTS needs network access during the workflow.

Run a manual test from GitHub → Actions → LOLMOTION Daily Content Factory. Start with `count=1`. The job runs tests, renders and reviews the video, then sends accepted output to Telegram.

## Telegram approval Worker

Deploy `cloudflare-worker/index.js` as a Cloudflare Worker. Create a KV namespace and bind it as `APPROVALS`; replace the placeholder namespace ID in `cloudflare-worker/wrangler.toml`. Configure Worker secrets `BOT_TOKEN`, `TELEGRAM_WEBHOOK_SECRET` (32+ random characters) and `GITHUB_TOKEN` (fine-grained token with Contents read/write). Configure variables `OWNER_CHAT_ID` and `GH_REPO=saeedmosavi613-lang/lolmotion`. Set the Telegram webhook to `https://YOUR-WORKER/telegram-webhook` with the same `secret_token`. `/health` should return `status: ok`.

Telegram decisions are stored in KV. The Worker also dispatches a GitHub feedback event; the feedback workflow adjusts persistent category weights. Publishing to TikTok is not enabled yet; that integration remains a separate final phase after account authorization.

## Rights and limitations

`data/licensed_assets.json` is intentionally empty. Real clips may only be added after their source and reuse permission are verified. This phase creates branded animated typography videos; it does not generate photorealistic footage or download viral clips. Trend discovery can inspire original scripts, but does not confer reuse rights.
