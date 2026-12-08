"""故宮 Open Data 圖 → 網頁背景用 WebP（web/img/bg-*.webp）。
用法：python3 -I tools/build_art.py <原圖資料夾>
原圖由使用者自故宮下載（G4 上傳），太大不放入 repo；去裱邊框與出處記錄於下方 ART，網頁出處文字見 template.html 的 ART。
v0.9（D-029）：整幅畫（只去裱邊、色卡與標籤）作為首頁與結果頁的淡化全頁背景。"""
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
LONG = 1800  # 長邊像素（吳徵另用 1400）
ART = {
    # 輸出檔名: (原圖檔名, 去裱邊框〔原圖像素〕)
    "bg-ding":  ("ding.png",    (30, 40, 1900, 3076)),    # 明 丁雲鵬 畫達摩 軸
    "bg-yao":   ("yao.png",     (20, 20, 2120, 2785)),    # 清 姚文瀚 畫達摩像 軸
    "bg-wu":    ("wuzheng.png", (617, 343, 2200, 1911)),  # 民國 吳徵 松蔭達摩 單片
    "bg-qidu":  ("qidu.png",    (245, 322, 2577, 1732)),  # 明 唐寅 畫山水人物 冊 山間騎犢
    "bg-guiyu": ("guiyu.png",   (251, 317, 2585, 1729)),  # 明 唐寅 畫山水人物 冊 簑笠歸漁
}

def main():
    src = Path(sys.argv[1])
    out = ROOT / "web" / "img"
    out.mkdir(exist_ok=True)
    for name, (f, frame) in ART.items():
        im = Image.open(src / f).convert("RGB").crop(frame)
        s = (1400 if name == "bg-wu" else LONG) / max(im.size)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        p = out / f"{name}.webp"
        # 吳徵松針筆觸細密，同品質檔案過大；背景會淡化，降低品質不影響觀感
        im.save(p, "WEBP", quality=55 if name == "bg-wu" else 74, method=6)
        print(f"{p.name}: {im.size[0]}x{im.size[1]}, {p.stat().st_size // 1024} KB")

if __name__ == "__main__":
    main()
