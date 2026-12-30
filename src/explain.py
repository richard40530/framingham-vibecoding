"""第 3 題：列出最終模型的標準化係數（只用 train 訓練，不碰 test set）。

用法：python src/explain.py
"""
import sys

import pandas as pd

from common import ROOT, TARGET, write_json

sys.path.insert(0, str(ROOT))


def coefficients():
    from model import build_model
    tr = pd.read_csv(ROOT / "data" / "split" / "train.csv")
    m = build_model().fit(tr.drop(columns=["資料列", TARGET]), tr[TARGET])
    names = [n.split("__")[-1] for n in m[1].get_feature_names_out()]
    return sorted(([n, round(float(c), 4)] for n, c in zip(names, m[-1].coef_[0])), key=lambda t: -abs(t[1]))


if __name__ == "__main__":
    rows = coefficients()
    write_json(ROOT / "results" / "03_coefficients.json", rows)
    print("\n".join(f"{n}\t{c}" for n, c in rows))
