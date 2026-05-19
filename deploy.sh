#!/bin/bash
# Deploy Tolmach to Hetzner VPS
# Usage: ./deploy.sh

set -e

REMOTE="root@178.104.85.164"
REMOTE_DIR="/root/Tolmach"

echo "==> Syncing to $REMOTE:$REMOTE_DIR"
rsync -avz --exclude='node_modules' --exclude='.next' \
    --exclude='venv' --exclude='__pycache__' \
    --exclude='.git' --exclude='*.pyc' \
    --exclude='db.sqlite3' --exclude='media' \
    --exclude='staticfiles' \
    ./ "$REMOTE:$REMOTE_DIR/"

echo "==> Deploying on server"
ssh "$REMOTE" bash << 'EOF'
set -e
cd /root/Tolmach

if [ ! -f .env ]; then
    echo "ERROR: .env not found. Run:"
    echo "  ssh root@178.104.85.164 'cp /root/Tolmach/.env.example /root/Tolmach/.env && nano /root/Tolmach/.env'"
    exit 1
fi

docker compose -f docker-compose.prod.yml build backend frontend
docker compose -f docker-compose.prod.yml up -d
docker compose -f docker-compose.prod.yml ps
EOF

echo "==> Done! https://tolmach.kv.in.ua"
