# Rig-Meters

[日本語](README.md)

A simple Python desktop app that connects to `rigctld` (started via
ctld-launcher) and displays ALC / SWR / Power as analog needle meters.

- Communicates with rigctld over a TCP socket only (no direct dependency on
  the Hamlib library itself)
- GUI built with PySide6's `QPainter`, hand-drawn needle meters
- Polling interval defaults to 3 seconds (kept slow on purpose, so it doesn't
  interfere with other CAT communication)

## Download (installers)

Prebuilt installers for macOS / Windows / Linux are available on the
[Releases](https://github.com/JF9SOM/Rig-Meters/releases) page. Use these if
you don't want to set up a Python environment.

- macOS: `Rig-Meters.dmg`
- Windows: `Rig-Meters-Setup.exe`
- Linux: `Rig-Meters-x86_64.AppImage`

## Prerequisites

- **rigctld must already be running via ctld-launcher.**
  This app only opens a TCP connection to rigctld (default:
  `localhost:4532`); it does not start rigctld itself or establish CAT
  communication with the rig.
- Python 3 (e.g. installed via Homebrew) — only needed if running from
  source.

## Setup (running from source)

```bash
cd Rig-Meters
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Running

Make sure rigctld is running via ctld-launcher, then:

```bash
source venv/bin/activate
python3 rig_meter_gui.py
```

Three needle meters (ALC / SWR / Power) appear and refresh every 3 seconds.

## Adjusting METER_CONFIG

The `level_name` / `min` / `max` values in `MeterWindow.METER_CONFIG`
(inside `rig_meter_gui.py`) depend on your rig and rigctld model
definition — supported levels and their actual value ranges vary.

Check what your running rigctld supports with:

```bash
echo "l ?" | nc localhost 4532
```

(If `nc` isn't available, `telnet localhost 4532` works too — send `l ?`
after connecting, then `q` to quit.)

Level name support (e.g. `ALC`, `SWR`, `RFPOWER`) and the actual value
ranges returned differ by rig and rigctld model, so adjust the display
range (`min` / `max`) here if it doesn't match your actual rig.

## Current scope

This is at the stage of "launch it and confirm the needles move." Error
handling and layout polish haven't been done yet.
