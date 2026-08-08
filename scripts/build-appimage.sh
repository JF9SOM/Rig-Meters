#!/bin/bash
# dist/Rig-Meters (PyInstallerでビルド済みのonefileバイナリ) から
# dist/Rig-Meters-x86_64.AppImage を作る。
set -euo pipefail

cd "$(dirname "$0")/.."

APP_NAME="Rig-Meters"
DIST_DIR="dist"
BIN_PATH="$DIST_DIR/$APP_NAME"
APPDIR="$DIST_DIR/AppDir"
APPIMAGETOOL="$DIST_DIR/appimagetool.AppImage"

if [ ! -f "$BIN_PATH" ]; then
  echo "error: $BIN_PATH not found. Run pyinstaller first." >&2
  exit 1
fi

rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin"
cp "$BIN_PATH" "$APPDIR/usr/bin/$APP_NAME"
chmod +x "$APPDIR/usr/bin/$APP_NAME"

cp assets/icon.png "$APPDIR/$APP_NAME.png"
cp scripts/rig-meters.desktop "$APPDIR/$APP_NAME.desktop"
ln -sf "usr/bin/$APP_NAME" "$APPDIR/AppRun"

if [ ! -x "$APPIMAGETOOL" ]; then
  curl -sL -o "$APPIMAGETOOL" \
    https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage
  chmod +x "$APPIMAGETOOL"
fi

ARCH=x86_64 "$APPIMAGETOOL" --appimage-extract-and-run "$APPDIR" "$DIST_DIR/$APP_NAME-x86_64.AppImage"

echo "wrote $DIST_DIR/$APP_NAME-x86_64.AppImage"
