#!/bin/bash
# assets/icon.png から macOS用の assets/icon.icns を生成する。
# sips / iconutil はmacOS標準ツールなので追加インストール不要。
set -euo pipefail

cd "$(dirname "$0")/.."

SRC_PNG="assets/icon.png"
ICONSET="assets/icon.iconset"
OUT_ICNS="assets/icon.icns"

rm -rf "$ICONSET"
mkdir -p "$ICONSET"

sips -z 16 16   "$SRC_PNG" --out "$ICONSET/icon_16x16.png"     >/dev/null
sips -z 32 32   "$SRC_PNG" --out "$ICONSET/icon_16x16@2x.png"  >/dev/null
sips -z 32 32   "$SRC_PNG" --out "$ICONSET/icon_32x32.png"     >/dev/null
sips -z 64 64   "$SRC_PNG" --out "$ICONSET/icon_32x32@2x.png"  >/dev/null
sips -z 128 128 "$SRC_PNG" --out "$ICONSET/icon_128x128.png"   >/dev/null
sips -z 256 256 "$SRC_PNG" --out "$ICONSET/icon_128x128@2x.png" >/dev/null
sips -z 256 256 "$SRC_PNG" --out "$ICONSET/icon_256x256.png"   >/dev/null
sips -z 512 512 "$SRC_PNG" --out "$ICONSET/icon_256x256@2x.png" >/dev/null
sips -z 512 512 "$SRC_PNG" --out "$ICONSET/icon_512x512.png"   >/dev/null
cp "$SRC_PNG" "$ICONSET/icon_512x512@2x.png"

iconutil -c icns "$ICONSET" -o "$OUT_ICNS"
rm -rf "$ICONSET"

echo "wrote $OUT_ICNS"
