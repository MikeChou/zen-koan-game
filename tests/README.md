# 測試

```
python3 -I tools/verify.py data/wumenguan.json data/masters_wumenguan.json data/aliases_wumenguan.json
python3 -I tools/build_web.py
python3 tests/t_play.py web/index.html [截圖資料夾]
```

t_play.py：手機 390px、桌面 1200px 各玩三種遊戲一回合；中途結束；關於頁；無橫向溢出；
無 JS 錯誤；罕見字字型載入；出題邏輯 3 遊戲 × 4 範圍 × 60 回合（範圍、四個不同選項、正解唯一、
同人不同題、題目與原文一致）。

## t_art.py（v0.8 古圖）
`python3 tests/t_art.py web/index.html` — 首頁／結果頁古圖載入與輪替、圖說、關於頁故宮出處逐字、出處連結、390／1200px 無橫向溢出、無 JS 錯誤。
