"""
generate_ico.py
----------------
assets/icon.png から Windowsビルド用の assets/icon.ico を生成する。
Pillowが必要（アプリ本体のランタイム依存ではなく、ビルド時のみ使用）:
    pip install pillow
    python3 scripts/generate_ico.py
"""

from pathlib import Path

from PIL import Image


def main():
    root = Path(__file__).resolve().parent.parent
    src = root / "assets" / "icon.png"
    dst = root / "assets" / "icon.ico"

    image = Image.open(src)
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    image.save(dst, sizes=sizes)
    print(f"wrote {dst}")


if __name__ == "__main__":
    main()
