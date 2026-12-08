#!/usr/bin/env python3
"""罕見字字型：從花園明朝（HanaMinB）取出原文用到、一般裝置常缺的 BMP 外漢字，做成極小字型。

來源：npm 套件 @vp-tw/cjk-web-fonts-hanamin（HanaMin 字型，Hanazono Font License／OFL-1.1 雙授權）。
為避免使用保留字型名稱，輸出字族名改為 ZKRare。
用法：python3 -I tools/build_rare_font.py <HanaMin dist 資料夾（內含 HanaMinA、HanaMinB）>
輸出：web/fonts/rare-*.woff2、web/fonts/rare.json
"""
import glob
import json
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent


def main(src_dir):
    data = json.loads((ROOT / "data" / "wumenguan.json").read_text(encoding="utf-8"))
    text = "".join(c[k] for c in data["cases"] for k in ("title", "case", "comment", "verse"))
    need = sorted({ord(ch) for ch in text if ord(ch) > 0xFFFF})
    out_dir = ROOT / "web" / "fonts"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("rare-*.woff2"):
        old.unlink()
    found, files = set(), []
    for f in sorted(glob.glob(str(Path(src_dir) / "HanaMin*" / "*.woff2"))):
        hit = sorted(set(need) & set(TTFont(f).getBestCmap()))
        if not hit:
            continue
        name = f"rare-{len(files) + 1}.woff2"
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.name_IDs = []
        opts.layout_features = []
        font = subset.load_font(f, opts)
        sub = subset.Subsetter(opts)
        sub.populate(unicodes=hit)
        sub.subset(font)
        font["name"].names = []
        font["name"].setName("ZKRare", 1, 3, 1, 0x409)
        font["name"].setName("Regular", 2, 3, 1, 0x409)
        subset.save_font(font, str(out_dir / name), opts)
        files.append({"file": name, "chars": "".join(chr(u) for u in hit),
                      "unicode_range": ",".join(f"U+{u:X}" for u in hit)})
        found |= set(hit)
    missing = [chr(u) for u in need if u not in found]
    meta = {"family": "ZKRare", "source": "HanaMinA／HanaMinB（@vp-tw/cjk-web-fonts-hanamin 0.0.1）",
            "license": "Hanazono Font License / SIL OFL-1.1", "files": files, "missing": missing}
    (out_dir / "rare.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"rare font: 需要 {len(need)} 字，取得 {len(found)} 字，缺 {missing}；"
          f"{sum((out_dir / x['file']).stat().st_size for x in files)} bytes")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
