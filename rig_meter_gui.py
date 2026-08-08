"""
rig_meter_gui.py
-----------------
ctld-launcher で起動済みの rigctld (デフォルト: localhost:4532) に
数秒間隔でポーリングし、ALC / SWR / Power を針メーター風に表示する最小サンプル。

依存:
    pip install PySide6

前提:
    ctld-launcher で rigctld を起動しておくこと
    （このスクリプト自身はHamlibライブラリと一切リンクしない）

想定するリグ:
    FTX-1F / FT-991A （rigctld 側のモデル定義に依存）
    level コマンドの対応可否は起動中の rigctld に対して
    `l ?` を送って事前に確認しておくこと。
"""

import math
import socket
import sys

from PySide6.QtCore import Qt, QTimer, QPointF, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QFont, QAction
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QMainWindow,
    QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QSpinBox, QDoubleSpinBox,
)


# ---------------------------------------------------------------------------
# rigctld との通信
# ---------------------------------------------------------------------------
class RigctldClient:
    """rigctld に対してテキストコマンドを送り、応答を返すだけの薄いラッパー。
    Hamlibライブラリ本体には一切依存しない（TCPソケット通信のみ）。
    """

    def __init__(self, host: str = "localhost", port: int = 4532, timeout: float = 1.5):
        self.host = host
        self.port = port
        self.timeout = timeout

    def _send(self, cmd: str) -> str:
        try:
            with socket.create_connection((self.host, self.port), timeout=self.timeout) as s:
                s.sendall((cmd + "\n").encode())
                data = s.recv(1024).decode(errors="ignore").strip()
                return data
        except OSError:
            # rigctld未起動・CAT未接続などは呼び出し側でNoneとして扱う
            return ""

    def get_level(self, level_name: str) -> float | None:
        """例: level_name='ALC' -> 'l ALC' を送信して数値を取得"""
        raw = self._send(f"l {level_name}")
        try:
            return float(raw)
        except ValueError:
            return None


def auto_ticks(min_val: float, max_val: float, unit: str = "", count: int = 4):
    """min〜maxを等間隔に分割した目盛り [(位置比率0〜1, ラベル), ...] を作る。
    数値ラベルは両端(min/max)のみ表示し、間の目盛り線はラベルなしで残す
    （最大値がユーザー設定で変わると中間の数値が半端な小数になりやすいため）。"""
    span = max_val - min_val
    decimals = 0 if span >= 10 else (1 if span >= 1 else 2)
    ticks = []
    for i in range(count):
        ratio = i / (count - 1)
        if i == 0 or i == count - 1:
            value = min_val + span * ratio
            label = f"{value:.{decimals}f}{unit}"
        else:
            label = ""
        ticks.append((ratio, label))
    return ticks


def log_ratio(value: float, max_val: float, floor: float = 1.0) -> float:
    """実機のパワーメーターのような対数スケールでの位置比率(0〜1)を返す。"""
    value = max(floor, min(value, max_val))
    if max_val <= floor:
        return 0.0
    return math.log10(value / floor) / math.log10(max_val / floor)


def log_ticks(max_val: float, unit: str = "", floor: float = 1.0):
    """floor(既定1)〜max_valの範囲で 1-3-10-30-100... 系列の対数目盛りを作る。"""
    candidates = []
    magnitude = floor
    while magnitude <= max_val:
        candidates.append(magnitude)
        candidates.append(magnitude * 3)
        magnitude *= 10
    candidates = [v for v in candidates if floor <= v <= max_val]
    if not candidates or candidates[-1] < max_val * 0.95:
        candidates.append(max_val)

    ticks = []
    for v in candidates:
        label = f"{v:.0f}{unit}" if v == round(v) else f"{v:.1f}{unit}"
        ticks.append((log_ratio(v, max_val, floor), label))
    return ticks


