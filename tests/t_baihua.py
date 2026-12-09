#!/usr/bin/env python3
"""瀏覽器測試（v0.12，規格 v1.7，D-040～D-042）：白話放進遊戲。

原文頁「白話」開關（預設收起、記住設定、#case-N-baihua 強制展開但不改設定）；48 則逐段對照的原文與白話
和資料一致、註釋與讀法提示齊全；三種遊戲作答後「看白話」的句段與題目對應（全部題目）；「整則白話」連結
與返回同一題；首頁「白話」開／關控制作答中與錯題回顧的「看白話」；關於頁說明；390／1200px 無橫向溢出；
罕見字；無 JS 錯誤。

用法：python3 tests/t_baihua.py web/index.html [截圖資料夾]
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

page_path = Path(sys.argv[1]).resolve()
shots = Path(sys.argv[2]) if len(sys.argv) > 2 else None
if shots:
    shots.mkdir(parents=True, exist_ok=True)
URL = page_path.as_uri()
results, fails = [], []


def ok(cond, msg):
    results.append(msg)
    if not cond:
        fails.append(msg)


# 全部 48 則展開白話後，逐段核對畫面上的原文、白話、註釋數、讀法提示數
READ_ALL = """() => {
  const errs = [];
  for (let no = 1; no <= 48; no++) {
    openCase(no, true);
    const b = BH[no], c = byNo[no];
    const o = [...document.querySelectorAll('#read-body .bp .o')].map(e => e.textContent);
    const w = [...document.querySelectorAll('#read-body .bp .b')].map(e => e.textContent);
    const orig = c.case + c.comment.replace(/^無門曰：/, '') + c.verse;
    if (o.join('') !== orig) errs.push(no + ': 原文句段相接不等於原文');
    const bh = [...b.case, ...b.comment, ...b.verse];
    if (w.length !== bh.length || w.some((x, i) => x !== bh[i])) errs.push(no + ': 白話與資料不符');
    if (document.querySelectorAll('#read-body .bn li').length !== b.notes.length) errs.push(no + ': 註釋數不符');
    if (document.querySelectorAll('#read-body .hints li').length !== b.hints.length) errs.push(no + ': 讀法提示數不符');
    if (!document.querySelector('#read-body .bhnote')) errs.push(no + ': 缺免責標示');
    const tags = document.querySelectorAll('#read-body .bt.x').length, want = b.notes.filter(n => n.x).length;
    if (tags !== want) errs.push(no + ': 解讀標籤數不符');
    if (document.querySelectorAll('#read-body .bt.q').length !== b.notes.filter(n => n.q).length) errs.push(no + ': 待考標籤數不符');
    for (const n of b.notes) { const seg = origSegs(no, n.at[0])[n.at[1]]; if (!seg.includes(n.t)) errs.push(no + ': 註釋位置錯 ' + n.t); }
  }
  return errs;
}"""

# 全部題目的對應句段（不經畫面，直接核對資料與 bhQuizHTML 輸出）
QUIZ_ALL = """() => {
  const errs = []; let n = 0;
  for (const g of ['locate', 'who', 'verse']) for (const q of DATA.games[g]) {
    n++;
    const segs = origSegs(q.no, q.bh.part), joined = q.bh.segs.map(i => segs[i]).join('');
    if (g === 'locate' && !q.masked && !joined.includes(q.text)) errs.push(`locate ${q.no}: 句段不含題目`);
    if (g === 'locate' && q.masked && joined !== byNo[q.no].case) errs.push(`locate ${q.no}: 遮字題應對應整段本則`);
    if (g === 'who' && (joined.length !== q.text.length || !byNo[q.no].case.startsWith(joined))) errs.push(`who ${q.no}: 句段不等於題目前段`);
    if (g === 'verse' && joined !== q.text) errs.push(`verse ${q.no}: 句段不等於頌`);
    for (const k of q.bh.notes) { const t = BH[q.no].notes[k].t; if (!q.bh.segs.some(i => segs[i].includes(t))) errs.push(`${g} ${q.no}: 註釋不在題目句段`); }
    const d = document.createElement('div'); d.innerHTML = bhQuizHTML(q);
    if (d.querySelectorAll('.bp').length !== q.bh.segs.length) errs.push(`${g} ${q.no}: 看白話段數不符`);
    if (d.querySelectorAll('.bn li').length !== q.bh.notes.length) errs.push(`${g} ${q.no}: 看白話註釋數不符`);
    if (!d.querySelector('[data-bhcase="' + q.no + '"]')) errs.push(`${g} ${q.no}: 缺整則白話連結`);
  }
  return [n, errs];
}"""


def overflow(page):
    return page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")


def answer(page, wrong):
    k = page.evaluate("(w) => { const q = round.qs[round.i]; return q.options.findIndex(o => w ? o.value !== q.correct : o.value === q.correct); }", wrong)
    page.click(f".opt[data-k='{k}']")


with sync_playwright() as p:
    br = p.chromium.launch()
    for w, h, tag in ((390, 844, "390"), (1200, 900, "1200")):
        ctx = br.new_context(viewport={"width": w, "height": h})
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(URL)

        # ---- 原文頁開關 ----
        page.click("#read-link"); page.click("#read-list button[data-n='1']")
        ok(page.get_attribute("#bh-tg", "aria-pressed") == "false", f"{tag}: 白話開關預設收起")
        ok(page.is_visible("#read-nav"), f"{tag}: 一般原文頁有翻頁按鈕")
        ok(page.locator("#read-body .bp").count() == 0, f"{tag}: 收起時不顯示白話")
        page.click("#bh-tg")
        ok(page.get_attribute("#bh-tg", "aria-pressed") == "true", f"{tag}: 按下後展開")
        ok(page.locator("#read-body .bp").count() == 14, f"{tag}: 第1則 14 個句段")
        ok(page.locator("#read-body .hints li").count() == 3, f"{tag}: 第1則讀法提示 3 題")
        ok(not overflow(page), f"{tag}: 展開白話無橫向溢出（第1則）")
        if shots:
            page.screenshot(path=str(shots / f"read1_{tag}.png"), full_page=True)
        page.click("#read-next")
        ok(page.locator("#read-body .bp").count() > 0, f"{tag}: 翻到下一則仍展開（記住）")
        page.reload()
        ok(page.get_attribute("#bh-tg", "aria-pressed") == "true" and page.locator("#read-body .bp").count() > 0,
           f"{tag}: 重新載入後仍展開（記住設定）")
        page.click("#bh-tg")
        ok(page.locator("#read-body .bp").count() == 0, f"{tag}: 再按收起")
        ok(page.evaluate("localStorage.getItem('zk-bh-read')") == "0", f"{tag}: 收起已記住")
        page.goto(URL + "#case-46-baihua"); page.reload()
        ok(page.locator("#read-body .bp").count() > 0, f"{tag}: #case-46-baihua 強制展開")
        ok(page.evaluate("localStorage.getItem('zk-bh-read')") == "0", f"{tag}: 強制展開不改記住的設定")
        ok("𢬵" in page.inner_text("#read-body"), f"{tag}: 第46則白話頁含罕見字")
        ok(page.evaluate("document.fonts.check('20px ZKRare', '𢬵')"), f"{tag}: 罕見字字型可用")
        ok(not overflow(page), f"{tag}: 第46則展開無橫向溢出")
        for n in (2, 40):
            page.evaluate(f"openCase({n}, true)")
            ok(not overflow(page), f"{tag}: 第{n}則展開無橫向溢出")
        if tag == "390":
            errs = page.evaluate(READ_ALL)
            ok(not errs, "48 則逐段對照、註釋、提示、標籤與資料一致" + (f"：{errs[:5]}" if errs else ""))
            n, errs = page.evaluate(QUIZ_ALL)
            ok(n == 211 and not errs, f"全部 {n} 題的看白話對應正確" + (f"：{errs[:5]}" if errs else ""))
        page.goto(URL); page.reload()

        # ---- 作答後看白話（三種遊戲） ----
        ok(page.get_attribute("#bhq", "aria-pressed") == "true" and page.is_visible("#bhq"), f"{tag}: 頁首白話開關可見、預設「開」")
        for g in ("locate", "who", "verse"):
            page.click(f".game[data-g='{g}']")
            page.evaluate("setCount(3)")
            page.click("#start")
            ok(page.is_hidden("#q-bh"), f"{tag} {g}: 作答前不出現看白話")
            answer(page, wrong=True)
            ok(page.is_visible("#q-bh"), f"{tag} {g}: 作答後出現看白話")
            page.click("#q-bh summary")
            nseg = page.evaluate("round.qs[round.i].bh.segs.length")
            ok(page.locator("#q-bh-body .bp").count() == nseg, f"{tag} {g}: 看白話段數＝對應句段數")
            ok(not overflow(page), f"{tag} {g}: 看白話展開無橫向溢出")
            if shots:
                page.screenshot(path=str(shots / f"quiz_{g}_{tag}.png"), full_page=True)
            qi, no = page.evaluate("[round.i, round.qs[round.i].no]")
            page.click("#q-bh-body .bhlink")
            ok(page.is_visible("#v-read") and page.locator("#read-body .bp").count() > 0, f"{tag} {g}: 連到整則白話")
            ok(page.evaluate("location.hash") == f"#case-{no}-baihua", f"{tag} {g}: 網址為 #case-{no}-baihua")
            ok(page.is_hidden("#read-nav") and page.is_visible("#back"), f"{tag} {g}: 整則白話不顯示下方翻頁按鈕，只有右上方返回")
            page.click("#back")
            ok(page.is_visible("#v-quiz") and page.evaluate("round.i") == qi and page.evaluate("round.answered"),
               f"{tag} {g}: 返回同一題、回合不中斷")
            page.click("#next"); answer(page, wrong=False); page.click("#next")
            answer(page, wrong=True); page.click("#next")
            ok(page.is_visible("#v-result"), f"{tag} {g}: 到結果頁")
            ok(page.locator("#r-review details.bhq").count() == 2, f"{tag} {g}: 錯題回顧每題有看白話")
            ok(not overflow(page), f"{tag} {g}: 結果頁無橫向溢出")
            page.click("#to-home")

        # ---- 頁首「白話」關（D-044） ----
        page.click("#bhq")
        ok(page.evaluate("localStorage.getItem('zk-bh-quiz')") == "0", f"{tag}: 白話「關」已記住")
        page.reload()
        ok(page.get_attribute("#bhq", "aria-pressed") == "false", f"{tag}: 重新載入後仍為「關」")
        page.click(".game[data-g='who']"); page.evaluate("setCount(2)"); page.click("#start")
        answer(page, wrong=True)
        ok(page.is_hidden("#q-bh"), f"{tag}: 白話關時作答後不出現看白話")
        ok(page.is_visible("#bhq"), f"{tag}: 作答中頁首仍有白話開關")
        page.click("#bhq")
        ok(page.is_visible("#q-bh"), f"{tag}: 作答中打開白話立即出現看白話")
        page.click("#bhq")
        ok(page.is_hidden("#q-bh"), f"{tag}: 作答中關掉白話立即隱藏")
        ok(page.evaluate("document.querySelector('header').scrollHeight <= 70") and not overflow(page), f"{tag}: 作答中頁首不換行、無溢出")
        ok(page.is_visible("#q-src"), f"{tag}: 白話關時仍可展開原文")
        page.click("#next"); answer(page, wrong=True); page.click("#next")
        ok(page.locator("#r-review > li").count() == 2 and page.locator("#r-review details.bhq:visible").count() == 0,
           f"{tag}: 白話關時錯題回顧沒有看白話")
        page.click("#to-home")
        page.click("#read-link"); page.click("#read-list button[data-n='5']"); page.click("#bh-tg")
        ok(page.is_hidden("#bhq"), f"{tag}: 原文頁頁首不顯示白話開關（與音樂相同）")
        ok(page.locator("#read-body .bp").count() > 0, f"{tag}: 白話關時原文頁開關仍可用")
        page.click("#back")
        page.click("#bhq")
        ok(page.get_attribute("#bhq", "aria-pressed") == "true", f"{tag}: 首頁打開白話")
        ok(page.evaluate("document.querySelector('header').scrollHeight <= 70") and not overflow(page), f"{tag}: 首頁頁首不換行、無溢出")

        # ---- 關於頁 ----
        page.click("#about-link")
        txt = page.inner_text("#v-about")
        ok(all(k in txt for k in ("無門曰", "頌", "看白話", "整則白話")), f"{tag}: 關於頁說明無門曰、頌、白話、整則白話")
        ok("白話解說" in txt and "final-1" in txt and "以原文為準" in txt and "待考" in txt, f"{tag}: 關於頁白話說明")
        ok(not overflow(page), f"{tag}: 關於頁無橫向溢出")
        ok(not errors, f"{tag}: 無 JS 錯誤" + (f"：{errors[:3]}" if errors else ""))
        ctx.close()
    br.close()

print(f"t_baihua: {len(results) - len(fails)}/{len(results)} 通過")
for f in fails:
    print("  失敗：", f)
sys.exit(1 if fails else 0)
