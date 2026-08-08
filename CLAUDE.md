# Rig-Meters

## 概要

rigctld（ctld-launcherで起動済み）に接続し、ALC / SWR / Power を
実機（FT-991等）風の横棒メーターでデスクトップ表示する、シンプルなPythonアプリ。

- 通信は rigctld とのTCPソケット通信のみ（Hamlibライブラリ本体には依存しない）
- GUIは PySide6 の QPainter による自作横棒メーター（BarMeter）
- ポーリング間隔はデフォルト3秒（他のCAT通信を妨害しないため、短周期にはしない）
  - 3秒ごとに1回rigctldから値を読み、次のポーリングまでは直前の値を
    そのまま静止表示する（針が滑らかに動いたり補間したりはしない）
- Mac / Windows / Linux 向けにビルド・配布できる（後述）

## ベースファイル

このフォルダ内の `rig_meter_gui.py` を土台にすること。
ゼロから作り直さず、このファイルの構成
（RigctldClient / BarMeter / SettingsDialog / MeterWindow）を
そのまま拡張・調整していく。

## 変更してはいけないもの（現時点）

- rigctld との通信方式（TCPソケットのみ、Hamlibライブラリへの直接依存を追加しない）
- デフォルトのポーリング間隔（3秒）
- メーター種別（ALC / SWR / Power の3つ）

## 現在の実装状況

初期タスク（venv整備・README作成・起動確認）は完了済み。
その後、以下を実装済み：

- **表示スタイル**: 針メーター → FT-991風の横棒メーター（`BarMeter`）に変更。
  Sメーター行は表示しない。下側の目盛りのみ表示
- **SWR**: 実機同様、低い値ほど間隔が詰まる固定目盛り（1.0/1.5/2.0/3.0/5.0/∞）
- **Power**: `RFPOWER_METER_WATTS`（実測ワット数）を使用。対数スケール
  （`log_ratio` / `log_ticks`、1-3-10-30-...系列）で表示。最大値は設定画面で
  変更可能（既定50W）。値は小数点以下切り捨てで整数表示
- **ALC**: 既定 `max=0.3`。最大値は設定画面で変更可能。目盛りは自動生成
  （`auto_ticks`）だが、数値ラベルは両端（min/max）のみ表示し、
  中間（1/3・2/3位置）は目盛り線だけでラベルなし（最大値変更時に半端な
  小数が出ないようにするため）
- **数値表示のフォント**: 各メーター左側の現在値は視認性のため大きめのフォント
- **設定画面**（メニューバー「設定」→「接続設定...」）:
  IPアドレス・ポーリング間隔・Power最大値・ALC最大値を変更可能
- **ウィンドウ**: 起動時は画面左上に配置。上部の余白は上下均等になるよう調整済み
- **英語版README** (`README.en.md`) を用意し、相互リンク
- **CI/ビルド**:
  - `.github/workflows/ci.yml`: push/PR時にMac/Windows/Linuxで
    依存インストール＋オフスクリーン起動スモークテスト
  - `.github/workflows/build-release.yml`: `v*`タグpush時に
    Windows(NSISインストーラー) / macOS(dmg) / Linux(AppImage) を
    ビルドしGitHub Releaseに自動添付。`workflow_dispatch`で
    個別プラットフォームのテストビルドも可能
  - `assets/icon.png`: PySide6で生成したアプリアイコン（ビルド時に
    各OS向け形式へ変換。`scripts/generate-icns.sh` / `scripts/generate_ico.py`）
  - `scripts/`: `installer.nsi`（Windows）、`build-dmg.sh`（macOS）、
    `build-appimage.sh` + `rig-meters.desktop`（Linux）

## スコープ

このファイルに書かれていない機能追加・最適化・リファクタリングを
自己判断で進めないこと。迷ったら実装を進める前に確認する。
（このドキュメントは実装が進むたびに更新し、最新の状態を反映させる）

## 環境

- 開発機: Mac（Claude Desktop経由でこのフォルダを直接操作）
- Python: venv環境で管理
- GUI: PySide6
- リポジトリ: https://github.com/JF9SOM/Rig-Meters （public）
