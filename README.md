# Selfsazz (Pyrogram self-bot) — Railway + PostgreSQL

## Environment variables (Railway → Variables)
| Name | Required | Value |
|---|---|---|
| `DATABASE_URL` | yes | `${{Postgres.DATABASE_URL}}` |
| `SETUP_PASSWORD` | recommended | any password; protects the first-time login page |
| `SESSION_STRING` | optional | skip web login by providing a Pyrogram session string |
| `RESET_SESSION` | optional | set `1` once to delete the stored session and log in again (remove afterwards) |

## First run
1. Add a PostgreSQL database to the project and set the variables above.
2. Settings → Networking → Generate Domain.
3. Open the domain, enter `SETUP_PASSWORD`, phone number, Telegram code (and 2FA password).
4. Session is saved in Postgres and the bot starts. Later restarts need nothing.
| `OPENROUTER_API_KEY` | optional | for the AI chat command |
| `RAWG_API_KEY` | optional | for the game-info command |
