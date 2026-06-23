# 构建 Android APK（需安装 Android SDK / Java，并执行 flet doctor 检查环境）
# 用法: .\scripts\build_android.ps1

$ErrorActionPreference = "Stop"
$ProjectDir = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $ProjectDir

Write-Host ">>> 检查 Flet 环境" -ForegroundColor Cyan
flet doctor

Write-Host ">>> 构建 APK" -ForegroundColor Cyan
flet build apk -v

$apk = Get-ChildItem -Path "build\apk" -Filter "*.apk" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $apk) {
    Write-Host "未找到 APK，请检查 build\apk 目录" -ForegroundColor Red
    exit 1
}

$destDir = Join-Path $ProjectDir "static\downloads"
New-Item -ItemType Directory -Force -Path $destDir | Out-Null
$dest = Join-Path $destDir "calculator.apk"
Copy-Item $apk.FullName $dest -Force

Write-Host ""
Write-Host "APK 已复制到: $dest" -ForegroundColor Green
Write-Host "部署到阿里云后可通过 /download/calculator.apk 下载"
