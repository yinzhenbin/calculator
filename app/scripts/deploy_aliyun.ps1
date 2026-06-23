# 一键部署到阿里云 ECS（Windows PowerShell）
# 用法: .\scripts\deploy_aliyun.ps1 -Remote root@your-ecs-ip

param(
    [Parameter(Mandatory = $true)]
    [string]$Remote,
    [string]$DeployPath = "/opt/calculator"
)

$ErrorActionPreference = "Stop"
$ProjectDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)

Write-Host ">>> 同步项目到 ${Remote}:${DeployPath}" -ForegroundColor Cyan
ssh $Remote "mkdir -p $DeployPath"
scp -r "$ProjectDir\calculator" "$ProjectDir\main.py" "$ProjectDir\pyproject.toml" "$ProjectDir\requirements.txt" "$ProjectDir\deploy" "$ProjectDir\static" "${Remote}:${DeployPath}/"

Write-Host ">>> 启动 Docker 服务" -ForegroundColor Cyan
$remoteCmd = @"
set -e
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
  systemctl enable docker && systemctl start docker
fi
cd $DeployPath/deploy
docker compose down || true
docker compose up -d --build
docker compose ps
"@

ssh $Remote $remoteCmd

Write-Host ""
Write-Host "部署完成。请在阿里云安全组放行 TCP 80。" -ForegroundColor Green
Write-Host "首页: http://<ECS公网IP>/"
Write-Host "Web 计算器: http://<ECS公网IP>/app/"
Write-Host "APK: http://<ECS公网IP>/download/calculator.apk"
