#!/usr/bin/env python3
"""公案內情題庫：xlsx「題庫總表」→ data/inside/inside_wumenguan.json（規格 v1.9 §6B）

只取遊戲需要的欄位：題號、類別、題目、四個選項、正解、知識補充、對應則號。
故事引導、生活化問句、解說、查證欄不放（D-057）。網頁與本程式都不改寫題庫文字。
用法：python3 -I tools/build_inside.py   （需 openpyxl；只在題庫更新時執行）
"""
import json
import re
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "inside" / "無門關_八大知識探索題庫_v1.1.xlsx"
OUT = ROOT / "data" / "inside" / "inside_wumenguan.json"
CATS = [  # 類名、代號、題庫題數（規格 v1.9 §6B）
    ("人物圖鑑", "people", 10), ("動物圖鑑", "animals", 8), ("地點地圖", "places", 8), ("器物百科", "objects", 8),
    ("奇聞故事", "stories", 12), ("禪語詞典", "words", 12), ("人物與傳承", "lineage", 10), ("冷知識挑戰", "trivia", 20),
]
NEED = ["題號", "探索單元", "題目", "選項A", "選項B", "選項C", "選項D", "正確選項", "正確答案", "知識補充", "對應公案"]


def main():
    titles = {c["title"]: c["no"] for c in json.loads((ROOT / "data" / "wumenguan.json").read_text(encoding="utf-8"))["cases"]}
    ws = openpyxl.load_workbook(SRC, data_only=True)["題庫總表"]
    rows = list(ws.iter_rows(values_only=True))
    head = list(rows[0])
    fails = []
    for h in NEED:
        if h not in head:
            fails.append(f"題庫總表缺欄位：{h}")
    if fails:
        print("\n".join(fails)); return 1
    items = [dict(zip(head, r)) for r in rows[1:] if r and r[0]]
    name2code = {n: c for n, c, _ in CATS}
    out, seen = [], set()
    for q in items:
        qid = str(q["題號"]).strip()
        if not re.fullmatch(r"\d\d-\d\d", qid) or qid in seen:
            fails.append(f"{qid}：題號格式不符或重複")
        seen.add(qid)
        cat = name2code.get(q["探索單元"])
        if not cat:
            fails.append(f"{qid}：類別不明 {q['探索單元']}")
        opts = [str(q["選項" + k] or "").strip() for k in "ABCD"]
        ans = str(q["正確選項"] or "").strip()
        text, note = str(q["題目"] or "").strip(), str(q["知識補充"] or "").strip()
        if not text or not note or not all(opts):
            fails.append(f"{qid}：題目、選項或知識補充有空白")
        if len(set(opts)) != 4:
            fails.append(f"{qid}：四個選項有重複")
        if ans not in ("A", "B", "C", "D") or opts["ABCD".index(ans)] != str(q["正確答案"]).strip():
            fails.append(f"{qid}：正解代號與正確答案不符")
        # 題目不用則號，一律寫該則標題或情節（AB12 使用者要求）；題目中出現的標題不得洩漏答案
        if re.search(r"第[\d一二三四五六七八九十百]+則", text):
            fails.append(f"{qid}：題目含則號（應改寫為標題或情節）")
        right = opts["ABCD".index(ans)] if ans in ("A", "B", "C", "D") else ""
        pieces = {right} if len(right) <= 1 else {right[i:i + 2] for i in range(len(right) - 1)}
        for t in titles:
            if t in text and right and (right in t or t in right or any(p in t for p in pieces)):
                fails.append(f"{qid}：題目中的標題「{t}」洩漏答案「{right}」")
        ref = str(q["對應公案"] or "").strip()
        no = int(ref) if ref.isdigit() else titles.get(ref)   # 標題寫法照目錄換算；序文、全書、跨兩則 → 無
        if no is not None and not 1 <= no <= 48:
            fails.append(f"{qid}：對應則號 {no} 不在 1～48")
        item = {"id": qid, "cat": cat, "q": text, "o": opts, "a": "ABCD".index(ans) if ans in "ABCD" and ans else 0, "n": note}
        if no:
            item["no"] = no
        out.append(item)
    if len(out) != 88:
        fails.append(f"題數 {len(out)}，應為 88")
    for n, c, k in CATS:
        got = sum(1 for x in out if x["cat"] == c)
        if got != k:
            fails.append(f"{n}：{got} 題，應為 {k}")
    if fails:
        print("build_inside 失敗："); print("\n".join("  " + f for f in fails)); return 1
    data = {"name": "公案內情", "source": SRC.name, "version": "1.1",
            "cats": [{"name": n, "code": c, "total": k} for n, c, k in CATS], "items": out}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    nolink = [x["id"] for x in out if "no" not in x]
    print(f"build_inside：88 題、8 類通過；有原文連結 {88 - len(nolink)} 題（無連結：{'、'.join(nolink)}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
