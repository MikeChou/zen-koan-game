#!/usr/bin/env python3
"""產生題庫並內嵌到網頁：web/template.html → web/index.html

所有題目文字都是原文子字串（或原文加「□」遮字），每題都在此核對。
用法：python3 -I tools/build_web.py
"""
import base64
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MASK = "□"


def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def bigrams(title):
    return {title[i:i + 2] for i in range(len(title) - 1)}


def sentences(text):
    return [m.group(0) for m in re.finditer(r"[^。？！]+[。？！]」?", text)]


OPEN, CLOSE = "「『", "」』"
PAIR = {"」": "「", "』": "『"}


def balanced(text):
    st = []
    for ch in text:
        if ch in OPEN:
            st.append(ch)
        elif ch in CLOSE:
            if not st or st[-1] != PAIR[ch]:
                return False
            st.pop()
    return not st


def trim_quotes(text):
    """去掉句子頭尾落單的引號（只刪字、不加字，結果仍是原文子字串）。"""
    while text and text[0] in CLOSE:
        text = text[1:]
    while text and text[-1] in CLOSE and not balanced(text):
        text = text[:-1]
    # 仍有落單的開引號：取最後一個落單開引號之後的文字
    st = []
    for i, ch in enumerate(text):
        if ch in OPEN:
            st.append(i)
        elif ch in CLOSE and st:
            st.pop()
    if st:
        text = text[st[-1] + 1:]
    return text


WHO_LIMIT = 80  # 「禪師是誰」題目長度上限（D-030）


def who_prefix(case):
    """取本則開頭到某個句末（。？！及其後的收引號）為止、引號成對的前段：
    取不超過 WHO_LIMIT 的最長者；都超過則取最短者。回傳（前段, 是否截斷）。只截不改，前段為原文開頭子字串。"""
    ends = []
    for m in re.finditer(r"[。？！][」』]*", case):
        e = m.end()
        if balanced(case[:e]):
            ends.append(e)
    if not ends or ends[-1] != len(case):
        ends.append(len(case))
    ok = [e for e in ends if e <= WHO_LIMIT]
    e = max(ok) if ok else min(ends)
    return case[:e], e < len(case)


def mask_all(text, words):
    """把每個標題字樣出現處的所有字位都遮住。以字位標記，結果與集合順序無關（G4 修正重建不固定）。"""
    hide = [False] * len(text)
    for w in words:
        for m in re.finditer(re.escape(w), text):
            for i in range(m.start(), m.end()):
                hide[i] = True
    return "".join(MASK if h else ch for ch, h in zip(text, hide))


def unmask_ok(masked, original):
    """遮字後的文字，除「□」位置外必須與原文逐字相同。"""
    return len(masked) == len(original) and all(
        a == b or a == MASK for a, b in zip(masked, original))


