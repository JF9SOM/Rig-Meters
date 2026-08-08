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

from PySide6.QtCore import Qt, QTimer, QPointF
from PySide6.QtGui import QPainter, QPen, QColor, QFont, QAction
from PySide6.QtWidgets import (
    QApplication, QWidget, QHBoxLayout, QVBoxLayout, QMainWindow,
    QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QSpinBox,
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


# ---------------------------------------------------------------------------
# 針メーターウィジェット
# ---------------------------------------------------------------------------
class NeedleMeter(QWidget):
    def __init__(self, title: str, min_val: float, max_val: float,
                 unit: str = "", parent=None):
        super().__init__(parent)
        self.title = title
        self.min_val = min_val
        self.max_val = max_val
        self.unit = unit
        self.value = min_val
        self.setMinimumSize(180, 165)

    def set_value(self, value: float):
        self.value = max(self.min_val, min(self.max_val, value))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()
        cx = w / 2
        radius = min(w, h) * 0.38

        # 目盛りの角度範囲（時計の7時〜5時方向、270度スイープの下半分バージョン）
        start_angle = 210   # 度（度数法, 0度=右方向, 反時計回り）
        sweep_angle = -240  # 時計回りに240度分

        # アークは start_angle=210°/-30° で開いているため、実際の縦幅は
        # 半径2つ分ではなく「上端(cy-radius)〜開口部(cy+radius*0.5)」の1.5radius分。
        # タイトル・数値テキストの高さも合わせて逆算し、
        # 円弧の上の余白と数値テキスト下の余白が等しくなる位置に中心を置く。
        title_h, value_h = 18, 18
        gap_arc_title, gap_title_value = 6, 2
        text_block_h = gap_arc_title + title_h + gap_title_value + value_h
        margin = max((h - text_block_h - radius * 1.5) / 2, 2)
        cy = margin + radius

        # 背景アーク
        pen = QPen(QColor(80, 80, 80), 6)
        painter.setPen(pen)
        painter.drawArc(
            int(cx - radius), int(cy - radius), int(radius * 2), int(radius * 2),
            start_angle * 16, sweep_angle * 16,
        )

        # 針
        ratio = (self.value - self.min_val) / (self.max_val - self.min_val)
        needle_angle_deg = start_angle + sweep_angle * ratio
        needle_angle_rad = math.radians(needle_angle_deg)
        needle_len = radius * 0.85
        nx = cx + needle_len * math.cos(needle_angle_rad)
        ny = cy - needle_len * math.sin(needle_angle_rad)

        # 針の色：SWR系は高いと危険域を赤くする、それ以外は緑固定でも可
        needle_color = QColor(220, 40, 40) if ratio > 0.8 else QColor(30, 160, 60)
        painter.setPen(QPen(needle_color, 3))
        painter.drawLine(QPointF(cx, cy), QPointF(nx, ny))

        # 中心の軸
        painter.setBrush(QColor(40, 40, 40))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(cx, cy), 5, 5)

        # タイトルと数値。アーク開口部のすぐ下から積み上げて配置する。
        title_top = cy + radius * 0.5 + gap_arc_title
        value_top = title_top + title_h + gap_title_value

        painter.setPen(QColor(20, 20, 20))
        painter.setFont(QFont("Sans", 11, QFont.Bold))
        painter.drawText(0, int(title_top), w, title_h, Qt.AlignCenter, self.title)

        painter.setFont(QFont("Sans", 13))
        value_text = f"{self.value:.1f} {self.unit}".strip()
        painter.drawText(0, int(value_top), w, value_h, Qt.AlignCenter, value_text)


# ---------------------------------------------------------------------------
# 接続設定ダイアログ
# ---------------------------------------------------------------------------
class SettingsDialog(QDialog):
    def __init__(self, host: str, poll_interval_sec: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("設定")

        self.host_edit = QLineEdit(host)
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(1, 60)
        self.interval_spin.setSuffix(" 秒")
        self.interval_spin.setValue(poll_interval_sec)

        form = QFormLayout()
        form.addRow("IPアドレス:", self.host_edit)
        form.addRow("ポーリング間隔:", self.interval_spin)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self):
        return self.host_edit.text().strip(), self.interval_spin.value()


# ---------------------------------------------------------------------------
# メインウィンドウ
# ---------------------------------------------------------------------------
class MeterWindow(QMainWindow):
    # レンジはリグ・rigctldモデル定義に応じて要調整
    METER_CONFIG = {
        "ALC": {"level_name": "ALC", "min": 0.0, "max": 1.0, "unit": ""},
        "SWR": {"level_name": "SWR", "min": 1.0, "max": 5.0, "unit": ""},
        "Power": {"level_name": "RFPOWER", "min": 0.0, "max": 1.0, "unit": ""},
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

        meters_layout = QHBoxLayout()
        self.meters: dict[str, NeedleMeter] = {}
        for name, cfg in self.METER_CONFIG.items():
            meter = NeedleMeter(name, cfg["min"], cfg["max"], cfg["unit"])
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
        dialog = SettingsDialog(self.client.host, self.timer.interval() // 1000, self)
        if dialog.exec() == QDialog.Accepted:
            host, poll_interval_sec = dialog.values()
            if host:
                self.client.host = host
            self.timer.setInterval(poll_interval_sec * 1000)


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
