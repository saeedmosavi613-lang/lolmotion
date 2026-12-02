# LOLMOTION — Claude Handoff (continue existing project)

> This is an existing project. Do not restart, scaffold, or rewrite it from scratch.
> Repository: https://github.com/saeedmosavi613-lang/lolmotion

## Mission
Continue the existing LOLMOTION TikTok automation project from the current repository state. The goal is at least two polished vertical comedy videos per day (9:16, at least 60 seconds), with Persian content and English subtitles, delivered to Telegram for the owner's approval. Publish to TikTok only after explicit approval.

Content direction:
- Persian comedy stories, international humorous stories, Mullah Nasreddin, and proverbs.
- Original AI-generated cinematic animation with consistent characters and varied scenes.
- Real hidden-camera footage only when licensed/authorized for reuse; preserve original audio and add suitable subtitles.
- Avoid cheap vector/clip-art output, simple zooms on still images, unrelated subjects, and fake quality scores.
- Test story: «ملانصرالدین و الاغ هوشمند».

## Required first actions
1. Inspect the default branch, recent commits, repository tree, README, docs/SETUP.md, lolmotion.py, cloudflare-worker/index.js, cloudflare-worker/wrangler.toml, .github/workflows/daily_workflow.yml, and tests/test_lolmotion.py.
2. Compare the actual repository with this note; repository state takes precedence if it differs.
3. Report what is verified working, incomplete, and blocked. Do not claim deployment or live generation without evidence.
4. Continue in-place. Preserve existing work and make small, reviewable commits.

## Previously recorded implementation (verify before relying on it)
- cloudflare-worker/index.js reportedly contains an authenticated POST /generate-image endpoint calling Cloudflare Workers AI model @cf/black-forest-labs/flux-1-schnell through env.AI.run(...).
- cloudflare-worker/wrangler.toml reportedly has an AI binding, but its KV namespace ID was still a placeholder: REPLACE_WITH_CLOUDFLARE_KV_NAMESPACE_ID.
- lolmotion.py reportedly has an IllustrationGenerator that calls CLOUDFLARE_AI_WORKER_URL, authenticates using the existing bot token, decodes and validates returned image data, and raises errors instead of falling back to low-quality vector art.
- .github/workflows/daily_workflow.yml reportedly passes CLOUDFLARE_AI_WORKER_URL from GitHub Variables and sets REQUIRE_AI_ILLUSTRATIONS=1.
- tests/test_lolmotion.py reportedly includes Cloudflare Worker URL, success, and authentication tests.
- docs/SETUP.md reportedly documents the Worker and GitHub variable.

## Previously recorded verification (not proof of live deployment)
GitHub Actions run: https://github.com/saeedmosavi613-lang/lolmotion/actions/runs/46971045441
Previously reported results: 29 Python tests passed and node --check cloudflare-worker/index.js passed. Re-run the current test suite and inspect the latest workflow run.

Known voice warnings from an earlier test environment:
- Edge TTS returned HTTP 403.
- Piper Persian voice model fa_IR-gyro-medium.onnx was not found.
Check current voice implementation and offer a reliable free Persian voice path; do not silently substitute poor audio.

## Cloudflare / Telegram state to verify
Previously recorded Worker name: lolmotion-approval; route: /telegram-webhook; KV binding name: APPROVALS.
Expected Worker secrets (names only): BOT_TOKEN, TELEGRAM_WEBHOOK_SECRET, GITHUB_TOKEN.
Expected variables (names only): OWNER_CHAT_ID, GH_REPO.
Do not request or expose secret values in chat, logs, commits, or this file.

Important: the Worker deployment was NOT verified. The KV namespace ID was still a placeholder in the last recorded inspection. A successful GitHub test run does not mean the Worker is deployed or image generation works live.

## Acceptance criteria
- Resolve the real KV namespace ID and configure bindings correctly, without exposing credentials.
- Deploy the Worker only after verifying configuration and permissions.
- Test POST /generate-image against the deployed endpoint using a safe test prompt.
- Verify returned bytes are a valid image and inspect the actual image quality.
- Verify Telegram webhook delivery, approval/rejection callbacks, and status persistence.
- Ensure no video is published to TikTok without the owner's explicit approval.
- Test an end-to-end sample: story → scene plan → consistent AI images → Persian narration → English subtitles → edited 9:16 video ≥60s → Telegram approval preview.
- Add evidence for every claimed success (workflow URL, test output, deployment result, or actual artifact).

## Working rules
- Do not rebuild the repository or replace working code without evidence.
- Do not invent configuration values, IDs, endpoints, permissions, test results, or deployment status.
- Never ask the owner to paste tokens or secrets into a chat. Use GitHub Actions Secrets / Cloudflare secrets and explain only the exact UI action if user intervention is unavoidable.
- The owner is not a programmer; minimize manual steps and explain any unavoidable action in one simple instruction.
- If a capability is unavailable, state the blocker plainly and proceed with the remaining work.
- Make changes on a separate branch or a small focused commit; run tests before reporting completion.
- Do not auto-publish content. Telegram approval is mandatory.

## Start now
Inspect the live repository and continue from its actual state. Your first response should be a concise audit of the existing project and the single most important blocker, not a generic new architecture proposal.
