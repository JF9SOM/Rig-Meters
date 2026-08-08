#!/bin/bash
# dist/Rig-Meters.app (PyInstallerでビルド済み) から dist/Rig-Meters.dmg を作る。
# hdiutilはmacOS標準ツールなので追加インストール不要。
set -euo pipefail

cd "$(dirname "$0")/.."

APP_NAME="Rig-Meters"
DIST_DIR="dist"
APP_PATH="$DIST_DIR/$APP_NAME.app"
DMG_PATH="$DIST_DIR/$APP_NAME.dmg"

if [ ! -d "$APP_PATH" ]; then
  echo "error: $APP_PATH not found. Run pyinstaller first." >&2
  exit 1
fi

STAGING_DIR="$(mktemp -d)"
trap 'rm -rf "$STAGING_DIR"' EXIT

cp -R "$APP_PATH" "$STAGING_DIR/"
ln -s /Applications "$STAGING_DIR/Applications"

rm -f "$DMG_PATH"
hdiutil create -volname "$APP_NAME" -srcfolder "$STAGING_DIR" -ov -format UDZO "$DMG_PATH"

echo "wrote $DMG_PATH"
