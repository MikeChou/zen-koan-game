"""白話解說審查文件產生器（D-034）
用法：python3 -I tools/build_baihua_doc.py data/baihua/drafts_pilot.json docs/baihua/<輸出>.md
- 原文一律由程式從 data/wumenguan.json 取出（D-004），白話稿來自 drafts JSON；兩者逐段對齊。
- 檢查：句段數一致；每條註釋的詞語是該則原文中的字串；依據只能是 原文／外部／解讀；
  讀法提示中的「」引語若不在原文中，列為「非原文引語」供人工確認（不視為錯誤）。"""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from segment import segments  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PART = {"case": ("本則", "本"), "comment": ("無門曰", "曰"), "verse": ("頌", "頌")}
CN = {3: "三", 8: "八", 9: "九", 10: "十", 11: "十一"}
BASIS = {"原文": "可由原文本身確認", "外部": "一般佛學或禪宗史知識，須查證出處", "解讀": "有不同理解的說法，屬詮釋"}

BRIEF = """## 一、給審查 AI 的任務說明

**你的角色**：你是熟悉禪宗典籍、唐宋禪錄語言與佛學辭典的審稿人。請審查下面《無門關》白話稿的品質。白話稿由另一個 AI（Claude）撰寫，委託人要你獨立把關。

**你會看到**：每一則包含（1）原文：由程式從 CBETA 電子佛典 T48n2005 取出，**不是**撰稿者手打；（2）逐段對照：原文切成句段，每段配一段白話；（3）註釋：每條標有「依據」；（4）讀法提示。

**撰稿原則（請據此審查）**
1. 白話只把話說清楚，**不替讀者下結論**。公案沒有標準答案，讀法提示只能提出問題，不能給答案或單一義理結論。
2. 忠於原文：不漏譯、不添加原文沒有的情節或義理；為了通順而補的字放在括號內。
3. 對象是一般大眾（台灣），用現代淺白中文。
4. **直譯與詮釋分層**：正文只忠實呈現原句；義理、心理動機、歷史背景、比喻意義一律放進註釋並標「解讀」。字義未確定的關鍵詞（例如罕見字、「便重不便輕」），正文保留原詞，不先給單一意思。
5. 解讀註釋用「可理解為」「一種讀法是」「也可能」等限定語，常見異說並列；讀法提示避免「真正意思是」「問題其實在」等結論式措辭。
6. 註釋的「依據」分三種：
   - **原文**：可由原文本身確認。
   - **外部**：一般佛學或禪宗史知識（人名全名、生卒、術語定義等），**撰稿者是憑記憶寫的，必須查證**。
   - **解讀**：有不同理解的說法。
7. **詞義停損**：找不到可靠辭書或禪籍直接支持的關鍵詞，正文保留原詞，註釋寫「待考」，不為了通順先給解釋。
8. **避免假通順**：逐字對應、但讀起來不通或會誤導的譯法，視為誤譯。
9. **無出處的典故一律刪除**，不以「有傳說」的形式保留。
10. 人物身分若是由文獻比對推定、而非原文寫明，保留「一般認為」。
11. 註釋只能以原文、典籍或辭書為依據，不得引用遊戲資料、專案決策編號等內部資料；待考詞不並列猜測的詞義；不補原文省略的主語（例如「（我）」「（人）」）。
12. **底本照錄＋校勘註**：底本字形與通行版本不同時，正文照錄底本，另在註釋列出異文與校勘依據，不靜默改字、不按字形猜詞義；人物資料庫的別名只證明「有此別名」，不能直接證明本則所指；外部註釋分清「資料支持什麼」與「仍不能證明什麼」。{SELFCHECK}

**請逐項檢查**
- **A 忠實度**：每段白話與原文是否相符？有無漏譯、增譯、誤譯、語氣錯誤（例如疑問譯成肯定）？
- **B 註釋事實**：所有「外部」註釋逐條查證，並寫出可核對的出處（例如 CBETA 某經某卷、《佛光大辭典》某詞條、《景德傳燈錄》某卷）。查不到就寫「無法確認」，**不要猜測或編造出處**。
- **C 解讀分寸**：「解讀」註釋是否只呈現一種說法卻像定論？若有其他常見理解，請補充。
- **D 不說死**：讀法提示有沒有暗示標準答案？翻譯本身有沒有夾帶義理結論？
- **E 可讀性**：一般讀者看不看得懂？有無過於文言、或過於口語而失真之處？
- **F 遺漏**：有沒有一般讀者一定會卡住、卻沒有註釋的詞語？

**查證能力聲明（必填）**：請在報告最前面說明，這次審查有沒有連網，或有沒有查閱辭書、CBETA 等資料庫。
- 有：外部註釋逐條附上出處（書名、卷次或詞條、網址）。
- 沒有：外部註釋請逐條標「未查證」，並另外寫「依你的知識是否正確」的判斷（正確／可疑／錯誤），可疑或錯誤的請說明理由。

**罕見字**：原文中有少數 Unicode 擴充區的字，你的環境可能顯示成方框。每則後面附有「罕見字」表（Unicode 碼位與 CBETA 組字），請以該表為準，不要把方框當成缺字或錯字。

**請不要**
- 不要修改原文。若懷疑原文（CBETA 錄文）本身有誤，只要回報，不要改。
- 不要整篇重寫；只回報問題並給出建議修改。
- 不要用你的記憶補造出處或典故；不確定就標示不確定。

**嚴重度**
- **高**：意思譯錯、事實錯誤、編造內容、給了標準答案。必須改。
- **中**：不夠精確、有爭議卻寫成定論、明顯遺漏註釋。建議改。
- **低**：用字、語氣、通順度。可改可不改。

**回報格式**（請照這個格式，方便撰稿者逐條處理）

```
### 第N則 審查結果
| 位置 | 類別 | 嚴重度 | 原稿 | 建議修改 | 理由與出處 |
|---|---|---|---|---|---|
| 1-本-2 | A 忠實度 | 高 | （原稿文字） | （建議文字） | （說明；外部事實請附出處） |
| 註 3 | B 註釋事實 | 中 | … | … | … |

外部註釋查證結果：註 1 ✓（出處：…）；註 4 無法確認；……
本則結論：通過／修改後通過／需重寫
```

位置代號：「1-本-2」＝第1則本則第2段；「1-曰-3」＝第1則無門曰第3段；「1-頌-1」＝第1則頌；「註 3」＝該則註釋第3條；「提示 2」＝該則讀法提示第2條。

最後請給**整體評估**：{N}則的整體品質、撰稿風格是否適合繼續用在其餘 45 則、以及你最希望撰稿者改進的三件事。{RECHECK}
"""

