# Framingham 心臟研究：從描述統計到預測模型

用 15 個欄位預測 10 年冠心病風險（`TenYearCHD`）。

## 主要結果

| 項目 | 結果 |
|---|---|
| 原始資料 | 4,240 筆 × 16 欄，缺值 645 格，完整列 3,658 筆 |
| 清理 | 總膽固醇 600、696 改為缺值；完整列變為 3,657 筆 |
| 基準 logistic regression，5-fold CV AUC | 0.7233 |
| autoresearch 12 輪後最佳模型，CV AUC | 0.7277 |
| 最終模型，test AUC（848 筆，只評估一次） | **0.7234，95% CI 0.6779–0.7688** |

CV 的提升只有 0.0044，小於各折之間的差異，不能說明顯優於基準。

## 報告

**線上版：<https://richard40530.github.io/framingham-vibecoding/>**（GitHub Pages，直接在瀏覽器操作）

- 最終互動報告：`reports/04_最終互動報告_v1.1.html`
- 描述性統計報告：`reports/01_描述性統計報告_v1.1.html`
- 文字回答：`answers.md`；執行紀錄：`logs/執行紀錄.md`；清理紀錄：`QC/`；各輪實驗：`autoresearch/`

報告是單一 HTML 檔，下載後用瀏覽器直接開啟，不需要網路。

## 重跑

使用 Python 3.12。

```
pip install -r requirements.txt
python src/describe.py --version 自訂版本號
python src/clean.py
python src/split.py
python evaluate.py --detail
python src/explain.py
python src/final_test.py --recompute
python src/build_report.py --version 自訂版本號
```

- 報告不會覆蓋同版本的舊檔，所以重跑時要換版本號。
- `final_test.py` 不加參數時只能跑一次。`--recompute` 用存下的預測值重算 AUC 與 CI；評分者若要從訓練開始完整重做，可用 `--reproduce`，它會讀取 test set，但不改寫結果。

## 資料來源

- 資料：[GauravPadawe/Framingham-Heart-Study](https://raw.githubusercontent.com/GauravPadawe/Framingham-Heart-Study/43cda49873de043c4f155e7cde17d6be9a196d0a/framingham.csv)，固定在 commit `43cda49`。
- 欄位定義：[FraminghamHeartStudy-description.pdf](https://pengdsci.github.io/datasets/FraminghamHeartStudy/FraminghamHeartStudy-description.pdf)，副本在 `docs/`。
- 原始檔 SHA-256：`2c0e57dc0361b420becf1facec0a054af06c420eae0ae2faf0fdc8591fadb018`，每支程式執行前都會核對。
