# 禪學公案遊戲（zen-koan-game）

一本公案書＝一個小遊戲模組。第一個模組：《無門關》48 則。

## 原文來源與授權
公案原文取自 CBETA 電子佛典《無門關》（大正新脩大藏經 T48n2005），
原檔見 `data/source/T48n2005.xml`（保留 CBETA 原檔標頭）。
CBETA 授權：Available for non-commercial use when distributed with this header intact.
本專案為免費、非商業用途。

## 授權
各部分授權不同，見 `LICENSE`：程式碼 MIT；公案原文 CBETA 非商業；白話解說、公案內情題庫僅限非商業並註明出處；古畫故宮 CC BY 4.0；字型 Hanazono／OFL。

## 意見回饋與使用統計
- 意見回饋：Google 表單 https://forms.gle/qURm77PjSyF1qQen7 （關於頁連結）
- 使用統計：GoatCounter（站名 mikechou，https://mikechou.goatcounter.com）。只在 mikechou.github.io 載入；事件：zen/play/〈遊戲〉、zen/finish/〈遊戲〉、zen/baihua/read、zen/baihua/quiz、zen/baihua/full。測試：`python3 tests/t_stats.py web`

## 最高原則
公案原文一律由程式從 CBETA 原文檔取出，不憑記憶撰寫。

## 重建與核對
```
python3 -I tools/extract_wumenguan.py data/source/T48n2005.xml data/wumenguan.json
python3 -I tools/build_masters.py data/wumenguan.json data/masters_wumenguan.json
python3 -I tools/verify.py data/wumenguan.json data/masters_wumenguan.json data/aliases_wumenguan.json
python3 -I tools/build_web.py          # 產生 web/index.html（單一檔案，資料與罕見字字型內嵌）
python3 tests/t_play.py web/index.html # 瀏覽器測試
```

罕見字字型（web/fonts/）：`tools/build_rare_font.py` 從花園明朝（npm 套件 @vp-tw/cjk-web-fonts-hanamin）
取出原文用到的 BMP 外漢字；Hanazono Font License／SIL OFL-1.1，見 web/fonts/LICENSE-HanaMin.txt。

## 古圖（v0.9 全頁背景）
`python3 -I tools/build_art.py <原圖資料夾>` 由故宮 Open Data 原圖產生 `web/img/bg-*.webp`（整幅畫，只去裱邊）（原圖不放入 repo；裁切框記在腳本中）。部署時 gh-pages 需同時放入 `web/img/`。

## App（PWA，v0.11）
`web/manifest.webmanifest`、`web/sw.template.js`（build_web.py 產生 `web/sw.js`，版本＝網頁、manifest、圖示、背景圖的雜湊）、`web/icons/`（`python3 -I tools/make_icons.py <原圖資料夾>` 由丁雲鵬〈畫達摩〉頭像局部產生）。只在獨立網址（GitHub Pages）啟用；claude.ai 試玩頁在框架中不啟用。
部署時 gh-pages 需放入：index.html、sw.js、manifest.webmanifest、icons/、img/、.nojekyll。