def main():
    cases = load("wumenguan.json")
    masters = {m["no"]: m for m in load("masters_wumenguan.json")["items"]}
    aliases = load("aliases_wumenguan.json")
    checks, fails = 0, []

    def check(ok, msg):
        nonlocal checks
        checks += 1
        if not ok:
            fails.append(msg)

    locate, who, verse = [], [], []
    for c in cases["cases"]:
        no, title, case = c["no"], c["title"], c["case"]
        bg = bigrams(title)
        # 公案定位：本則中不含標題字樣的句子（D-008）；沒有時改用本則遮標題字（D-014，待確認）
        good = [t for t in (trim_quotes(x) for x in sentences(case))
                if 8 <= len(t) <= 45 and balanced(t) and not any(b in t for b in bg)]
        # 去重：同一則中，被另一句完整包含的句子不再出題
        good = list(dict.fromkeys(good))
        good = [t for t in good if not any(t != u and t in u for u in good)]
        if good:
            for s in good:
                check(s in case, f"定位{no}：句子不在本則中")
                check(balanced(s), f"定位{no}：引號不成對")
                locate.append({"no": no, "text": s, "masked": False})
        else:
            m = mask_all(case, bg)
            check(unmask_ok(m, case), f"定位{no}：遮字後與原文不符")
            check(not any(b in m for b in bg), f"定位{no}：仍含標題字樣")
            check(balanced(m), f"定位{no}：引號不成對")
            locate.append({"no": no, "text": m, "masked": True})
        # 禪師是誰：遮住開頭人物名（D-012）
        ms = masters[no]
        name = ms["name"]
        check(case.startswith(name), f"禪師{no}：名字不在本則開頭")
        head, cut = who_prefix(case)
        check(case.startswith(head) and len(head) > len(name), f"禪師{no}：截取前段不是原文開頭")
        q = MASK * len(name) + head[len(name):]
        check(unmask_ok(q, head), f"禪師{no}：遮字後與原文不符")
        check(balanced(q), f"禪師{no}：引號不成對")
        who.append({"no": no, "text": q, "answer": name, "cut": cut})
        # 頌與本則配對
        check(bool(c["verse"]), f"頌{no}：缺頌")
        check(balanced(c["verse"]), f"頌{no}：引號不成對")
        verse.append({"no": no, "text": c["verse"]})

    check(len({q["no"] for q in locate}) == 48, "公案定位未涵蓋 48 則")
    check(len(who) == 48 and len(verse) == 48, "禪師或頌題數不是 48")
    # 所有題目不超過 WHO_LIMIT 字（使用者要求，G8）
    for g, qs in (("定位", locate), ("禪師", who), ("頌", verse)):
        for q in qs:
            check(len(q["text"]) <= WHO_LIMIT, f"{g}{q['no']}：題目 {len(q['text'])} 字，超過 {WHO_LIMIT}")

    src = (ROOT / "data" / "source" / "T48n2005.xml").read_text(encoding="utf-8")
    header = {
        "title": re.search(r'<title level="m" xml:lang="zh-Hant">([^<]+)', src).group(1),
        "distributor": re.search(r"<distributor>\s*<name>([^<]+)", src).group(1),
        "availability": re.search(r"<availability>\s*<p>([^<]+)", src).group(1),
        "date": re.search(r"</availability>\s*<date>([^<]+)", src).group(1),
    }
    payload = {
        "book": "無門關",
        "source": cases["source"],
        "header": header,
        "cases": [{k: c[k] for k in ("no", "title", "case", "comment", "verse")} for c in cases["cases"]],
        "aliases": [g["names"] for g in aliases["groups"]],
        "games": {"locate": locate, "who": who, "verse": verse},
    }
    rare = json.loads((ROOT / "web" / "fonts" / "rare.json").read_text(encoding="utf-8"))
    used = {ch for c in cases["cases"] for k in ("title", "case", "comment", "verse") for ch in c[k] if ord(ch) > 0xFFFF}
    covered = set("".join(f["chars"] for f in rare["files"]))
    check(used <= covered, f"罕見字字型缺字：{sorted(used - covered)}")
    css = "".join(
        "@font-face{font-family:%s;src:url(data:font/woff2;base64,%s) format('woff2');unicode-range:%s;font-display:swap}\n"
        % (rare["family"], base64.b64encode((ROOT / "web" / "fonts" / f["file"]).read_bytes()).decode(), f["unicode_range"])
        for f in rare["files"])
    payload["rareChars"] = "、".join(sorted(covered))
    tpl = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
    check(tpl.count("/*__FONTS__*/") == 1, "模板中字型標記不是剛好一個")
    tpl = tpl.replace("/*__FONTS__*/", css)
    marker = "/*__DATA__*/null"
    check(tpl.count(marker) == 1, "模板中資料標記不是剛好一個")
    out = tpl.replace(marker, json.dumps(payload, ensure_ascii=False))
    (ROOT / "web" / "index.html").write_text(out, encoding="utf-8")
    # PWA（D-033）：Service Worker 版本＝網頁、manifest、圖示、背景圖的雜湊；內容改變時已安裝的 App 會更新
    import hashlib
    imgs = sorted(str(x.relative_to(ROOT / "web")) for x in (ROOT / "web" / "img").glob("*.webp"))
    icons = sorted(str(x.relative_to(ROOT / "web")) for x in (ROOT / "web" / "icons").glob("*.png"))
    hsh = hashlib.sha256(out.encode("utf-8"))
    for f in ["manifest.webmanifest", *icons, *imgs]:
        hsh.update((ROOT / "web" / f).read_bytes())
    for f in imgs:
        check(f'"{f}"' in out, f"背景圖 {f} 未被網頁使用")
    check(len(icons) == 4, f"圖示應有 4 個，實際 {len(icons)}")
    sw = (ROOT / "web" / "sw.template.js").read_text(encoding="utf-8")
    sw = sw.replace("__VERSION__", hsh.hexdigest()[:12]).replace("__IMAGES__", ", ".join(f'"./{f}"' for f in imgs))
    (ROOT / "web" / "sw.js").write_text(sw, encoding="utf-8")

    print(f"build_web: {checks - len(fails)}/{checks} 通過；"
          f"定位 {len(locate)} 題（遮字 {sum(q['masked'] for q in locate)}）、禪師 {len(who)}、頌 {len(verse)}")
    for f in fails:
        print("  失敗：", f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
