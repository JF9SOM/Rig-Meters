# Rig-Meters

[English](README.en.md)

rigctld（ctld-launcher で起動済みのもの）に接続し、ALC / SWR / Power を
針メーター風にデスクトップ表示する、シンプルなPythonアプリ。

- 通信は rigctld とのTCPソケット通信のみ（Hamlibライブラリ本体には依存しない）
- GUIは PySide6 の QPainter による自作ニードルメーター
- ポーリング間隔はデフォルト3秒（他のCAT通信を妨害しないため、短周期にはしない）

## ダウンロード（インストーラー）

Mac / Windows / Linux 向けのビルド済みインストーラーを
[Releases](https://github.com/JF9SOM/Rig-Meters/releases) に用意している。
Python環境が不要な場合はそちらを利用すること。

- macOS: `Rig-Meters.dmg`
- Windows: `Rig-Meters-Setup.exe`
- Linux: `Rig-Meters-x86_64.AppImage`

## 前提

- **ctld-launcher で rigctld を起動しておくこと。**
  このアプリは rigctld（デフォルト: `localhost:4532`）にTCP接続するだけで、
  rigctld 自体の起動・リグとのCAT接続確立は行わない。
- Python3（Homebrewなどでインストール済みであること。ソースから実行する場合のみ必要）

## セットアップ（ソースから実行する場合）

```bash
cd Rig-Meters
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 起動

ctld-launcher で rigctld が起動していることを確認したうえで:

```bash
source venv/bin/activate
python3 rig_meter_gui.py
```

ALC / SWR / Power の3つの針メーターが表示され、3秒間隔で更新される。

## METER_CONFIG の調整について

`rig_meter_gui.py` 内の `MeterWindow.METER_CONFIG` にある
`level_name` / `min` / `max` は、リグ・rigctldのモデル定義によって
対応レベルや実際の値域が異なる。

起動中の rigctld に対して以下のコマンドで対応レベルを確認し、
必要に応じて調整すること。

```bash
echo "l ?" | nc localhost 4532
```

（`nc` が無い場合は `telnet localhost 4532` などでも可。接続後に `l ?` を送信して `q` で終了）

レベル名（例: `ALC`, `SWR`, `RFPOWER` など）の対応状況、および実際に
返ってくる数値の範囲はリグ・rigctldモデルごとに異なるため、
表示レンジ（`min` / `max`）が実機と合わない場合はここを調整する。

## 現状のスコープ

まず起動して針が動くことを確認できる状態まで。
エラーハンドリングやレイアウトの作り込みはまだ行っていない。
