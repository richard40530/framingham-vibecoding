# Framingham 健康資料分析專案

用 Framingham 心臟研究教學資料預測 TenYearCHD（10 年冠心病風險，1 = 是、0 = 否）。

## 必守規則

1. **留紀錄**：每次執行後（包含失敗），在 `logs/執行紀錄.md` 最下方附加一筆，寫明時間、需求、執行、結果、變更檔案、下一步。不刪改舊紀錄，有誤就另加一筆更正。每題完成後 commit。
2. **不改原始資料**：`data/framingham.csv` 唯讀。清理結果一律另存到 `QC/`。每支程式讀取前先用 `src/common.py` 核對 SHA-256。
3. **不編造**：數字必須來自程式輸出；沒驗證的事寫「未驗證」。
4. **test set 隔離**：`data/split/test.csv` 只能由 `src/final_test.py` 讀取，而且只在選定最終模型後跑一次。
5. **評分程式凍結**：`evaluate.py` 建立後不可修改；autoresearch 只能改 `model.py`。
6. 缺值推估、標準化等會「學習」資料的步驟都放進 Pipeline，只在訓練折上 fit。
7. 程式註解與輸出訊息使用繁體中文。
8. `.env`、金鑰、密碼、email 不進版控，也不寫進紀錄。
9. 未經使用者同意，不 push、不公開。

## 資料夾

| 位置 | 內容 |
|---|---|
| `data/` | 原始檔（唯讀）與 train / test 切分 |
| `docs/` | 欄位定義 PDF |
| `src/` | 分析與報告程式 |
| `QC/` | 清理後資料、修改紀錄、逐格明細 |
| `autoresearch/` | 各輪實驗紀錄 |
| `results/` | 程式輸出的數字（JSON / CSV） |
| `reports/` | HTML 報告 |
| `logs/` | 執行紀錄 |
