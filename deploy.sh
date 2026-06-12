#!/bin/bash
# Deploy Tolmach to Hetzner VPS
# Usage:
#   ./deploy.sh          — full rebuild (use after Dockerfile/requirements changes)
#   ./deploy.sh quick    — copy code only via docker cp + restart (fast, no rebuild)

set -e

REMOTE="root@178.104.85.164"
REMOTE_DIR="/root/Tolmach"

BACKEND_FILES=(
    backend/core/builder.py
    backend/core/builder_legacy.py
    backend/core/extractor.py
    backend/core/claude.py
    backend/billing/admin.py
    backend/billing/models.py
    backend/billing/views.py
    backend/billing/migrations/0002_dictionaryentry.py
    backend/jobs/models.py
    backend/jobs/serializers.py
    backend/jobs/views.py
    backend/jobs/urls.py
    backend/jobs/tasks.py
    backend/jobs/migrations/0004_translationjob_promo_code.py
    backend/jobs/migrations/0005_translationjob_skip_block_indices.py
    backend/jobs/migrations/0006_translationjob_use_new_layout.py
    backend/jobs/migrations/0007_remove_translationjob_use_new_layout.py
    backend/jobs/migrations/0008_translationjob_type_text_photo.py
)

FRONTEND_FILES=(
    frontend/app/page.tsx
    frontend/app/layout.tsx
    frontend/lib/types.ts
    frontend/lib/api.ts
    frontend/lib/i18n.ts
    frontend/lib/legal-i18n.ts
    frontend/lib/lang-context.tsx
    frontend/components/LangSwitcher.tsx
    frontend/components/UploadForm.tsx
    frontend/components/StatusBadge.tsx
    frontend/components/PaymentForm.tsx
    frontend/components/TextTranslateForm.tsx
    frontend/components/PhotoUploadForm.tsx
)

if [ "$1" = "quick" ]; then
    echo "==> Quick deploy: copying backend files via docker cp"
    for f in "${BACKEND_FILES[@]}"; do
        remote_path="$REMOTE_DIR/$f"
        container_path="/app/${f#backend/}"
        echo "  $f"
        scp "$f" "$REMOTE:$remote_path"
        ssh "$REMOTE" "docker cp $remote_path tolmach_backend:$container_path 2>/dev/null; docker cp $remote_path tolmach_celery:$container_path 2>/dev/null || true"
    done

    # Copy migrations
    echo "  migrations..."
    ssh "$REMOTE" "
        for f in \$(ls $REMOTE_DIR/backend/jobs/migrations/*.py $REMOTE_DIR/backend/billing/migrations/*.py 2>/dev/null); do
            app=\$(echo \$f | grep -oP '(jobs|billing)(?=/migrations)')
            base=\$(basename \$f)
            docker cp \$f tolmach_backend:/app/\${app}/migrations/\${base} 2>/dev/null || true
        done
    "
    echo "  migrations copied"

    ssh "$REMOTE" "
        cd $REMOTE_DIR
        docker compose -f docker-compose.prod.yml exec -T backend python manage.py migrate
        docker compose -f docker-compose.prod.yml restart backend celery
        docker compose -f docker-compose.prod.yml ps
    "
    echo "==> Done! https://tolmach.kv.in.ua"
    exit 0
fi

# Full rebuild
echo "==> Copying backend files to $REMOTE:$REMOTE_DIR"
for f in "${BACKEND_FILES[@]}"; do
    echo "  $f"
    scp "$f" "$REMOTE:$REMOTE_DIR/$f"
done

echo "==> Copying frontend files"
for f in "${FRONTEND_FILES[@]}"; do
    echo "  $f"
    scp "$f" "$REMOTE:$REMOTE_DIR/$f"
done

# New frontend pages — create dirs first
echo "  frontend/app/terms/page.tsx"
ssh "$REMOTE" "mkdir -p $REMOTE_DIR/frontend/app/terms"
scp "frontend/app/terms/page.tsx" "$REMOTE:$REMOTE_DIR/frontend/app/terms/page.tsx"

echo "  frontend/app/refund/page.tsx"
ssh "$REMOTE" "mkdir -p $REMOTE_DIR/frontend/app/refund"
scp "frontend/app/refund/page.tsx" "$REMOTE:$REMOTE_DIR/frontend/app/refund/page.tsx"

echo "  frontend/app/contact/page.tsx"
ssh "$REMOTE" "mkdir -p $REMOTE_DIR/frontend/app/contact"
scp "frontend/app/contact/page.tsx" "$REMOTE:$REMOTE_DIR/frontend/app/contact/page.tsx"

echo "  frontend/app/job/[id]/page.tsx"
ssh "$REMOTE" "mkdir -p '$REMOTE_DIR/frontend/app/job/[id]'"
scp "frontend/app/job/[id]/page.tsx" "$REMOTE:$REMOTE_DIR/frontend/app/job/[id]/page.tsx"

echo "==> Building and deploying on server"
ssh "$REMOTE" bash << 'EOF'
set -e
cd /root/Tolmach

if [ ! -f .env ]; then
    echo "ERROR: .env not found."
    exit 1
fi

docker compose -f docker-compose.prod.yml build backend celery frontend
docker compose -f docker-compose.prod.yml up -d
docker compose -f docker-compose.prod.yml exec -T backend python manage.py migrate
docker compose -f docker-compose.prod.yml ps
EOF

echo "==> Reloading nginx proxy..."
ssh "$REMOTE" "docker exec noshowguard_frontend nginx -s reload"
echo "==> Done! https://tolmach.kv.in.ua"
