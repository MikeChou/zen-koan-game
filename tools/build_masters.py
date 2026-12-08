#!/usr/bin/env python3
"""「禪師是誰」資料：取每則本則開頭第一位出現的人物（D-012 規則）。

人物名稱一律是本則原文開頭的字串，程式取出，不憑記憶填寫。
用法：python3 -I tools/build_masters.py data/wumenguan.json data/masters_wumenguan.json
"""
import json
import re
import sys

TITLES = "和尚|禪師|國師|大師|尊者|上座|首座"
# 開頭人物名之後常見的接續字（依原文觀察）
FOLLOW = "因|曰|云|問|昔|一日|到|三喚|面壁|拈|設|每日|夢|始|示眾"
PAT = re.compile(r"^(.{1,6}?)(?:(%s)|(?=%s))" % (TITLES, FOLLOW))


def main(src, dst):
    data = json.load(open(src, encoding="utf-8"))
    out, fail = [], []
    for c in data["cases"]:
        m = PAT.match(c["case"])
        if not m:
            fail.append(c["no"])
            continue
        name = m.group(1)
        as_written = m.group(0) if m.group(2) else name
        out.append({"no": c["no"], "title": c["title"], "name": name,
                    "as_written": as_written})
    json.dump({"rule": "本則開頭第一位出現的人物（D-012）", "source": data["source"],
               "items": out}, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("masters:", len(out), "fail:", fail)
    return 0 if not fail and len(out) == 48 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