USAGE = """## 委託人使用方式

把這個檔案整份交給審查用的 AI（上傳檔案或貼上全文），並附上一句：

> 請依檔案中「一、給審查 AI 的任務說明」審查這份白話稿，照指定格式回報。

收到審查結果後，把結果貼回給 Claude，Claude 會逐條處理（接受修改、或說明不接受的理由），再產生修訂版。
"""


def main():
    drafts_path, out_path = Path(sys.argv[1]), Path(sys.argv[2])
    drafts = json.loads(drafts_path.read_text(encoding="utf-8"))
    src_path = ROOT / "data" / "wumenguan.json"
    src_bytes = src_path.read_bytes()
    src = json.loads(src_bytes)
    by_no = {c["no"]: c for c in src["cases"]}
    checks, fails, own_quotes = 0, [], []

    def check(ok, msg):
        nonlocal checks
        checks += 1
        if not ok:
            fails.append(msg)

    # CBETA 原檔的罕見字說明：Unicode 碼位 → 組字
    xml = (ROOT / "data" / "source" / "T48n2005.xml").read_text(encoding="utf-8")
    GAIJI = {}
    for m in re.finditer(r'<char xml:id="[^"]+">(.*?)</char>', xml, re.S):
        comp = re.search(r"<localName>composition</localName>\s*<value>(.*?)</value>", m.group(1))
        uni = re.search(r'<mapping type="unicode">(U\+[0-9A-F]+)</mapping>', m.group(1))
        if comp and uni:
            GAIJI[uni.group(1)] = comp.group(1)

    nos = sorted(int(k) for k in drafts["cases"])
    md = []
    md.append(f"# 《無門關》白話解說 {drafts.get('title_kind', '試做稿')}（第{'、'.join(map(str, nos))}則）— 審查用")
    md.append("")
    md.append(f"稿本：{drafts['version']}｜撰稿：{drafts['author']}｜日期：{drafts['date']}｜"
              f"原文：{src['source']}，由程式取出（data/wumenguan.json，SHA-256 前 12 碼 {hashlib.sha256(src_bytes).hexdigest()[:12]}）")
    md.append("")
    if drafts.get("_修訂"):
        md.append(f"修訂說明：{drafts['_修訂']}")
        md.append("")
    md.append(USAGE)
    # 其餘則數＝48－已撰稿則數（同目錄所有 drafts 檔的聯集）
    done = set()
    for f in drafts_path.parent.glob("drafts_*.json"):
        done |= {int(k) for k in json.loads(f.read_text(encoding="utf-8"))["cases"]}
    done |= set(nos)
    recheck = drafts.get("recheck")
    rtxt = ("\n\n**附帶複核（本次另加）**：文件最後的「三、附帶複核」列出前批修訂稿所有改過的地方（由程式比對新舊版本產生）。"
            "請逐處判斷修訂後是否正確、有沒有新引入的錯誤；沒有問題的不必逐條回報，只回報有問題的位置，格式同上，位置代號照清單。") if recheck else ""
    selfcheck = drafts.get("selfcheck")
    stxt = ("\n\n**撰稿者先行查證（本批起）**：查證欄寫「撰稿者查：……」的，是撰稿者交審前自行查到的出處"
            "（CBETA 經號、卷次、頁欄行，DILA 人名規範資料庫編號，辭書詞條）。這些不是審查結論："
            "請抽核出處是否存在、是否真的支持該說法，有誤請回報；其餘力氣請放在翻譯與解讀。"
            "標「未查證」的外部註釋，表示撰稿者沒有查到可靠出處，仍請依 B 項查證。") if selfcheck else ""
    md.append(BRIEF.replace("{N}", CN.get(len(nos), str(len(nos))))
              .replace("撰稿風格是否適合繼續用在其餘 45 則",
                       f"撰稿風格是否適合繼續用在其餘 {48 - len(done)} 則" if 48 - len(done)
                       else "全書撰稿風格是否一致、有無需要回頭統一修改之處").replace("{RECHECK}", rtxt)
              .replace("{SELFCHECK}", stxt))
    md.append("## 二、白話稿")
    md.append("")
    for no in nos:
        c, d = by_no[no], drafts["cases"][str(no)]
        full = c["case"] + c["comment"] + c["verse"]
        md.append(f"### 第{no}則　{c['title']}")
        md.append("")
        md.append("**原文**（程式取出，請勿修改）")
        md.append("")
        md.append(f"> 本則：{c['case']}")
        md.append(">")
        md.append(f"> {c['comment']}")
        md.append(">")
        md.append(f"> 頌：{c['verse']}")
        md.append("")
        rare = sorted({ch for ch in full if ord(ch) > 0xFFFF}, key=full.index)
        if rare:
            md.append("**罕見字**（可能顯示為方框；資料取自 CBETA 原檔的字元說明）")
            md.append("")
            md.append("| 字 | Unicode | CBETA 組字 |")
            md.append("|---|---|---|")
            for ch in rare:
                comp = GAIJI.get(f"U+{ord(ch):X}")
                check(comp is not None, f"第{no}則罕見字 U+{ord(ch):X} 在 CBETA 原檔中找不到組字說明")
                md.append(f"| {ch} | U+{ord(ch):X} | {comp or '（無）'} |")
            md.append("")
        md.append("**逐段對照**")
        md.append("")
        md.append("| 位置 | 原文 | 白話 |")
        md.append("|---|---|---|")
        for key, (label, short) in PART.items():
            segs, tr = segments(c[key]), d[key]
            check(len(segs) == len(tr), f"第{no}則{label}：原文 {len(segs)} 段，白話 {len(tr)} 段")
            for i, (s, t) in enumerate(zip(segs, tr), 1):
                check("|" not in s + t, f"第{no}則{label}第{i}段含「|」")
                md.append(f"| {no}-{short}-{i} | {s} | {t} |")
        md.append("")
        md.append("**註釋**")
        md.append("")
        md.append("| 註 | 詞語 | 說明 | 依據 | 查證 |")
        md.append("|---|---|---|---|---|")
        for i, n in enumerate(d["notes"], 1):
            check(n["term"] in full, f"第{no}則註{i}：詞語「{n['term']}」不在原文中")
            check(n["basis"] in BASIS, f"第{no}則註{i}：依據「{n['basis']}」不合規定")
            v = n.get("verify")
            vtxt = f"{v['status']} {v['by']}" if v else ("未查證" if n["basis"] == "外部" else "—")
            md.append(f"| {i} | {n['term']} | {n['note']} | {n['basis']} | {vtxt} |")
        md.append("")
        md.append("**讀法提示**（只提問，不給答案）")
        md.append("")
        for i, h in enumerate(d["hints"], 1):
            md.append(f"{i}. {h}")
            for q in re.findall(r"「([^「」]+)」", h):
                if q not in full:
                    own_quotes.append(f"第{no}則提示{i}：「{q}」")
        md.append("")
    if recheck:
        md.append("## 三、附帶複核：前批修訂核對清單")
        md.append("")
        md.append("下表由 tools/build_recheck.py 比對修訂前後的稿件 JSON 自動產生，列出全部修改處（句段、註釋、讀法提示）。「位置」代號與前批審查文件相同。")
        md.append("")
        md.append((ROOT / recheck).read_text(encoding="utf-8"))
        md.append("")
    md.append("## 附錄：查證欄說明")
    md.append("")
    md.append("- **✓**：基本說法有可核對資料支持；**△**：大致合理，但需補精確出處或限定語；**？**：目前無法確認；**未查證**：尚無人查證；**—**：非外部註釋，不需外部查證。")
    if selfcheck:
        md.append("- 查證欄以「撰稿者查：」開頭的，是撰稿者交審前查到的出處（✓／△／？為撰稿者依出處所下的判斷），尚待審查者抽核；其他查證欄記錄的是前批審查者的結論（「沿用第N則註M」者沿用前批）。出處待補者，正式出版前仍需以 CBETA 校勘資料及佛教辭書完成終校。")
        md.append("- CBETA 出處格式：經號, 卷次, p. 頁欄行（例如 T51n2076, 卷3, p. 0219b22 ＝《景德傳燈錄》卷3，大正藏第51冊第219頁中欄第22行）；可在 CBETA Online 以經號與頁欄行查閱。DILA 編號可在 https://authority.dila.edu.tw/person/?fromInner=編號 查閱。")
    else:
        md.append("- 查證欄記錄的是審查者的結論，不是撰稿者的自我判斷；出處待補者，正式出版前仍需以 CBETA 校勘資料及佛教辭書完成終校。")
    md.append("")
    md.append("## 附錄：依據分類")
    md.append("")
    for k, v in BASIS.items():
        md.append(f"- **{k}**：{v}")
    md.append("")
    md.append(f"原文來源：{src['source']}。授權：{src['licence']}")
    md.append("")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(md), encoding="utf-8")
    print(f"build_baihua_doc: {checks - len(fails)}/{checks} 通過 → {out_path}")
    for f in fails:
        print("  失敗：", f)
    if own_quotes:
        print("  非原文引語（撰稿者自己的話或白話，請人工確認）：")
        for q in own_quotes:
            print("   ", q)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
