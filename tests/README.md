# 測試

```
python3 -I tools/verify.py data/wumenguan.json data/masters_wumenguan.json data/aliases_wumenguan.json
python3 -I tools/build_web.py
python3 tests/t_play.py web/index.html [截圖資料夾]
```

t_play.py：手機 390px、桌面 1200px 各玩三種遊戲一回合；中途結束；關於頁；無橫向溢出；
無 JS 錯誤；罕見字字型載入；出題邏輯 3 遊戲 × 4 範圍 × 60 回合（範圍、四個不同選項、正解唯一、
同人不同題、題目與原文一致）。

## t_art.py（v0.9 古圖背景）
`python3 tests/t_art.py web/index.html` — 「禪師是誰」長題截取（≤80 字、顯示……、展開為全文）、首頁與結果頁全頁淡化背景（答題、原文、關於不顯示）、直式用直幅畫／橫式用橫幅畫、轉向換圖、背景圖載入、圖說、關於頁故宮出處逐字、出處連結、390／1200px 無橫向溢出、無 JS 錯誤。

## t_music.py（v0.11 古箏風背景音樂）
`python3 tests/t_music.py web/index.html` — 預設關閉、開關與記住設定、開啟後持續排程撥弦音、關閉後停止、樂句音高皆在 D 宮五聲（含按音）、重新載入後需點畫面才開始、切到背景暫停／回來續播、390px 頁首不換行不溢出、無 JS 錯誤。

## t_pwa.py（v0.11 PWA）
`python3 tests/t_pwa.py web` — 以本機 http 伺服器提供 web/：manifest 無誤、可安裝、Service Worker 接管與快取（含圖示、背景圖）、安裝按鈕與說明、離線重新載入／出題／背景圖、框架內不啟用、已安裝不顯示安裝按鈕。
