"""古圖測試（v0.8）：用法 python3 tests/t_art.py web/index.html
檢查：首頁／結果頁圖片載入與輪替、圖說、關於頁五條故宮出處逐字、「出處」連到關於頁、390／1200px 無橫向溢出、無 JS 錯誤。"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

URL = Path(sys.argv[1]).resolve().as_uri()
NPM = "國立故宮博物院，台北，CC BY 4.0 @ www.npm.gov.tw"
CREDITS = ["明丁雲鵬畫達摩　軸", "清姚文瀚畫達摩像　軸", "民國吳徵松蔭達摩　單片",
           "明唐寅畫山水人物　冊　山間騎犢", "明唐寅畫山水人物　冊　簑笠歸漁"]
n = 0; fails = []
def check(ok, msg):
    global n; n += 1
    if not ok: fails.append(msg)

with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    seen_home, seen_res = set(), set()
    for w, h in ((390, 844), (1200, 900)):
        for rep in range(8):
            pg = b.new_page(viewport={"width": w, "height": h}); pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(URL); pg.wait_for_function("document.querySelector('#home-art img').complete")
            nat, src = pg.eval_on_selector("#home-art img", "i=>[i.naturalWidth, i.getAttribute('src')]")
            check(nat == 1200, f"{w} 首頁圖未載入 {src}"); seen_home.add(src)
            check("國立故宮博物院 CC BY 4.0" in pg.inner_text("#home-art figcaption"), f"{w} 首頁圖說")
            check(not pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{w} 首頁橫向溢出")
            ih = pg.eval_on_selector("#home-art img", "i=>i.getBoundingClientRect().height/i.getBoundingClientRect().width")
            check(abs(ih - 0.5) < 0.02, f"{w} 首頁圖比例 {ih:.2f}")
            if rep < 3:
                pg.click(".game[data-g=who]"); pg.evaluate("setCount(1)"); pg.click("#start")
                pg.click("#q-opts button >> nth=0"); pg.click("#next")
                pg.wait_for_function("document.querySelector('#result-art img').complete")
                nat, src = pg.eval_on_selector("#result-art img", "i=>[i.naturalWidth, i.getAttribute('src')]")
                check(nat == 1200, f"{w} 結果頁圖未載入 {src}"); seen_res.add(src)
                check(not pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{w} 結果頁橫向溢出")
                pg.click("#result-art .to-about")
                check(pg.is_visible("#v-about"), f"{w} 出處未開啟關於頁")
                items = pg.eval_on_selector_all("#a-art li", "ls=>ls.map(l=>l.textContent)")
                check(items == [c + "。" + NPM for c in CREDITS], f"{w} 出處文字不符：{items}")
                pg.click("#back"); check(pg.is_visible("#v-result"), f"{w} 返回未回結果頁")
            pg.close()
    check(len(seen_home) >= 2, f"首頁圖未輪替：{seen_home}")
    check(not errs, f"JS 錯誤：{errs}")
print(f"t_art: {n - len(fails)}/{n} 通過")
for f in fails: print("  ✗", f)
sys.exit(1 if fails else 0)
