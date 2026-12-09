"""修訂核對清單產生器：比對同一批白話稿的兩個版本，列出所有改過的句段、註釋、提示。
用法：python3 -I tools/build_recheck.py 舊版.json 新版.json [舊版2.json 新版2.json ...] 輸出.md
清單由程式比對產生，不靠人工摘錄，確保修改處不漏列。"""
import json
import sys
from pathlib import Path

PART = {"case": "本", "comment": "曰", "verse": "頌"}


def cell(s):
    return s.replace("|", "｜").replace("\n", " ")


def note_txt(n):
    return f"【{n['term']}】{n['note']}（{n['basis']}）"


def diff(old, new):
    rows = []
    for no in sorted(new["cases"], key=int):
        o, n = old["cases"][no], new["cases"][no]
        for key, short in PART.items():
            for i, (a, b) in enumerate(zip(o[key], n[key]), 1):
                if a != b:
                    rows.append((f"{no}-{short}-{i}", a, b))
        on, nn = o["notes"], n["notes"]
        for i in range(max(len(on), len(nn))):
            a = note_txt(on[i]) if i < len(on) else "（無，新增）"
            b = note_txt(nn[i]) if i < len(nn) else "（刪除）"
            if a != b:
                rows.append((f"{no} 註 {i + 1}", a, b))
        for i in range(max(len(o["hints"]), len(n["hints"]))):
            a = o["hints"][i] if i < len(o["hints"]) else "（無，新增）"
            b = n["hints"][i] if i < len(n["hints"]) else "（刪除）"
            if a != b:
                rows.append((f"{no} 提示 {i + 1}", a, b))
    return rows


def main():
    *pairs, out = sys.argv[1:]
    md, total = [], 0
    for op, np_ in zip(pairs[::2], pairs[1::2]):
        old = json.loads(Path(op).read_text(encoding="utf-8"))
        new = json.loads(Path(np_).read_text(encoding="utf-8"))
        rows = diff(old, new)
        total += len(rows)
        md.append(f"#### {old['version']} → {new['version']}（{len(rows)} 處）")
        md.append("")
        md.append("| 位置 | 修訂前 | 修訂後 |")
        md.append("|---|---|---|")
        for pos, a, b in rows:
            md.append(f"| {pos} | {cell(a)} | {cell(b)} |")
        md.append("")
    Path(out).write_text("\n".join(md), encoding="utf-8")
    print(f"build_recheck: {total} 處 → {out}")


if __name__ == "__main__":
    main()
