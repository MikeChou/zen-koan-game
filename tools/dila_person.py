"""在 DILA 人名規範資料庫（開放資料 XML）中查人名，供白話外部註釋查證（D-037）。
用法：python3 -I tools/dila_person.py <Buddhist_Studies_Person_Authority.xml> <名稱> [名稱2 ...]
- 資料來源：GitHub DILA-edu/Authority-Databases（authority_person/Buddhist_Studies_Person_Authority.xml）。
- 名稱完全符合任一 persName（主名或別名）即列出：編號、主名、別名、生卒、朝代、宗派、簡介前 120 字、師承。
- 網址格式：https://authority.dila.edu.tw/person/?fromInner=<編號>"""
import re
import sys
import xml.etree.ElementTree as ET

T = "{http://www.tei-c.org/ns/1.0}"
XID = "{http://www.w3.org/XML/1998/namespace}id"


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def main():
    path, names = sys.argv[1], set(sys.argv[2:])
    for _, el in ET.iterparse(path):
        if el.tag != T + "person":
            continue
        pn = [clean(p.text) for p in el.findall(T + "persName")]
        hit = names & set(pn)
        if hit:
            pid = el.get(XID)
            b = el.find(T + "birth"); d = el.find(T + "death")
            get = lambda typ: clean("".join(n.itertext())) if (n := el.find(f"{T}note[@type='{typ}']")) is not None else ""
            rel = [f"{r.get('type')}:{r.get('n')}({r.get('active')})" for r in el.iter(T + "relation")]
            print(f"== {pid}（查詢：{'、'.join(hit)}）https://authority.dila.edu.tw/person/?fromInner={pid}")
            print(f"  名：{' / '.join(pn)}")
            print(f"  生：{clean(b.text) if b is not None else ''}　卒：{clean(d.text) if d is not None else ''}　{get('birthDeathDateQuote')}")
            print(f"  朝代：{get('dynasty')}　宗派：{get('sect')}")
            print(f"  簡介：{get('concise')[:160]}")
            print(f"  關係：{'；'.join(rel[:12])}")
        el.clear()


if __name__ == "__main__":
    main()
