#!/bin/bash
[ -f ${AUBIE_MNT_1:-/mnt/data}/api_keys.env ] && source ${AUBIE_MNT_1:-/mnt/data}/api_keys.env
echo "🔄 Pulling latest code..."

# ── Self-healing git clone ──────────────────────────────────────────────────
if [ -d ${AUBIE_MNT_1:-/mnt/data}/repo/.git ]; then
    cd ${AUBIE_MNT_1:-/mnt/data}/repo
    git config --global user.email "aubie@eternal.ai"
    git config --global user.name "AUBIEETERNAL"
    git remote set-url origin https://${GITHUB_TOKEN}@github.com/AUBIEETERNAL-INSTITUTE-INC/AUBIEETERNAL.git
    git config --global --add safe.directory ${AUBIE_MNT_1:-/mnt/data}/repo
    # Only a GENUINELY broken repo gets nuked. A failed fetch means the network
    # is down (offline / GitHub unreachable) — NOT corruption — so keep the
    # existing local code and carry on instead of rm -rf'ing everything.
    if ! git rev-parse --git-dir >/dev/null 2>&1; then
        echo "⚠️  Git repo genuinely corrupt — re-cloning..."
        cd ${AUBIE_MNT_1:-/mnt/data}
        rm -rf repo
        git clone https://${GITHUB_TOKEN}@github.com/AUBIEETERNAL-INSTITUTE-INC/AUBIEETERNAL.git repo
        cd repo
    elif git fetch origin 2>/dev/null; then
        git reset --hard origin/main 2>/dev/null && echo "✅ Synced to origin/main"
    else
        echo "📴 Offline / GitHub unreachable — running existing local code (no reset, no nuke)."
    fi
else
    echo "📦 First run — cloning repo..."
    mkdir -p ${AUBIE_MNT_1:-/mnt/data}
    git clone https://${GITHUB_TOKEN}@github.com/AUBIEETERNAL-INSTITUTE-INC/AUBIEETERNAL.git ${AUBIE_MNT_1:-/mnt/data}/repo
    cd ${AUBIE_MNT_1:-/mnt/data}/repo
    git config --global user.email "aubie@eternal.ai"
    git config --global user.name "AUBIEETERNAL"
    git remote set-url origin https://${GITHUB_TOKEN}@github.com/AUBIEETERNAL-INSTITUTE-INC/AUBIEETERNAL.git
fi

# ── Clear Python bytecode cache ─────────────────────────────────────────────
# Without this, Python runs stale .pyc files and ignores updated source code
echo "🧹 Clearing Python cache..."
find ${AUBIE_MNT_1:-/mnt/data}/repo -name "*.pyc" -delete 2>/dev/null
find ${AUBIE_MNT_1:-/mnt/data}/repo -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null
echo "✅ Cache cleared — swarm will run fresh source"

echo "✅ Git push configured with GitHub token"
SWARM_PATH="${AUBIE_MNT_1:-/mnt/data}/repo/swarm/swarm_v4_1.py"
echo "🦅 Launching swarm from $SWARM_PATH..."
nohup python3 -B "$SWARM_PATH" > ${AUBIE_MNT_1:-/mnt/data}/swarm.log 2>&1 &
echo "✅ Swarm PID: $!"
tail -f ${AUBIE_MNT_1:-/mnt/data}/swarm.log &
echo "🚀 Launching Streamlit on port 80..."
exec python3 -B -m streamlit run ${AUBIE_MNT_1:-/mnt/data}/repo/app.py \
    --server.port=80 \
    --server.address=0.0.0.0 \
    --server.headless=true
