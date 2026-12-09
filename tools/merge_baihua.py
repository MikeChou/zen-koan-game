"""把各批白話稿合併成全書一份（第1～48則），供終校文件與日後放進遊戲使用。
用法：python3 -I tools/merge_baihua.py 輸出.json [稿件1.json 稿件2.json ...]
- 未指定稿件時，讀 data/baihua/drafts_pilot.json、drafts_batch1.json～drafts_batch5.json。
- 檢查：48 則齊全、不重複；每則記下來源批次與稿本版本（_source）。
- 輸出格式與各批稿件相同（cases、notes、hints），可直接交給 build_baihua_doc.py 建置與檢查。"""
import json
import sys
from pathlib import Path

DEFAULT = ["drafts_pilot.json"] + [f"drafts_batch{i}.json" for i in range(1, 6)]


def main():
    out = Path(sys.argv[1])
    srcs = [Path(p) for p in sys.argv[2:]] or [Path("data/baihua") / n for n in DEFAULT]
    cases, source = {}, {}
    for p in srcs:
        d = json.loads(p.read_text(encoding="utf-8"))
        for no, c in d["cases"].items():
            if no in cases:
                sys.exit(f"merge_baihua: 第{no}則重複（{source[no]}、{p.name}）")
            cases[no] = c
            source[no] = f"{p.name}（{d.get('version', '?')}）"
    missing = sorted(set(range(1, 49)) - {int(k) for k in cases})
    if missing or len(cases) != 48:
        sys.exit(f"merge_baihua: 則數不符，缺 {missing}")
    merged = {
        "_說明": "白話解說全書合併稿（tools/merge_baihua.py 產生，請勿手改；修改請改各批稿件後重新合併）。",
        "version": "final-1",
        "author": "Claude（Anthropic）",
        "date": "2026-12-09",
        "title_kind": "全書終校稿",
        "selfcheck": True,
        "_source": {k: source[k] for k in sorted(source, key=int)},
        "cases": {k: cases[k] for k in sorted(cases, key=int)},
    }
    out.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"merge_baihua: 48 則 → {out}")


if __name__ == "__main__":
    main()
