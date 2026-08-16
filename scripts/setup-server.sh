#!/usr/bin/env bash
# One-time server setup for AlphaSignal DSE on a fresh Ubuntu VPS
# Run as: sudo bash scripts/setup-server.sh
set -euo pipefail

APP_USER="${1:-emmanuel}"
APP_DIR="/home/$APP_USER/alphasignal-dse"
DOMAIN="dse.fiqra.io"

echo "==> Installing system dependencies"
apt-get update
apt-get install -y python3 python3-venv python3-pip nginx certbot python3-certbot-nginx git curl

echo "==> Installing Node.js 20 (for dashboard)"
curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
apt-get install -y nodejs

echo "==> Installing pm2"
npm install -g pm2

echo "==> Setting up app directory"
su - "$APP_USER" -c "
  cd ~
  git clone https://github.com/Emt-tz/AlphaSignal-DSE.git alphasignal-dse || true
  cd alphasignal-dse

  # Python API
  python3 -m venv venv
  source venv/bin/activate
  pip install -r requirements.txt

  # Dashboard
  cd dashboard
  npm install
  npm run build
  cd ..

  # Create logs directory
  mkdir -p logs

  # Create .env from example
  cp .env.example .env 2>/dev/null || true
  echo 'Edit $APP_DIR/.env with your real credentials'
"

echo "==> Configuring nginx"
cp "$APP_DIR/scripts/nginx-dse.fiqra.io.conf" /etc/nginx/sites-available/dse.fiqra.io
ln -sf /etc/nginx/sites-available/dse.fiqra.io /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx

echo "==> Getting SSL certificate"
certbot --nginx -d "$DOMAIN" --non-interactive --agree-tos -m emmanuelmtera8@gmail.com || echo "Certbot failed — add DNS A record for $DOMAIN first"

echo "==> Starting services with pm2"
su - "$APP_USER" -c "
  cd $APP_DIR

  # Start API
  pm2 start 'source venv/bin/activate && uvicorn src.api.main:app --host 127.0.0.1 --port 8000' \
    --name alphasignal-api --interpreter bash

  # Start Dashboard
  cd dashboard
  pm2 start npm --name alphasignal-dashboard -- start
  cd ..

  pm2 save
  pm2 startup systemd -u $APP_USER --hp /home/$APP_USER | tail -1 | bash
"

echo "==> Setting up daily pipeline cron (5pm EAT = 2pm UTC, weekdays)"
CRON_CMD="cd $APP_DIR && source venv/bin/activate && python -m src.pipeline.daily_runner >> logs/pipeline.log 2>&1"
(crontab -u "$APP_USER" -l 2>/dev/null | grep -v "daily_runner"; echo "0 14 * * 1-5 $CRON_CMD") | crontab -u "$APP_USER" -

echo "==> Setting up ML model retrain (weekly, Sunday 3am UTC)"
TRAIN_CMD="cd $APP_DIR && source venv/bin/activate && python -m src.models.train >> logs/train.log 2>&1"
(crontab -u "$APP_USER" -l 2>/dev/null | grep -v "models.train"; echo "0 3 * * 0 $TRAIN_CMD") | crontab -u "$APP_USER" -

echo ""
echo "=========================================="
echo " AlphaSignal DSE Setup Complete!"
echo "=========================================="
echo " Domain: https://$DOMAIN"
echo " API:    https://$DOMAIN/api/"
echo " Docs:   https://$DOMAIN/docs"
echo ""
echo " NEXT STEPS:"
echo " 1. Add DNS A record: $DOMAIN -> this server's IP"
echo " 2. Edit $APP_DIR/.env with real credentials"
echo " 3. Run certbot again after DNS propagates"
echo " 4. Add GitHub repo secrets (see DEPLOYMENT.md)"
echo "=========================================="