# ---------------------------------------------------------------------------
# 横棒メーターウィジェット（FT-991等の実機メーター表示を模した下側目盛り付き）
# ---------------------------------------------------------------------------
class BarMeter(QWidget):
    def __init__(self, title: str, min_val: float, max_val: float,
                 unit: str = "", color: QColor = QColor(80, 160, 230),
                 ticks=None, scale: str = "linear", log_floor: float = 1.0,
                 parent=None):
        super().__init__(parent)
        self.title = title
        self.min_val = min_val
        self.max_val = max_val
        self.unit = unit
        self.color = color
        self.fixed_ticks = ticks  # Noneなら現在のmax_valから自動生成
        self.scale = scale  # "linear" または "log"
        self.log_floor = log_floor
        self.value = min_val
        self.setMinimumSize(440, 100)

    def set_value(self, value: float):
        self.value = max(self.min_val, min(self.max_val, value))
        self.update()

    def set_max(self, max_val: float):
        self.max_val = max_val
        self.value = max(self.min_val, min(self.max_val, self.value))
        self.update()

    def _ratio(self, value: float) -> float:
        if self.scale == "log":
            return log_ratio(value, self.max_val, self.log_floor)
        if self.max_val <= self.min_val:
            return 0.0
        return max(0.0, min(1.0, (value - self.min_val) / (self.max_val - self.min_val)))

    def _ticks(self):
        if self.fixed_ticks is not None:
            return self.fixed_ticks
        if self.scale == "log":
            return log_ticks(self.max_val, self.unit, self.log_floor)
        return auto_ticks(self.min_val, self.max_val, self.unit)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()
        label_w = 92

        bar_left = label_w
        bar_right = w - 12
        bar_top = h * 0.32
        bar_bottom = h * 0.58
        bar_h = bar_bottom - bar_top

        # ラベル（タイトル＋現在値）
        painter.setPen(self.color)
        painter.setFont(QFont("Sans", 13, QFont.Bold))
        painter.drawText(0, int(bar_top - 22), label_w - 8, 20, Qt.AlignLeft, self.title)

        painter.setPen(QColor(60, 60, 60))
        painter.setFont(QFont("Sans", 20))
        if self.unit == "W":
            value_text = f"{math.floor(self.value):d} {self.unit}"
        else:
            value_text = f"{self.value:.2f} {self.unit}".strip()
        painter.drawText(0, int(bar_bottom - 26), label_w - 4, 30, Qt.AlignLeft, value_text)

        # 空バー（トラック）
        painter.setPen(QPen(QColor(120, 120, 120), 1))
        painter.setBrush(QColor(235, 235, 235))
        painter.drawRect(QRectF(bar_left, bar_top, bar_right - bar_left, bar_h))

        # 現在値まで塗りつぶし
        ratio = self._ratio(self.value)
        fill_w = (bar_right - bar_left) * ratio
        if fill_w > 0:
            painter.setPen(Qt.NoPen)
            painter.setBrush(self.color)
            painter.drawRect(QRectF(bar_left, bar_top, fill_w, bar_h))

        # 下側の目盛り（実機のS/SWR/POメーターのような固定位置の目盛り）
        painter.setPen(QPen(QColor(80, 80, 80), 1))
        painter.setFont(QFont("Sans", 8))
        for tick_ratio, label in self._ticks():
            x = bar_left + (bar_right - bar_left) * tick_ratio
            painter.drawLine(QPointF(x, bar_bottom), QPointF(x, bar_bottom + 4))
            painter.drawText(
                QRectF(x - 20, bar_bottom + 5, 40, 14), Qt.AlignCenter, label,
            )


# ---------------------------------------------------------------------------
# 接続設定ダイアログ
# ---------------------------------------------------------------------------
class SettingsDialog(QDialog):
    def __init__(self, host: str, poll_interval_sec: int, power_max_watts: float,
                 alc_max: float, parent=None):
        super().__init__(parent)
        self.setWindowTitle("設定")

        self.host_edit = QLineEdit(host)
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(1, 60)
        self.interval_spin.setSuffix(" 秒")
        self.interval_spin.setValue(poll_interval_sec)

        self.power_max_spin = QSpinBox()
        self.power_max_spin.setRange(1, 2000)
        self.power_max_spin.setSuffix(" W")
        self.power_max_spin.setValue(int(power_max_watts))

        self.alc_max_spin = QDoubleSpinBox()
        self.alc_max_spin.setRange(0.01, 2.0)
        self.alc_max_spin.setSingleStep(0.05)
        self.alc_max_spin.setDecimals(2)
        self.alc_max_spin.setValue(alc_max)

        form = QFormLayout()
        form.addRow("IPアドレス:", self.host_edit)
        form.addRow("ポーリング間隔:", self.interval_spin)
        form.addRow("Power最大値:", self.power_max_spin)
        form.addRow("ALC最大値:", self.alc_max_spin)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self):
        return (
            self.host_edit.text().strip(),
            self.interval_spin.value(),
            self.power_max_spin.value(),
            self.alc_max_spin.value(),
        )


