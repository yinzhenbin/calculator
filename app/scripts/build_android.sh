#!/usr/bin/env bash
# 构建 Android APK
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo ">>> flet doctor"
flet doctor

echo ">>> flet build apk"
flet build apk -v

APK="$(find build/apk -name '*.apk' -type f | head -n 1)"
if [ -z "$APK" ]; then
  echo "未找到 APK 文件"
  exit 1
fi

mkdir -p static/downloads
cp "$APK" static/downloads/calculator.apk
echo "APK 已复制到 static/downloads/calculator.apk"
