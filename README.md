# LOLMOTION

LOLMOTION is a role-based comedy video preparation pipeline. It discovers current topic inspiration, writes original Persian comedy scripts, selects a Persian neural voice, renders vertical videos with English subtitles, checks technical quality and sends accepted videos to Telegram for your approval.

## Quick start

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python generate.py --dry-run --count 1
```

A full delivery run requires GitHub Actions secrets `BOT_TOKEN` and `CHAT_ID`. Optional `GEMINI_API_KEY` enables fresh scripts; without it, original fallback stories are used.

See [docs/SETUP.md](docs/SETUP.md) for Cloudflare webhook setup, rights policy and known limitations. TikTok publishing is deliberately not enabled until account authorization is completed.
