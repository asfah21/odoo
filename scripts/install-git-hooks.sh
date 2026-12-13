#!/usr/bin/env bash
# Install a Git post-merge hook so `git pull origin main` automatically deploys
# the frontend builds when frontend/home or frontend/helpdesk changed.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
HOOK="$(git rev-parse --git-path hooks)/post-merge"
DEPLOY="$ROOT/scripts/deploy-frontend.sh"

if ! git rev-parse --git-dir >/dev/null 2>&1; then
    echo "ERROR: $ROOT bukan Git repository." >&2
    exit 1
fi

if [ ! -f "$DEPLOY" ]; then
    echo "ERROR: $DEPLOY tidak ditemukan." >&2
    exit 1
fi

chmod +x "$DEPLOY"

mkdir -p "$(dirname "$HOOK")"
cat >"$HOOK" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
export FRONTEND_DEPLOY_FROM_HOOK=1
exec "$ROOT/scripts/deploy-frontend.sh"
EOF

chmod +x "$HOOK"

echo "Hook terpasang: $HOOK"
echo "Sekarang setiap 'git pull origin main' akan otomatis build + publish frontend."
echo
echo "Catatan:"
echo "- Gunakan pull mode merge (default), bukan rebase."
echo "- Jika pull.rebase=true, jalankan: git config pull.rebase false"
echo "- Log deploy: $ROOT/logs/frontend-deploy.log"
