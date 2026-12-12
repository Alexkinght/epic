#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ -x "./gradlew" ]; then
    ./gradlew assembleDebug
else
    gradle assembleDebug
fi
echo "[完成] APK 输出路径: app/build/outputs/apk/debug/app-debug.apk"
