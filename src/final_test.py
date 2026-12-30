"""第 3 題：選定最終模型後，在 test set 上評估一次。

用法：python src/final_test.py              只能跑一次；結果已存在就停止
      python src/final_test.py --recompute  不讀 test set，用存下的預測值重算 AUC 與 CI
      python src/final_test.py --reproduce  供評分者重跑：完整重做並比對是否與存檔相同，不改寫結果
"""
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm, rankdata
from sklearn.metrics import roc_auc_score, roc_curve

from common import ROOT, TARGET, sha256, write_json, write_text

sys.path.insert(0, str(ROOT))
OUT = ROOT / "results" / "03_test.json"
PRED = ROOT / "results" / "03_test_predictions.csv"
N_BOOT, SEED = 2000, 20261230


def delong_ci(y, p):
    """DeLong 法的 AUC 95% 信賴區間（主要報告值）。"""
    pos, neg = p[y == 1], p[y == 0]
    m, n = len(pos), len(neg)
    ranks = rankdata(np.r_[pos, neg])
    v10 = (ranks[:m] - rankdata(pos)) / n
    v01 = 1 - (ranks[m:] - rankdata(neg)) / m
    auc = v10.mean()
    half = norm.ppf(0.975) * np.sqrt(v10.var(ddof=1) / m + v01.var(ddof=1) / n)
    return auc, auc - half, auc + half


def bootstrap_ci(y, p):
    """分層 bootstrap 百分位法，用來核對 DeLong 的結果。"""
    rng = np.random.default_rng(SEED)
    pos, neg = p[y == 1], p[y == 0]
    lab = np.r_[np.ones(len(pos)), np.zeros(len(neg))]
    a = [roc_auc_score(lab, np.r_[rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]) for _ in range(N_BOOT)]
    return np.percentile(a, [2.5, 97.5])


def report(y, p):
    auc, lo, hi = delong_ci(y, p)
    blo, bhi = bootstrap_ci(y, p)
    assert abs(auc - roc_auc_score(y, p)) < 1e-12, "DeLong 與 scikit-learn 的 AUC 不一致"
    fpr, tpr, _ = roc_curve(y, p)
    # 依預測機率十等分，比較預測與實際發生率
    q = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False)
    cal = pd.DataFrame({"q": q, "p": p, "y": y}).groupby("q").agg(預測=("p", "mean"), 實際=("y", "mean"), 人數=("y", "size"))
    return {
        "筆數": len(y), "CHD人數": int(y.sum()), "AUC": round(float(auc), 4),
        "CI95_DeLong": [round(float(lo), 4), round(float(hi), 4)],
        "CI95_bootstrap": [round(float(blo), 4), round(float(bhi), 4)],
        "ROC": [[round(float(a), 4), round(float(b), 4)] for a, b in zip(fpr, tpr)],
        "校準": [[round(float(r.預測), 4), round(float(r.實際), 4), int(r.人數)] for r in cal.itertuples()],
    }


def run():
    from model import build_model
    split = ROOT / "data" / "split"
    tr, te = pd.read_csv(split / "train.csv"), pd.read_csv(split / "test.csv")
    drop = ["資料列", TARGET]
    p = build_model().fit(tr.drop(columns=drop), tr[TARGET]).predict_proba(te.drop(columns=drop))[:, 1]
    return pd.DataFrame({"資料列": te["資料列"], "y": te[TARGET], "p": np.round(p, 8)})


def main():
    if "--recompute" in sys.argv or "--reproduce" in sys.argv:
        import json
        d = run() if "--reproduce" in sys.argv else pd.read_csv(PRED)
        old = json.loads(OUT.read_text(encoding="utf-8"))
        new = report(d.y.to_numpy(), d.p.to_numpy())
        same = all(new[k] == old[k] for k in new)
        print(f"AUC {new['AUC']}，95% CI {new['CI95_DeLong']}；與存檔{'相同' if same else '不同'}")
        raise SystemExit(0 if same else 1)
    if OUT.exists():
        raise SystemExit("停止：test set 已評估過一次，不可重複使用。")
    d = run()
    write_text(PRED, d.to_csv(index=False, lineterminator="\n"))
    res = report(d.y.to_numpy(), d.p.to_numpy()) | {"model.py SHA256": sha256(ROOT / "model.py")}
    write_json(OUT, res)
    print(f"test set：{res['筆數']} 筆，CHD {res['CHD人數']} 人")
    print(f"AUC {res['AUC']}，95% CI {res['CI95_DeLong']}（DeLong）；{res['CI95_bootstrap']}（bootstrap 核對）")


if __name__ == "__main__":
    main()
