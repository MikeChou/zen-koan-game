#!/usr/bin/env python3
"""核對腳本：原文資料與「禪師是誰」資料都必須可由原文直接驗證。

用法：python3 -I tools/verify.py data/wumenguan.json data/masters_wumenguan.json
"""
import json
import sys


def main(cases_path, masters_path):
    cases = json.load(open(cases_path, encoding="utf-8"))
    masters = json.load(open(masters_path, encoding="utf-8"))
    checks, fails = 0, []

    def check(ok, msg):
        nonlocal checks
        checks += 1
        if not ok:
            fails.append(msg)

    check(cases["count"] == 48 and len(cases["cases"]) == 48, "公案數不是 48")
    titles = [c["title"] for c in cases["cases"]]
    check(len(set(titles)) == 48, "標題有重複")
    for c in cases["cases"]:
        for part in ("case", "comment", "verse"):
            check(bool(c[part]), f"第{c['no']}則缺 {part}")
        check(c["comment"].startswith("無門曰"), f"第{c['no']}則無門曰位置不對")
        check(not c["verse"].startswith("頌曰"), f"第{c['no']}則頌含「頌曰」標記")
    by_no = {c["no"]: c for c in cases["cases"]}
    check(len(masters["items"]) == 48, "禪師資料不是 48 筆")
    for m in masters["items"]:
        c = by_no[m["no"]]
        check(m["title"] == c["title"], f"第{m['no']}則標題不符")
        check(c["case"].startswith(m["as_written"]), f"第{m['no']}則禪師名不在本則開頭")
    print(f"verify: {checks - len(fails)}/{checks} 通過")
    for f in fails:
        print("  失敗：", f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
