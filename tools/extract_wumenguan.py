#!/usr/bin/env python3
"""從 CBETA T48n2005（無門關）TEI XML 取出 48 則公案的原文。

原則：公案文字只能由本程式從原文檔取出，不得憑記憶撰寫。
用法：python3 -I tools/extract_wumenguan.py <T48n2005.xml> <輸出.json>
"""
import json
import re
import sys
import xml.etree.ElementTree as ET

NS = {"tei": "http://www.tei-c.org/ns/1.0", "cb": "http://www.cbeta.org/ns/1.0"}
T = "{%s}" % NS["tei"]
CB = "{%s}" % NS["cb"]
SKIP = {T + "note", T + "rdg", CB + "mulu", T + "head", T + "teiHeader"}


def text_of(el):
    """取元素文字：保留 lem（校勘後文字），略過 rdg、note、目錄標記。"""
    out = []

    def walk(e):
        if e.tag in SKIP:
            if e.tail:
                out.append(e.tail)
            return
        if e.tag == T + "caesura":
            out.append("")
        if e.text:
            out.append(e.text)
        for c in e:
            walk(c)
        if e.tail:
            out.append(e.tail)

    if el.text:
        out.append(el.text)
    for c in el:
        walk(c)
    return re.sub(r"\s+", "", "".join(out))


def main(src, dst):
    root = ET.parse(src).getroot()
    body = root.find(".//tei:body", NS)
    cases = []
    for div in body.iter(CB + "div"):
        mulu = div.find("cb:mulu", NS)
        if mulu is None or mulu.get("type") != "其他" or div.get("type") != "other":
            continue
        title = (mulu.text or "").strip()
        if title in ("目錄", "禪箴", "黃龍三關", "第四十九則語"):
            continue
        blocks = [b for b in div if b.tag in (T + "p", T + "lg")]
        parts = {"case": [], "comment": [], "verse": []}
        state = "case"
        for b in blocks:
            t = text_of(b)
            if not t:
                continue
            if t.startswith("無門曰"):
                state = "comment"
            elif t.startswith("頌曰"):
                state = "verse"
                t = t[len("頌曰："):] if t.startswith("頌曰：") else t[2:]
                if not t:
                    continue
            elif state == "verse" and b.tag == T + "p":
                state = "after"  # 頌之後的段落（第48則後附無門後序），不屬本則
            if state == "after":
                continue
            parts[state].append(t)
        first_lb = div.find(".//tei:lb", NS)
        cases.append({
            "no": len(cases) + 1,
            "title": title,
            "case": "".join(parts["case"]),
            "comment": "".join(parts["comment"]),
            "verse": "".join(parts["verse"]),
            "source_line": "T48n2005_p" + (first_lb.get("n") if first_lb is not None else "?"),
        })
    data = {
        "source": "CBETA T48n2005《無門關》（大正新脩大藏經）",
        "source_file": src.split("/")[-1],
        "licence": "Available for non-commercial use when distributed with this header intact.（CBETA）",
        "count": len(cases),
        "cases": cases,
    }
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("cases:", len(cases))
    return 0 if len(cases) == 48 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
