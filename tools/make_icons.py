"""產生 PWA 圖示：取自 明丁雲鵬畫達摩　軸（國立故宮博物院 CC BY 4.0）的達摩頭像局部（Q19，D-033）。
用法：python3 -I tools/make_icons.py <原圖資料夾>   （原圖檔名 ding.png，同 tools/build_art.py）
→ web/icons/icon-192.png、icon-512.png（圓角）、maskable-512.png（滿版，頭像落在安全區內）、apple-touch-icon.png"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "icons"
CX, CY = 1065, 800          # 頭像中心（原圖像素）

def square(im, half):
    return im.crop((CX - half, CY - half, CX + half, CY + half))

def rounded(im, size):
    im = im.resize((size, size), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size * 4 - 1, size * 4 - 1], radius=int(size * 4 * 0.22), fill=255)
    im.putalpha(m.resize((size, size), Image.LANCZOS))
    return im

def main():
    src = Image.open(Path(sys.argv[1]) / "ding.png").convert("RGB")
    OUT.mkdir(parents=True, exist_ok=True)
    tight, loose = square(src, 260), square(src, 360)
    rounded(tight, 192).save(OUT / "icon-192.png", optimize=True)
    rounded(tight, 512).save(OUT / "icon-512.png", optimize=True)
    loose.resize((512, 512), Image.LANCZOS).save(OUT / "maskable-512.png", optimize=True)
    square(src, 300).resize((180, 180), Image.LANCZOS).save(OUT / "apple-touch-icon.png", optimize=True)
    # 縮小檔案：調色盤 256 色（保留透明），照片類圖示肉眼差異極小
    for f in OUT.glob("*.png"):
        im = Image.open(f)
        q = im.quantize(256, method=Image.Quantize.FASTOCTREE) if im.mode == "RGBA" else im.quantize(256)
        q.save(f, optimize=True)
    for f in sorted(OUT.glob("*.png")):
        print(f.name, Image.open(f).size, f.stat().st_size // 1024, "KB")

if __name__ == "__main__":
    main()
