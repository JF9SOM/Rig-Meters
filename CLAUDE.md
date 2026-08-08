# Rig-Meters

## 概要

rigctld（ctld-launcherで起動済み）に接続し、ALC / SWR / Power を
針メーター風にデスクトップ表示する、Mac向けのシンプルなPythonアプリ。

- 通信は rigctld とのTCPソケット通信のみ（Hamlibライブラリ本体には依存しない）
- GUIは PySide6 の QPainter による自作ニードルメーター
- ポーリング間隔はデフォルト3秒（他のCAT通信を妨害しないため、短周期にはしない）

## ベースファイル

このフォルダ内の `rig_meter_gui.py` を土台にすること。
ゼロから作り直さず、このファイルの構成（RigctldClient / NeedleMeter / MeterWindow）を
そのまま拡張・調整していく。

## 変更してはいけないもの（現時点）

- rigctld との通信方式（TCPソケットのみ、Hamlibライブラリへの直接依存を追加しない）
- デフォルトのポーリング間隔（3秒）
- メーター種別（ALC / SWR / Power の3つ）

## やってほしいこと（最初のタスク）

0. 作業を始める前に、まずこのMacにPython3が入っているか確認してください。入っていなければ Homebrew でインストールしてから進めてください。

1. プロジェクトとして体裁を整える
   - venv + `requirements.txt`（PySide6のみ）
   - `rig_meter_gui.py` を適切な場所に配置（そのままで可）
2. `README.md` を作成し、以下を記載
   - セットアップ手順（venv作成〜起動まで）
   - 前提として ctld-launcher で rigctld を起動しておくこと
   - `METER_CONFIG` の `level_name` / `min` / `max` は実機のrigctldに
     `l ?` で確認して調整が必要な旨
3. まず起動して針が動くことを確認できる状態まで。
   エラーハンドリングやレイアウトの作り込みはまだしない。

## スコープ

上記以外の機能追加・最適化・リファクタリングはしないこと。
迷ったら実装を進める前に確認する。

## 環境

- 開発機: Mac（Claude Desktop経由でこのフォルダを直接操作）
- Python: venv環境で管理
- GUI: PySide6
