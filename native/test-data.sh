#!/usr/bin/env bash
# Run from the fork checkout with android-bridge run bash native/test-data.sh.
set -euo pipefail

cd "$(dirname "$0")/.."
abi=$(adb shell getprop ro.product.cpu.abi | tr -d '\r')
case "$abi" in
    arm64-v8a) arch=Arm64 ;;
    armeabi-v7a) arch=Arm32 ;;
    x86_64) arch=X64 ;;
    x86) arch=X86 ;;
    *) echo "Unsupported device ABI $abi" >&2; exit 1 ;;
esac

./gradlew -p native --max-workers=1 "-Pabi=$abi" ":data:linkDebugTestAndroidNative$arch"
folder=$(adb shell mktemp -d /data/local/tmp/nia-tests.XXXXXXXX | tr -d '\r')
trap 'adb shell rm -f "$folder/test.kexe" "$folder/news.json" "$folder/topics.json"; adb shell rmdir "$folder"' EXIT
adb push "native/data/build/bin/androidNative$arch/debugTest/test.kexe" \
    core/network/src/main/assets/{news,topics}.json "$folder/"
adb shell "cd '$folder' && chmod 700 test.kexe && timeout 120 ./test.kexe"
