#!/usr/bin/env bash
# 一键部署到阿里云 ECS
# 用法: bash deploy/deploy.sh root@your-ecs-ip

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

if [ -f "$SCRIPT_DIR/.env" ]; then
  # shellcheck disable=SC1091
  source "$SCRIPT_DIR/.env"
fi

REMOTE="${1:-${ALIYUN_HOST:-}}"
DEPLOY_PATH="${ALIYUN_DEPLOY_PATH:-/opt/calculator}"

if [ -z "$REMOTE" ]; then
  echo "用法: bash deploy/deploy.sh root@your-ecs-ip"
  echo "或在 deploy/.env 中设置 ALIYUN_HOST"
  exit 1
fi

echo ">>> 同步项目到 $REMOTE:$DEPLOY_PATH"
ssh "$REMOTE" "mkdir -p $DEPLOY_PATH"
rsync -avz --delete \
  --exclude '.git' \
  --exclude '__pycache__' \
  --exclude '.venv' \
  --exclude 'build' \
  --exclude 'dist' \
  "$PROJECT_DIR/" "$REMOTE:$DEPLOY_PATH/"

echo ">>> 安装 Docker（如未安装）并启动服务"
ssh "$REMOTE" bash -s <<EOF
set -e
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
  systemctl enable docker
  systemctl start docker
fi
if ! docker compose version >/dev/null 2>&1; then
  mkdir -p /usr/local/lib/docker/cli-plugins
  curl -SL "https://github.com/docker/compose/releases/download/v2.29.7/docker-compose-linux-x86_64" \
    -o /usr/local/lib/docker/cli-plugins/docker-compose
  chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
fi
cd $DEPLOY_PATH/deploy
docker compose down || true
docker compose up -d --build
docker compose ps
EOF

echo ""
echo "部署完成。请在阿里云安全组放行 TCP 80 端口。"
echo "访问: http://<你的ECS公网IP>/"
echo "在线计算器: http://<你的ECS公网IP>/app/"
echo "APK 下载: http://<你的ECS公网IP>/download/calculator.apk"
