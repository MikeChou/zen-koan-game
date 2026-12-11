"""古圖背景測試（v0.9，D-029）：用法 python3 tests/t_art.py web/index.html
檢查：全部畫面都顯示全頁淡化背景，且每換一個畫面換一張（D-066）；直式螢幕用直幅畫、橫式用橫幅畫；背景圖可載入；
圖說；關於頁五條故宮出處逐字；「出處」連到關於頁並可返回；390／1200px 無橫向溢出；無 JS 錯誤。"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

URL = Path(sys.argv[1]).resolve().as_uri()
NPM = "國立故宮博物院，台北，CC BY 4.0 @ www.npm.gov.tw"
CREDITS = ["明丁雲鵬畫達摩　軸", "清姚文瀚畫達摩像　軸", "民國吳徵松蔭達摩　單片",
           "明唐寅畫山水人物　冊　山間騎犢", "明唐寅畫山水人物　冊　簑笠歸漁"]
TALL = {"img/bg-ding.webp", "img/bg-yao.webp", "img/bg-wu.webp"}
WIDE = {"img/bg-wu.webp", "img/bg-qidu.webp", "img/bg-guiyu.webp"}
n = 0; fails = []
def check(ok, msg):
    global n; n += 1
    if not ok: fails.append(msg)

def bg_on(pg): return pg.evaluate("document.body.classList.contains('art') && getComputedStyle(document.getElementById('bg')).opacity !== '0'")
def bg_src(pg): return pg.evaluate("artNow.src")
def loads(pg, src): return pg.evaluate("s => new Promise(r => { const i = new Image(); i.onload = () => r(i.naturalWidth); i.onerror = () => r(0); i.src = s; })", src)

with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    for src in TALL | WIDE:
        pg = b.new_page(); pg.goto(URL); check(loads(pg, src) > 1000, f"背景圖無法載入 {src}"); pg.close()
    for w, h, pool in ((390, 844, TALL), (1200, 860, WIDE)):
        seen = set()
        for rep in range(8):
            pg = b.new_page(viewport={"width": w, "height": h}); pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(URL); pg.wait_for_timeout(450)
            s = bg_src(pg); seen.add(s)
            check(s in pool, f"{w} 背景用錯直橫：{s}")
            check(bg_on(pg), f"{w} 首頁未顯示背景")
            check("國立故宮博物院 CC BY 4.0" in pg.inner_text("#home-credit"), f"{w} 首頁圖說")
            check(not pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{w} 首頁橫向溢出")
            if rep < 2:
                pg.click(".game[data-g=locate]"); pg.evaluate("setCount(1)"); pg.click("#start"); pg.wait_for_timeout(450)
                check(bg_on(pg) and bg_src(pg) != s and bg_src(pg) in pool, f"{w} 答題頁應有背景且換了一張")
                check(pg.evaluate("document.body.classList.contains('solid')") and pg.is_visible("#page-credit"), f"{w} 答題頁卡片加深、有圖說")
                s2 = bg_src(pg)
                pg.click("#q-opts button >> nth=0"); pg.click("#next"); pg.wait_for_timeout(450)
                check(bg_on(pg), f"{w} 結果頁未顯示背景")
                check(bg_src(pg) in pool and bg_src(pg) != s2, f"{w} 結果頁背景用錯直橫或沒換")
                check(not pg.evaluate("document.body.classList.contains('solid')") and not pg.is_visible("#page-credit"), f"{w} 結果頁卡片半透明、用自己的圖說")
                check(not pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{w} 結果頁橫向溢出")
                pg.click("#result-credit .to-about"); pg.wait_for_timeout(450)
                check(pg.is_visible("#v-about"), f"{w} 出處未開啟關於頁")
                check(bg_on(pg), f"{w} 關於頁應有背景")
                items = pg.eval_on_selector_all("#a-art li", "ls=>ls.map(l=>l.textContent)")
                check(items == [c + "。" + NPM for c in CREDITS], f"{w} 出處文字不符：{items}")
                pg.click("#back"); check(pg.is_visible("#v-result"), f"{w} 返回未回結果頁")
                pg.click("#read-link"); pg.wait_for_timeout(450); check(bg_on(pg), f"{w} 原文頁應有背景")
            pg.close()
        check(len(seen) >= 2, f"{w} 背景未輪替：{seen}")
    # 「禪師是誰」長題截取（D-030）：題目 ≤ 80 字，截斷題顯示「……」，全文可在作答後展開
    pg = b.new_page(viewport={"width": 390, "height": 844}); pg.goto(URL)
    who = pg.evaluate("DATA.games.who")
    check(max(len(q["text"]) for q in who) <= 80, "禪師題仍有超過 80 字")
    check(sum(q["cut"] for q in who) >= 1, "沒有截斷題")
    pg.click(".game[data-g=who]"); pg.evaluate("setCount(48)"); pg.click("#start")
    shown = cut_seen = 0
    for _ in range(48):
        q = pg.evaluate("round.qs[round.i]")
        if q["cut"]:
            cut_seen += 1
            check(pg.inner_text("#q-text").endswith("……"), f"第{q['no']}則截斷題未顯示……")
            pg.click("#q-opts button >> nth=0"); pg.locator("#q-src summary").click()
            full = pg.evaluate(f"byNo[{q['no']}].case")
            check(full in pg.inner_text("#q-src-body").replace("\n", ""), f"第{q['no']}則展開原文不是全文")
        else:
            check(not pg.inner_text("#q-text").endswith("……"), f"第{q['no']}則未截斷卻顯示……")
            pg.click("#q-opts button >> nth=0")
        pg.click("#next"); shown += 1
    check(cut_seen == sum(q["cut"] for q in who), f"截斷題出現數不符 {cut_seen}")
    pg.close()
    # 轉向：直式 → 橫式應換成橫幅畫
    pg = b.new_page(viewport={"width": 390, "height": 844}); pg.goto(URL); pg.wait_for_timeout(300)
    pg.set_viewport_size({"width": 1000, "height": 600}); pg.wait_for_timeout(300)
    check(bg_src(pg) in WIDE, f"轉橫式後未換橫幅畫：{bg_src(pg)}")
    check(not errs, f"JS 錯誤：{errs}")
print(f"t_art: {n - len(fails)}/{n} 通過")
for f in fails: print("  ✗", f)
sys.exit(1 if fails else 0)
