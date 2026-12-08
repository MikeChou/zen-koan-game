"""故宮 Open Data 圖 → 網頁用 WebP（web/img/）。
用法：python3 -I tools/build_art.py <原圖資料夾>
原圖由使用者自故宮下載（G4 上傳），太大不放入 repo；裁切框與出處記錄於下方 ART，網頁出處文字見 template.html 的 ART。
裁切框以原圖像素為準：先去除裱邊、色卡與標籤，再裁成 16:10 供網頁使用。"""
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
W = 1200
ART = {
    # 輸出檔名: (原圖檔名, 去裱邊框, 16:10 裁切框〔相對於去裱邊後〕或 None)
    "ding-damo":   ("ding.png",    (30, 40, 1900, 3076),  (0, 480, 1870, 1649)),     # 明 丁雲鵬 畫達摩 軸
    "yao-damo":    ("yao.png",     (20, 20, 2120, 2785),  (0, 560, 2100, 1872)),     # 清 姚文瀚 畫達摩像 軸
    "wu-songyin":  ("wuzheng.png", (617, 343, 2200, 1911), (0, 557, 1583, 1546)),    # 民國 吳徵 松蔭達摩 單片
    "tang-qidu":   ("qidu.png",    (245, 322, 2577, 1732), None),                    # 明 唐寅 畫山水人物 冊 山間騎犢
    "tang-guiyu":  ("guiyu.png",   (251, 317, 2585, 1729), None),                    # 明 唐寅 畫山水人物 冊 簑笠歸漁
}

def main():
    src = Path(sys.argv[1])
    out = ROOT / "web" / "img"
    out.mkdir(exist_ok=True)
    for name, (f, frame, crop) in ART.items():
        im = Image.open(src / f).convert("RGB").crop(frame)
        if crop:
            im = im.crop(crop)
        r = im.width / im.height
        assert 1.5 <= r <= 1.7, (name, r)
        im = im.resize((W, round(W / r)), Image.LANCZOS)
        p = out / f"{name}.webp"
        im.save(p, "WEBP", quality=78, method=6)
        print(f"{p.name}: {im.size[0]}x{im.size[1]}, {p.stat().st_size // 1024} KB")

if __name__ == "__main__":
    main()
