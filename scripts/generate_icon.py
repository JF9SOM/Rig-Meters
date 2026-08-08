"""
generate_icon.py
-----------------
アプリアイコン (assets/icon.png, 1024x1024) を生成する。
実行時の依存を増やさないため、既存の依存である PySide6 の QPainter だけで描画する。

使い方:
    source venv/bin/activate
    python3 scripts/generate_icon.py
"""

import math
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPainter, QPen, QColor, QImage, QLinearGradient
from PySide6.QtWidgets import QApplication


def draw_icon(size: int) -> QImage:
    image = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)

    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)

    margin = size * 0.06
    rect = QRectF(margin, margin, size - margin * 2, size - margin * 2)
    corner = size * 0.18

    # 背景（角丸パネル）
    bg = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    bg.setColorAt(0.0, QColor(58, 62, 68))
    bg.setColorAt(1.0, QColor(30, 32, 36))
    painter.setPen(Qt.NoPen)
    painter.setBrush(bg)
    painter.drawRoundedRect(rect, corner, corner)

    cx, cy = size / 2, size * 0.58
    radius = size * 0.30

    start_angle = 210
    sweep_angle = -240

    # 目盛りアーク
    pen = QPen(QColor(220, 220, 220), size * 0.045)
    pen.setCapStyle(Qt.RoundCap)
    painter.setPen(pen)
    painter.drawArc(
        QRectF(cx - radius, cy - radius, radius * 2, radius * 2),
        start_angle * 16, sweep_angle * 16,
    )

    # 針（8割くらいの位置）
    ratio = 0.72
    needle_angle_deg = start_angle + sweep_angle * ratio
    needle_angle_rad = math.radians(needle_angle_deg)
    needle_len = radius * 0.85
    nx = cx + needle_len * math.cos(needle_angle_rad)
    ny = cy - needle_len * math.sin(needle_angle_rad)

    needle_pen = QPen(QColor(224, 64, 48), size * 0.028)
    needle_pen.setCapStyle(Qt.RoundCap)
    painter.setPen(needle_pen)
    painter.drawLine(QPointF(cx, cy), QPointF(nx, ny))

    # 中心軸
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(235, 235, 235))
    painter.drawEllipse(QPointF(cx, cy), size * 0.02, size * 0.02)

    painter.end()
    return image


def main():
    app = QApplication(sys.argv)
    out_path = Path(__file__).resolve().parent.parent / "assets" / "icon.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    image = draw_icon(1024)
    image.save(str(out_path), "PNG")
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
