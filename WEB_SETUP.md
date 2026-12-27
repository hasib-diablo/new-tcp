# DIABLO TCP Web Panel

The dashboard starts through the root `Procfile`:

```text
web: python web.py
```

## Hosting environment

Set these variables in Railway/your host:

- `ADMIN_USERNAME=admin`
- `ADMIN_PASSWORD` = a strong admin password
- `SECRET_KEY` = a long random secret
- `DIABLO_DATA_DIR=/data`
- `USER_DB_PATH=/data/users.db`
- `BOT_CREDENTIALS_FILE=/app/bot.txt` (or the actual absolute path of your `bot.txt`)
- `REGION_PREF=BD`
- `PORT` is normally supplied by the host

Place one shared `bot.txt` beside `web.py` and `main.py`. Do not commit it to GitHub; upload it to the host or set `BOT_CREDENTIALS_FILE` to its real path. Format:

```ini
bot_uid=YOUR_UID
bot_password=YOUR_PASSWORD
```

Both direct `main.py` startup and every web-launched bot process read UID/password from this same file. Environment variables are not used as credential fallbacks. All panel users use this configured bot account; UID/password are not read from each user's control request.

## Accounts and bot sessions

- New users receive 4 credits.
- One credit provides up to 2 hours of bot runtime.
- Stopping a bot pauses the remaining runtime; starting again resumes it.
- Each user's bot runs as a separate `main.py` process.
- Admin signs in using the admin username/password above.
- Admin can review users, adjust credits, reset passwords, delete users, inspect logs, and manage local coupon codes.

## Notes

The dashboard's VPlink task/credit-link workflow is not enabled. Coupon generation/import creates local redeemable codes, not VPlink short links. Use a persistent volume for the database/logs and set a stable `SECRET_KEY`. Test on the host before opening registration publicly.
