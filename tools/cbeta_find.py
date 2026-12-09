"""在 CBETA TEI XML 中搜尋字串，回報卷次與頁欄行（供白話外部註釋查證，D-037）。
用法：python3 -I tools/cbeta_find.py <CBETA xml 檔> <關鍵字> [前後字數，預設 40]
- 資料來源：GitHub cbeta-org/xml-p5（CBETA 官方 XML）；本程式只讀不改。
- 輸出格式：經號, 卷N, p. 頁欄行：…前後文…
- 校勘：取 <lem>、略過 <rdg>、<note>；缺字（<g>）以 CBETA 原檔所附的 Unicode 對應取代，沒有對應者記為 [缺]。"""
import re
import sys
import xml.etree.ElementTree as ET

T = "{http://www.tei-c.org/ns/1.0}"
CB = "{http://www.cbeta.org/ns/1.0}"
SKIP = {T + "note", T + "rdg", CB + "mulu", T + "teiHeader", T + "charDecl", CB + "docNumber"}


def main():
    path, key = sys.argv[1], sys.argv[2]
    width = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    root = ET.parse(path).getroot()
    gmap = {}
    for ch in root.iter(T + "char"):
        cid = ch.get("{http://www.w3.org/XML/1998/namespace}id")
        for m in ch.iter(T + "mapping"):
            if m.get("type") in ("unicode", "normal_unicode") and m.text:
                gmap.setdefault(cid, chr(int(m.text[2:], 16)))
    text, pos = [], []  # pos[i] = (卷, 行號) for text[i]
    state = {"juan": "?", "lb": "?"}

    def walk(el):
        tag = el.tag
        if tag in SKIP:
            return
        if tag == T + "lb" and el.get("ed", "").startswith(("T", "X")) or tag == T + "lb" and not el.get("ed"):
            state["lb"] = el.get("n", "?")
        if tag == T + "milestone" and el.get("unit") == "juan":
            state["juan"] = el.get("n", "?")
        if tag == T + "g":
            ref = (el.get("ref") or "").lstrip("#")
            c = gmap.get(ref, "[缺]")
            text.append(c); pos.extend([(state["juan"], state["lb"])] * len(c))
        elif el.text:
            text.append(el.text); pos.extend([(state["juan"], state["lb"])] * len(el.text))
        if tag != T + "g":
            for child in el:
                walk(child)
                if child.tail:
                    text.append(child.tail); pos.extend([(state["juan"], state["lb"])] * len(child.tail))

    walk(root)
    s = "".join(text)
    no = re.search(r"([TX]\d+n\w+)\.xml", path).group(1)
    hits = 0
    for m in re.finditer(re.escape(key), s):
        juan, lb = pos[m.start()]
        a, b = max(0, m.start() - width), min(len(s), m.end() + width)
        ctx = re.sub(r"\s+", "", s[a:b])
        print(f"{no}, 卷{int(juan) if juan.isdigit() else juan}, p. {lb}：{ctx}")
        hits += 1
    print(f"（共 {hits} 處）")


if __name__ == "__main__":
    main()
