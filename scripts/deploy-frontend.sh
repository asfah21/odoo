#!/usr/bin/env bash
# Build the SvelteKit frontends and publish them into the Odoo addon static dirs.
# Intended to run from a Git post-merge hook, but safe to run manually.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

LOG_DIR="$ROOT/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/frontend-deploy.log"
exec > >(tee -a "$LOG_FILE") 2>&1

log() {
    printf '[%s] %s\n' "$(date '+%F %T')" "$*"
}

# Avoid overlapping deploys when two pulls happen close together.
LOCK_FILE="$(git rev-parse --git-path frontend-deploy.lock)"
exec 9>"$LOCK_FILE"
if ! flock -n 9; then
    log 'Deploy frontend lain sedang berjalan. Keluar.'
    exit 1
fi

log 'Mulai deploy frontend.'

# The post-merge hook exports FRONTEND_DEPLOY_FROM_HOOK=1 and lets the script
# build only what changed. A manual run (or FORCE=1) builds both apps.
HOME_CHANGED=0
HELPDESK_CHANGED=0

if [ "${FORCE:-0}" = '1' ] || [ -z "${FRONTEND_DEPLOY_FROM_HOOK:-}" ]; then
    HOME_CHANGED=1
    HELPDESK_CHANGED=1
else
    # ORIG_HEAD is the commit before git pull/merge. Without it, build both.
    BASE=''
    if git rev-parse --verify -q ORIG_HEAD >/dev/null; then
        BASE="$(git rev-parse ORIG_HEAD)"
    fi

    changed() {
        local path="$1"
        if [ -z "$BASE" ]; then
            return 0
        fi
        ! git diff --quiet "$BASE" HEAD -- "$path"
    }

    if changed 'frontend/home'; then
        HOME_CHANGED=1
    fi
    if changed 'frontend/helpdesk'; then
        HELPDESK_CHANGED=1
    fi
fi

if [ "$HOME_CHANGED" -eq 0 ] && [ "$HELPDESK_CHANGED" -eq 0 ]; then
    log 'Tidak ada perubahan frontend. Selesai.'
    exit 0
fi

if ! docker info >/dev/null 2>&1; then
    log 'ERROR: user ini tidak dapat mengakses Docker. Tambahkan ke grup docker atau jalankan deploy sebagai user yang tepat.'
    exit 1
fi

if ! command -v rsync >/dev/null 2>&1; then
    log 'ERROR: rsync belum terpasang. Jalankan: sudo apt-get install -y rsync'
    exit 1
fi

build_app() {
    local dir="$1"
    log "Build $dir"
    docker run --rm \
        -v "$ROOT/$dir:/app" \
        -v /app/node_modules \
        -w /app \
        node:22-alpine \
        sh -lc 'npm ci --no-audit --no-fund && npm run build'
}

publish_app() {
    local src="$1"
    local dest="$2"
    log "Publish $src -> $dest"

    local use_sudo=0
    if [ "$(id -u)" -ne 0 ] && sudo -n true >/dev/null 2>&1; then
        use_sudo=1
    fi

    if [ "$use_sudo" -eq 1 ]; then
        sudo -n mkdir -p "$dest"
        sudo -n rsync -a "$src/" "$dest/"
        sudo -n chmod -R a+rX "$dest"
        return
    fi

    if [ ! -d "$dest" ] && [ ! -w "$(dirname "$dest")" ]; then
        log "ERROR: $dest tidak dapat dibuat dan sudo tanpa password tidak tersedia."
        exit 1
    fi
    if [ -d "$dest" ] && [ ! -w "$dest" ]; then
        log "ERROR: $dest tidak dapat ditulis dan sudo tanpa password tidak tersedia."
        exit 1
    fi

    mkdir -p "$dest"
    rsync -a "$src/" "$dest/"
    chmod -R a+rX "$dest"
}

if [ "$HOME_CHANGED" -eq 1 ]; then
    build_app 'frontend/home'
fi

if [ "$HELPDESK_CHANGED" -eq 1 ]; then
    build_app 'frontend/helpdesk'
fi

if [ "$HOME_CHANGED" -eq 1 ]; then
    publish_app \
        "$ROOT/frontend/home/build" \
        "$ROOT/addons/it_asset_home_portal/static/home"
fi

if [ "$HELPDESK_CHANGED" -eq 1 ]; then
    publish_app \
        "$ROOT/frontend/helpdesk/build" \
        "$ROOT/addons/it_asset_ticketing_portal/static/helpdesk"
fi

# Odoo reads these files from disk on each request, so a restart is optional.
# Set RESTART_ODOO=1 in the environment to restart the compose service.
if [ "${RESTART_ODOO:-0}" = '1' ]; then
    log 'Restart service odoo.'
    docker compose restart odoo
fi

log 'Selesai deploy frontend.'
