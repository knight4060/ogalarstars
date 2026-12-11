# OG'ALAR STARS

Telegram bot + Telegram Mini App starter.

## Features
- Minimal Telegram bot entry point: /start and one Mini App launch button.
- Premium dark Mini App (black, purple, gold).
- Demo front-end sections for Stars giveaways, mini-games, cases, and rewards.
- FastAPI serves the Mini App and bot webhook/polling can be run separately.
- SQLite database for users and daily bonus ledger.

## Setup
1. Create a Telegram bot with BotFather and keep its token secret.
2. Set environment variables:
   - BOT_TOKEN: bot token
   - WEBAPP_URL: public HTTPS URL of the Mini App (for example, your deployed host URL)
3. Install: `pip install -r requirements.txt`
4. Run bot: `python bot/main.py`
5. Serve the Mini App directory using a static hosting service, or use the optional FastAPI app: `uvicorn webapp.server:app --host 0.0.0.0 --port 8000`

For a production deployment, use a persistent volume for SQLite and configure a valid HTTPS domain.

## Security
- Never commit bot tokens or secrets.
- Mini App identity must be verified server-side using Telegram initData before granting balances or prizes.
- The current Mini App interface is a starter UI; prize awards and case draws are not yet implemented.
- Reward cases should be free and/or earned through gameplay, with disclosed odds. Do not sell paid random entries.
- Telegram Stars, Gifts, and Premium prizes are manually fulfilled by an administrator in this starter version.
