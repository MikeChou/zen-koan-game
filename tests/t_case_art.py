"""公案圖測試（v0.14，規格 v2.0，D-068～D-074）。以本機 http 伺服器提供 web/。
用法：python3 tests/t_case_art.py web [截圖資料夾]
檢查：四種遊戲作答前畫面都沒有公案圖；作答後有「看圖」（公案內情只在對應單一一則的題目），打開才載入、替代文字與標示正確、
不受「白話」開關影響、不送統計事件；錯題回顧沒有圖；原文頁 48 則標題下方直接顯示（白話開關兩種狀態）、點圖放大與關閉（點擊、Esc）；
圖載入失敗時不顯示（原文頁與看圖）；Service Worker 不預先快取公案圖、看過才快取、離線時看過的顯示而沒看過的隱藏；
360／390／1200px 無橫向溢出；無 JS 錯誤。"""
import functools
import http.server
import json
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

web = Path(sys.argv[1]).resolve()
shots = Path(sys.argv[2]) if len(sys.argv) > 2 else None
if shots:
    shots.mkdir(parents=True, exist_ok=True)
ROOT = web.parent
ART = json.loads((ROOT / "data" / "case_art" / "case_art.json").read_text(encoding="utf-8"))
ALT = {x["no"]: x["alt"] for x in ART["items"]}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class S(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


srv = S(("127.0.0.1", 8767), functools.partial(Quiet, directory=str(web)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:8767/"
n = 0
fails = []


def check(ok, msg):
    global n
    n += 1
    if not ok:
        fails.append(msg)


def overflow(pg):
    return pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")


def img_ok(pg, sel):
    return pg.evaluate(f"""(async()=>{{const im=document.querySelector({json.dumps(sel)}); if(!im) return false;
      if(!im.complete) await new Promise(r=>{{im.onload=im.onerror=r}}); return im.naturalWidth > 0}})()""")


def no_art_before(pg, tag):
    check(pg.evaluate("document.querySelectorAll('#v-quiz img, #v-quiz .cart').length") == 0, f"{tag}：作答前出現公案圖")
    check(pg.is_hidden("#q-art"), f"{tag}：作答前出現「看圖」")


def play_round(pg, game, tag, nq=4):
    """玩 nq 題，每題檢查作答前無圖、作答後看圖。回傳答過的則號。"""
    seen = []
    for i in range(nq):
        no_art_before(pg, f"{tag} 第{i + 1}題")
        qno = pg.evaluate("round.qs[round.i].no || 0")
        pg.click("#q-opts .opt >> nth=0")
        pg.wait_for_timeout(80)
        if qno:
            check(pg.is_visible("#q-art"), f"{tag} 第{i + 1}題（第{qno}則）：作答後沒有「看圖」")
            check(pg.evaluate("document.querySelectorAll('#q-art-body img').length") == 0, f"{tag}：看圖未打開就載入圖片")
            pg.click("#q-art summary")
            pg.wait_for_timeout(100)
            check(img_ok(pg, "#q-art-body img"), f"{tag} 第{qno}則：看圖的圖沒有載入")
            check(pg.get_attribute("#q-art-body img", "alt") == ALT[qno], f"{tag} 第{qno}則：替代文字不符")
            check(pg.inner_text("#q-art-body figcaption").strip() == "AI 示意圖", f"{tag} 第{qno}則：缺「AI 示意圖」")
            check("case-%02d-" % qno in pg.get_attribute("#q-art-body img", "src"), f"{tag} 第{qno}則：圖不是這一則的")
            seen.append(qno)
        else:
            check(pg.is_hidden("#q-art"), f"{tag} 第{i + 1}題：不對應單一則卻出現「看圖」")
        if i < nq - 1:
            pg.click("#next")
            pg.wait_for_timeout(60)
    return seen


with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (390, 1200):
        ctx = b.new_context(viewport={"width": w, "height": 844 if w < 600 else 900}, service_workers="block")
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL)
        pg.wait_for_timeout(600)
        pg.evaluate("() => { window.__tracks = []; const _t = window.track; window.track = x => { window.__tracks.push(x); _t(x); }; }")
        # 三種原文遊戲
        for g in ("locate", "who", "verse"):
            pg.click("#home-link")
            pg.click(f'.game[data-g="{g}"]')
            pg.click("#start")
            pg.wait_for_timeout(100)
            play_round(pg, g, f"{w}px {g}")
            if g == "who":
                check(not overflow(pg), f"{w}px：看圖展開後橫向溢出")
                if shots:
                    pg.screenshot(path=str(shots / f"quiz_art_{w}.png"), full_page=True)
                # 「白話」關閉時，看圖照樣出現
                pg.click("#bhq")
                pg.click("#next")
                pg.wait_for_timeout(60)
                pg.click("#q-opts .opt >> nth=0")
                check(pg.is_visible("#q-art") and pg.is_hidden("#q-bh"), f"{w}px：白話關閉時看圖跟著不見，或看白話仍在")
                pg.click("#bhq")
            pg.click("#quit")
            pg.wait_for_timeout(100)
            # 錯題回顧沒有圖（D-068）
            check(pg.evaluate("document.querySelectorAll('#v-result img, #v-result .cart, #v-result .artq').length") == 0,
                  f"{w}px {g}：結果頁或錯題回顧出現公案圖")
        # 公案內情：八類各一局（只檢查前 4 題）
        for code in ("people", "animals", "places", "objects", "stories", "words", "lineage", "trivia"):
            pg.click("#home-link")
            pg.click('.game[data-g="inside"]')
            pg.click(f'.cat[data-cat="{code}"]')
            pg.wait_for_timeout(80)
            play_round(pg, "inside", f"{w}px 公案內情 {code}")
            pg.click("#quit")
            pg.wait_for_timeout(60)
            check(pg.evaluate("document.querySelectorAll('#v-result img').length") == 0, f"{w}px 公案內情：結果頁出現圖")
        trk = pg.evaluate("window.__tracks") or []
        check(len(trk) > 0, f"{w}px：統計攔截沒有生效，無法檢查看圖事件")
        check(not any("art" in str(t) for t in trk), f"{w}px：看圖送出了統計事件 {trk}")
        # 原文頁：48 則，白話關／開
        for bh in (False, True):
            for no in range(1, 49):
                pg.goto(URL + f"#case-{no}" + ("-baihua" if bh else ""))
                pg.wait_for_timeout(40)
                fig = pg.evaluate("""()=>{const f=document.querySelector('#read-body .cart'); if(!f) return null;
                  const prev=f.previousElementSibling, next=f.nextElementSibling;
                  return {prev: prev && prev.tagName + '|' + prev.textContent, next: next && (next.tagName + '|' + next.className),
                          alt: f.querySelector('img').alt, cap: f.querySelector('figcaption').textContent}}""")
                tag = f"{w}px 原文頁第{no}則{'（白話）' if bh else ''}"
                check(fig is not None, f"{tag}：沒有公案圖")
                if not fig:
                    continue
                check(fig["prev"].startswith("H3|第%d則" % no), f"{tag}：圖不在標題正下方（{fig['prev']}）")
                check(fig["next"] in (("DIV|bp",) if bh else ("P|",)), f"{tag}：圖下方不是本則（{fig['next']}）")
                check(fig["alt"] == ALT[no] and fig["cap"] == "AI 示意圖", f"{tag}：替代文字或標示不符")
            check(not overflow(pg), f"{w}px 原文頁（白話{'開' if bh else '關'}）：橫向溢出")
        pg.goto(URL + "#case-5")
        pg.wait_for_timeout(200)
        check(img_ok(pg, "#read-body .cart img"), f"{w}px：原文頁圖沒有載入")
        box = pg.evaluate("(()=>{const r=document.querySelector('#read-body .cart').getBoundingClientRect(), p=document.querySelector('#read-body').getBoundingClientRect(); return [r.width, document.querySelector('#read-body .cart button').getBoundingClientRect().height, p.width, r.left - p.left, p.right - r.right]})()")
        # 原文頁圖：卡片內寬的 56%、最寬 360px、置中、4:3（AE6）
        check(box[0] <= 361 and box[0] <= box[2] * 0.56 + 1 and abs(box[3] - box[4]) < 2 and abs(box[1] / box[0] - 0.75) < 0.02,
              f"{w}px：原文頁圖尺寸 {box} 不是內寬 56%／最寬 360、置中、4:3")
        if shots:
            pg.screenshot(path=str(shots / f"read_art_{w}.png"), full_page=True)
        # 放大與關閉
        pg.click("#read-body .cart button")
        pg.wait_for_timeout(150)
        check(pg.is_visible("#zoom") and "case-05-l.webp" in pg.get_attribute("#zoom-img", "src"), f"{w}px：點圖沒有放大或不是大圖")
        check(img_ok(pg, "#zoom-img") and pg.evaluate("document.querySelector('#zoom-img').naturalWidth") == 1200, f"{w}px：大圖不是 1200 寬")
        check("點一下關閉" in pg.inner_text("#zoom"), f"{w}px：放大畫面缺「點一下關閉」")
        zw = pg.evaluate("document.querySelector('#zoom-img').getBoundingClientRect().width")
        check(zw >= box[0] * 2, f"{w}px：放大圖 {zw:.0f}px 沒有明顯大於原文頁的圖 {box[0]:.0f}px")
        if shots:
            pg.screenshot(path=str(shots / f"zoom_{w}.png"))
        pg.click("#zoom")
        check(pg.is_hidden("#zoom"), f"{w}px：點一下沒有關閉")
        pg.click("#read-body .cart button")
        pg.keyboard.press("Escape")
        check(pg.is_hidden("#zoom"), f"{w}px：Esc 沒有關閉")
        # 關於頁
        pg.click("#home-link")
        pg.click("#about-link")
        about = pg.inner_text("#v-about")
        check("公案圖" in about and "ChatGPT（OpenAI）" in about and "AI 示意圖" in about and "作答前不會出現公案圖" in about,
              f"{w}px：關於頁缺公案圖說明")
        check(not errs, f"{w}px JS 錯誤：{errs}")
        ctx.close()

    # 360px 原文頁與看圖無溢出
    ctx = b.new_context(viewport={"width": 360, "height": 740}, service_workers="block")
    pg = ctx.new_page()
    pg.goto(URL + "#case-42")
    pg.wait_for_timeout(200)
    check(not overflow(pg), "360px 原文頁：橫向溢出")
    pg.click("#home-link")
    pg.click('.game[data-g="verse"]')
    pg.click("#start")
    pg.click("#q-opts .opt >> nth=0")
    pg.click("#q-art summary")
    pg.wait_for_timeout(150)
    check(not overflow(pg), "360px 看圖：橫向溢出")
    ctx.close()

    # 圖載入失敗：不出現破圖
    ctx = b.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("**/case_art/**", lambda r: r.abort())
    pg.goto(URL + "#case-7")
    pg.wait_for_timeout(300)
    check(pg.evaluate("document.querySelector('#read-body .cart').hidden"), "圖載入失敗時原文頁仍顯示圖框")
    pg.click("#home-link")
    pg.click('.game[data-g="locate"]')
    pg.click("#start")
    pg.click("#q-opts .opt >> nth=0")
    pg.click("#q-art summary")
    pg.wait_for_timeout(300)
    check(pg.is_hidden("#q-art"), "圖載入失敗時「看圖」仍在")
    check(not errs, f"載入失敗情境 JS 錯誤：{errs}")
    ctx.close()

    # Service Worker：不預先快取、看過才快取、離線
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    pg.goto(URL)
    pg.wait_for_timeout(1500)
    pg.reload()
    pg.wait_for_timeout(1200)
    check(pg.evaluate("!!navigator.serviceWorker.controller"), "Service Worker 未接管")
    shell = pg.evaluate("(async()=>{const k=(await caches.keys()).find(k=>k.startsWith('zk-shell-'));const c=await caches.open(k);return (await c.keys()).map(x=>new URL(x.url).pathname)})()")
    check(not any("/case_art/" in u for u in shell), "公案圖被列入預先快取")
    pg.goto(URL + "#case-5")
    pg.wait_for_timeout(800)
    arts = pg.evaluate("(async()=>{const k=(await caches.keys()).find(k=>k.startsWith('zk-art-')); if(!k) return []; const c=await caches.open(k);return (await c.keys()).map(x=>new URL(x.url).pathname)})()")
    check(any("case-05-" in u for u in arts), f"看過第 5 則後沒有快取：{arts}")
    check(not any("case-06-" in u for u in arts), "沒看過的第 6 則也被快取")
    ctx.set_offline(True)
    pg.goto(URL + "#case-5")
    pg.wait_for_timeout(600)
    check(img_ok(pg, "#read-body .cart img") and not pg.evaluate("document.querySelector('#read-body .cart').hidden"), "離線時看過的第 5 則圖不顯示")
    pg.goto(URL + "#case-6")
    pg.wait_for_timeout(600)
    check(pg.evaluate("document.querySelector('#read-body .cart').hidden"), "離線時沒看過的第 6 則顯示破圖")
    ctx.close()
    b.close()

print(f"t_case_art: {n - len(fails)}/{n} 通過")
for f in fails:
    print("  失敗：", f)
sys.exit(1 if fails else 0)
