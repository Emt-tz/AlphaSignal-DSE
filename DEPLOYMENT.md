# Deployment

One command deploys, only if tests pass.

```
bash scripts/deploy.sh test        # -> dse.fiqra.io (TEST)
bash scripts/deploy.sh production  # -> dse.fiqra.io (PRODUCTION)
```

## How it works

1. `scripts/deploy.sh` refuses uncommitted changes, runs tests, then pushes
   to the `test` or `production` branch on GitHub.
2. GitHub Actions (`.github/workflows/deploy-*.yml`) SSHes into the VPS and
   runs: `git pull → pip install → pytest → pm2 restart`.
3. Server `.env` files are gitignored, so each environment keeps its own
   config (M-Pesa keys, Telegram tokens, etc.).

Watch deploys: https://github.com/Emt-tz/AlphaSignal-DSE/actions

## GitHub repo secrets (Settings → Secrets → Actions)

| Secret | Example | Meaning |
|---|---|---|
| `PROD_SSH_HOST` | `34.x.x.x` | VPS IP address |
| `PROD_SSH_USER` | `emmanuel` | SSH user on the VPS |
| `PROD_SSH_KEY` | *private key* | SSH deploy key |
| `PROD_APP_DIR` | `/home/emmanuel/alphasignal-dse` | App path on VPS |
| `TEST_SSH_HOST` / `TEST_SSH_USER` / `TEST_SSH_KEY` / `TEST_APP_DIR` | — | Same, for test VPS |

## First-time server setup

```bash
# On the VPS (Ubuntu):
sudo bash scripts/setup-server.sh emmanuel
```

This installs Python, Node.js, nginx, pm2, certbot, clones the repo,
sets up the venv, builds the dashboard, configures nginx for dse.fiqra.io,
gets SSL certs, and starts API + dashboard via pm2.

## DNS setup

Add an A record in your DNS provider:

```
dse.fiqra.io  →  A  →  <your-vps-ip>
```

## Services

| Service | Port | pm2 name |
|---|---|---|
| FastAPI (API) | 8000 | `alphasignal-api` |
| Next.js (Dashboard) | 3000 | `alphasignal-dashboard` |

Both reverse-proxied through nginx on ports 80/443.

## Cron jobs (set up by setup-server.sh)

| Schedule | Task |
|---|---|
| Weekdays 5pm EAT | Daily pipeline: scrape → features → signals → notify |
| Sunday 3am EAT | Retrain ML model on latest data |

## Architecture

```
Internet → nginx (443/SSL) → dse.fiqra.io
                ├── /api/*  → uvicorn :8000 (FastAPI)
                └── /*      → next   :3000 (Dashboard)
```
