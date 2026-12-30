"""評分程式：train 上的 5-fold 交叉驗證 AUC。建立後凍結，不可修改。

用法：python evaluate.py           只印出平均 AUC（供 autoresearch 讀取）
      python evaluate.py --detail  另外印出各折分數
只讀取 data/split/train.csv，不會碰到 test set。
"""
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

from model import build_model

TRAIN = Path(__file__).resolve().parent / "data" / "split" / "train.csv"
TARGET = "TenYearCHD"


def cv_scores():
    df = pd.read_csv(TRAIN)
    X, y = df.drop(columns=["資料列", TARGET]), df[TARGET]
    assert X.shape[1] == 15, "預測欄位應為 15 欄"
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=2026)
    scores = []
    for tr, va in folds.split(X, y):
        m = build_model().fit(X.iloc[tr], y.iloc[tr])
        scores.append(roc_auc_score(y.iloc[va], m.predict_proba(X.iloc[va])[:, 1]))
    return scores


if __name__ == "__main__":
    s = cv_scores()
    if "--detail" in sys.argv:
        print("各折 AUC：" + "、".join(f"{v:.6f}" for v in s))
    print(f"{sum(s) / len(s):.6f}")