# ---------------------------------------------------------------------------
# メインウィンドウ
# ---------------------------------------------------------------------------
class MeterWindow(QMainWindow):
    # レンジ・目盛りはリグ・rigctldモデル定義に応じて要調整。
    # SWRは実機のSWRメーターと同じ意味の値(1.0〜5.0)なので、
    # 実機同様の目盛り位置（低い値ほど間隔が詰まる）を固定で持たせている。
    METER_CONFIG = {
        "SWR": {
            "level_name": "SWR", "min": 1.0, "max": 5.0, "unit": "",
            "color": QColor(90, 170, 90),
            "ticks": [
                (0.0, "1.0"), (0.17, "1.5"), (0.32, "2.0"),
                (0.52, "3.0"), (0.78, "5.0"), (1.0, "∞"),
            ],
            "scale": "linear",
        },
        "Power": {
            "level_name": "RFPOWER_METER_WATTS", "min": 0.0, "max": 50.0, "unit": "W",
            "color": QColor(220, 70, 60),
            "ticks": None,  # 対数目盛りを自動生成
            "scale": "log",
        },
        "ALC": {
            "level_name": "ALC", "min": 0.0, "max": 0.3, "unit": "",
            "color": QColor(70, 120, 220),
            "ticks": None,  # 最大値から自動生成（設定画面で変更可）
            "scale": "linear",
        },
    }

    def __init__(self, host="localhost", port=4532, poll_interval_sec=3):
        super().__init__()
        self.setWindowTitle("Rig Meter (rigctld)")

        self.client = RigctldClient(host=host, port=port)

        settings_menu = self.menuBar().addMenu("設定")
        settings_action = QAction("接続設定...", self)
        settings_action.triggered.connect(self.open_settings_dialog)
        settings_menu.addAction(settings_action)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(12, 12, 12, 12)

        meters_layout = QVBoxLayout()
        self.meters: dict[str, BarMeter] = {}
        for name, cfg in self.METER_CONFIG.items():
            meter = BarMeter(
                name, cfg["min"], cfg["max"], cfg["unit"],
                color=cfg["color"], ticks=cfg["ticks"], scale=cfg["scale"],
            )
            self.meters[name] = meter
            meters_layout.addWidget(meter)
        layout.addLayout(meters_layout)

        # 数秒に1回のポーリング。CAT通信の妨害を避けるため短周期にはしない。
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll_meters)
        self.timer.start(poll_interval_sec * 1000)

        self.poll_meters()  # 起動直後に一度読む

    def poll_meters(self):
        for name, cfg in self.METER_CONFIG.items():
            value = self.client.get_level(cfg["level_name"])
            if value is not None:
                self.meters[name].set_value(value)

    def open_settings_dialog(self):
        dialog = SettingsDialog(
            self.client.host, self.timer.interval() // 1000,
            self.meters["Power"].max_val, self.meters["ALC"].max_val, self,
        )
        if dialog.exec() == QDialog.Accepted:
            host, poll_interval_sec, power_max_watts, alc_max = dialog.values()
            if host:
                self.client.host = host
            self.timer.setInterval(poll_interval_sec * 1000)
            self.meters["Power"].set_max(power_max_watts)
            self.meters["ALC"].set_max(alc_max)


def main():
    app = QApplication(sys.argv)
    window = MeterWindow(host="localhost", port=4532, poll_interval_sec=3)
    window.adjustSize()
    screen_geom = app.primaryScreen().availableGeometry()
    window.move(screen_geom.topLeft())
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
