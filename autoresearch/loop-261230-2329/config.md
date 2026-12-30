# autoresearch 設定

```
/autoresearch
Goal: 提高 TenYearCHD 預測模型的交叉驗證 AUC
Scope: model.py
Metric: train 上 5-fold CV 的平均 AUC（越高越好）
Direction: higher_is_better
Verify: python evaluate.py
Guard: python src/guard.py
Iterations: 12
--no-fork
```

- 使用技能 autoresearch 2.3.01 的 Classic 模式，由 Claude Code 在對話中依協定逐輪執行。
- 使用 `--no-fork`：不啟動子代理分支，所以沒有 fork-and-flush。
- 保留條件：分數嚴格高於目前最佳，而且 Guard 通過；否則 `git revert`。
- 每輪的動作由 `autoresearch/step.sh` 執行：commit → Verify → Guard → 保留或 revert → 寫入 TSV。
- test set 在迴圈期間不使用；Guard 只計算它的雜湊值。
