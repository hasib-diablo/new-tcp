# DIABLO TCP Web Panel

The repository now starts the Flask web dashboard through the root `Procfile`:

```text
web: python web.py
```

## Hosting environment

Set these variables in Railway/your host (do not commit real passwords):

- `ADMIN_USERNAME=admin`
- `ADMIN_PASSWORD` = a strong admin password
- `SECRET_KEY` = a long random secret
- `DIABLO_DATA_DIR=/data`
- `USER_DB_PATH=/data/users.db`
- `REGION_PREF=BD`
- `PORT` is normally supplied by the host

Attach a persistent volume at `/data`. The database, per-user bot credential files, and runtime logs are stored there. Per-user bot credentials are written to private files with restrictive permissions and are not stored as plaintext in the SQLite user table.

## Accounts and bot sessions

- New users receive 4 credits.
- One credit provides up to 2 hours of bot runtime.
- Stopping a bot pauses the remaining runtime; starting again resumes it.
- Each user's bot runs as a separate `main.py` process, keeping bot runtime state isolated between accounts.
- The admin signs in using the admin username/password above, then opens the Admin dashboard.
- Admin can review users, adjust credits, reset passwords, delete users, inspect logs, and manage local coupon codes.

## Notes

The dashboard's VPlink task/credit-link workflow requires its external provider credentials and is not enabled by this backend yet. Coupon generation/import currently creates local redeemable codes; it does not create VPlink short links. Test bot login and process control on the target host before opening registration publicly. Use a persistent volume and set a stable `SECRET_KEY`.
