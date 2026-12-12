#!/usr/bin/env python3
"""公案圖（規格 v2.0，D-068～D-074）：ChatGPT 原圖 → 網頁用 WebP。
用法：python3 -I tools/build_case_art.py <原圖資料夾>
  原圖資料夾內為 001.png～048.png（或 case-01.png～case-48.png），1536×1024（3:2）或 4:3。
  原圖每張約 3MB，不放入 repo（同 tools/build_art.py 的故宮原圖）；data/case_art/case_art.json 以 src_md5 鎖定每張原圖。
處理：
  1. 置中裁成 4:3（高 1024 → 寬 1365）
  2. 色調統一（禪Q83＝A）：平均飽和度高於 SAT_TARGET 的圖，把飽和度等比例降到 SAT_TARGET；低於者不動。不改內容
  3. 輸出 web/case_art/case-NN-s.webp（640×480，卡片）、case-NN-l.webp（1200×900，放大）
核對（任一不符即失敗、不寫檔）：48 張齊全不重複；原圖 MD5 與清單一致；原圖比例 3:2 或 4:3；裁後寬 ≥1200；
  清單每張有替代文字（≤80 字、不含則號以外的提示用語）、工具、日期。輸出固定（D-027）。"""
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "case_art"
SIZES = {"s": (640, 480), "l": (1200, 900)}
QUALITY = 80
SAT_TARGET = 72.0   # 第一輪 36 張平均飽和度多在 60～80；第二、三輪偏橘者約 85～104


def find_src(folder, no):
    for name in (f"{no:03d}.png", f"case-{no:02d}.png"):
        p = folder / name
        if p.exists():
            return p
    return None


def crop43(im):
    w, h = im.size
    tw = round(h * 4 / 3)
    if tw <= w:
        x = (w - tw) // 2
        return im.crop((x, 0, x + tw, h))
    th = round(w * 3 / 4)
    y = (h - th) // 2
    return im.crop((0, y, w, y + th))


def tone(im):
    """平均飽和度超過 SAT_TARGET 時等比例降低飽和度；回傳（新圖, 原平均, 新平均）。"""
    hsv = np.asarray(im.convert("HSV")).astype(np.float64)
    mean = hsv[..., 1].mean()
    if mean <= SAT_TARGET:
        return im, mean, mean
    hsv[..., 1] *= SAT_TARGET / mean
    out = Image.fromarray(np.clip(np.rint(hsv), 0, 255).astype(np.uint8), "HSV").convert("RGB")
    return out, mean, np.asarray(out.convert("HSV"))[..., 1].mean()


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    src = Path(sys.argv[1])
    man = json.loads((ROOT / "data" / "case_art" / "case_art.json").read_text(encoding="utf-8"))
    fails, checks = [], 0

    def check(ok, msg):
        nonlocal checks
        checks += 1
        if not ok:
            fails.append(msg)

    items = man["items"]
    check([x["no"] for x in items] == list(range(1, 49)), "清單不是第 1～48 則依序各一筆")
    check(bool(man.get("tool")) and bool(man.get("date")) and man.get("label") == "AI 示意圖", "清單缺工具、日期或標示")
    work = []
    for x in items:
        no = x["no"]
        alt = x.get("alt", "")
        check(bool(alt.strip()) and len(alt) <= 80, f"第{no}則：替代文字空白或超過 80 字")
        check(not re.search(r"(圖片|示意圖|插圖|畫面中)", alt), f"第{no}則：替代文字不必寫「圖片」之類的字")
        p = find_src(src, no)
        check(p is not None, f"第{no}則：找不到原圖")
        if p is None:
            continue
        data = p.read_bytes()
        check(hashlib.md5(data).hexdigest() == x["src_md5"], f"第{no}則：原圖 MD5 與清單不符（{p.name}）")
        im = Image.open(p).convert("RGB")
        w, h = im.size
        check(abs(w / h - 1.5) < 0.01 or abs(w / h - 4 / 3) < 0.01, f"第{no}則：原圖比例 {w}×{h} 不是 3:2 或 4:3")
        c = crop43(im)
        check(c.width >= 1200, f"第{no}則：裁後寬 {c.width} < 1200")
        work.append((no, c))
    md5s = [x["src_md5"] for x in items]
    check(len(set(md5s)) == 48, "清單中有重複的原圖")
    if fails:
        print(f"build_case_art: {checks - len(fails)}/{checks} 通過")
        for f in fails:
            print("  失敗：", f)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    total = {"s": 0, "l": 0}
    for no, c in work:
        t, before, after = tone(c)
        for k, size in SIZES.items():
            p = OUT / f"case-{no:02d}-{k}.webp"
            t.resize(size, Image.LANCZOS).save(p, "WEBP", quality=QUALITY, method=6)
            total[k] += p.stat().st_size
        note = f"飽和度 {before:.0f}→{after:.0f}" if after < before else f"飽和度 {before:.0f}（不調）"
        print(f"case-{no:02d}: 裁切 {c.width}×{c.height}；{note}")
    stale = [p.name for p in OUT.glob("*.webp") if not re.fullmatch(r"case-(0[1-9]|[1-3]\d|4[0-8])-[sl]\.webp", p.name)]
    check(not stale, f"web/case_art/ 有多餘檔案：{stale}")
    print(f"build_case_art: {checks - len(fails)}/{checks} 通過；卡片圖合計 {total['s'] // 1024} KB、"
          f"大圖合計 {total['l'] // 1024} KB")
    for f in fails:
        print("  失敗：", f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
