# 禪學公案遊戲（zen-koan-game）

一本公案書＝一個小遊戲模組。第一個模組：《無門關》48 則。

## 原文來源與授權
公案原文取自 CBETA 電子佛典《無門關》（大正新脩大藏經 T48n2005），
原檔見 `data/source/T48n2005.xml`（保留 CBETA 原檔標頭）。
CBETA 授權：Available for non-commercial use when distributed with this header intact.
本專案為免費、非商業用途。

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
