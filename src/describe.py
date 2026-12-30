"""第 1 題：用原始資料產生描述性統計與互動式 HTML 報告。

用法：python src/describe.py --version v1.0
同一版本的報告已存在時會停止；改版請換版本號另存新檔。
"""
import argparse
import json
from datetime import datetime

import numpy as np
import pandas as pd

from common import COLUMNS, RAW, ROOT, SOURCE_COMMIT, TARGET, check_raw, write_json, write_text
from rules import RANGES, checks, out_of_range

# 直方圖的組距
BINS = {"age": 5, "cigsPerDay": 5, "totChol": 25, "sysBP": 10, "diaBP": 5, "BMI": 2, "heartRate": 5, "glucose": 20}


def r(x, n=2):
    return None if pd.isna(x) else round(float(x), n)


def missing_codes(raw):
    """用純文字讀入，找出所有代表遺漏的內容（空白、NA、特殊代碼、負數）。"""
    out = {}
    for c in raw:
        num = pd.to_numeric(raw[c], errors="coerce")
        out[c] = {
            "NA": int((raw[c] == "NA").sum()),
            "空白": int((raw[c].str.strip() == "").sum()),
            "其他非數值": int((num.isna() & (raw[c] != "NA") & (raw[c].str.strip() != "")).sum()),
            "負數": int((num < 0).sum()),
            "常見代碼 777/888/999/9999": int(num.isin([777, 888, 999, 9999]).sum()),
        }
    return out


def summary(df):
    """各欄摘要統計。"""
    rows = []
    for c, (zh, unit, kind) in COLUMNS.items():
        s = df[c]
        row = {"欄位": c, "名稱": zh, "單位": unit, "類型": kind, "有效": int(s.notna().sum()), "缺值": int(s.isna().sum())}
        if kind == "連續":
            q = s.quantile([0.25, 0.5, 0.75])
            row |= {"平均": r(s.mean()), "標準差": r(s.std()), "最小": r(s.min()), "Q1": r(q[0.25]),
                    "中位數": r(q[0.5]), "Q3": r(q[0.75]), "最大": r(s.max())}
        else:
            row["次數"] = {str(int(k)): int(v) for k, v in s.value_counts().sort_index().items()}
        rows.append(row)
    return rows


def by_outcome(df):
    """依 TenYearCHD 分組的分布，供下拉選單的分組圖使用。"""
    out = {}
    for c, (zh, unit, kind) in COLUMNS.items():
        if c == TARGET:
            continue
        s = df[c]
        if kind == "連續":
            w = BINS[c]
            edges = np.arange(np.floor(s.min() / w) * w, s.max() + w, w)
            cats = [f"{e:g}–{e + w:g}" for e in edges[:-1]]
            counts = [np.histogram(s[df[TARGET] == g].dropna(), edges)[0].tolist() for g in (0, 1)]
        else:
            levels = sorted(s.dropna().unique())
            cats = [f"{int(v)}" for v in levels]
            counts = [[int(((s == v) & (df[TARGET] == g)).sum()) for v in levels] for g in (0, 1)]
        stats = []
        for g in (0, 1):
            x = s[df[TARGET] == g]
            stats.append({"有效": int(x.notna().sum()), "缺值": int(x.isna().sum()), "平均": r(x.mean(), 3),
                          "標準差": r(x.std(), 3), "中位數": r(x.median())})
        out[c] = {"名稱": zh, "單位": unit, "類型": kind, "組別": cats, "次數": counts, "統計": stats}
    return out


def issues(df):
    """列出超出範圍、互相矛盾與極端的值；列號以第一筆資料為 1。"""
    found = []
    for c, m in out_of_range(df).items():
        lo, hi = RANGES[c]
        found.append({"檢查": f"{COLUMNS[c][0]} {c} 超出 {lo}–{hi}", "類別": "範圍", "筆數": int(m.sum()),
                      "判讀": "需人工判斷，見第 2 題" if m.any() else "無", "資料列": [int(i) + 1 for i in df.index[m]],
                      "數值": [r(v) for v in df.loc[m, c]]})
    for name, m, note in checks(df):
        found.append({"檢查": name, "類別": "矛盾或極端", "筆數": int(m.sum()), "判讀": note if m.any() else "未發現",
                      "資料列": [int(i) + 1 for i in df.index[m]], "數值": []})
    dup = df.duplicated()
    found.append({"檢查": "整列完全重複", "類別": "重複", "筆數": int(dup.sum()), "判讀": "未發現" if not dup.any() else "需檢查",
                  "資料列": [int(i) + 1 for i in df.index[dup]], "數值": []})
    return found


def main():
    ap = argparse.ArgumentParser(description="產生描述性統計報告")
    ap.add_argument("--version", required=True, help="報告版本，例如 v1.0")
    args = ap.parse_args()
    out = ROOT / "reports" / f"01_描述性統計報告_{args.version}.html"
    if out.exists():
        raise SystemExit(f"錯誤：{out.name} 已存在，改版請換版本號另存新檔。")

    digest = check_raw()
    raw = pd.read_csv(RAW, dtype=str, keep_default_na=False)
    df = pd.read_csv(RAW)
    data = {
        "資料": {"檔案": "data/framingham.csv", "SHA256": digest, "來源版本": SOURCE_COMMIT},
        "總覽": {"筆數": len(df), "欄數": df.shape[1], "缺值格數": int(df.isna().sum().sum()),
                 "完整列數": int(df.notna().all(axis=1).sum()), "CHD人數": int(df[TARGET].sum()),
                 "CHD比例": r(df[TARGET].mean(), 4)},
        "遺漏代碼": missing_codes(raw), "摘要": summary(df), "分組": by_outcome(df), "異常": issues(df),
    }
    write_json(ROOT / "results" / "01_describe.json", data)

    web = ROOT / "src" / "web"
    page = (web / "describe.html").read_text(encoding="utf-8")
    page = (page.replace("/*CSS*/", (web / "style.css").read_text(encoding="utf-8"))
            .replace("/*JS*/", (web / "charts.js").read_text(encoding="utf-8"))
            .replace("__VERSION__", args.version).replace("__TIME__", datetime.now().strftime("%Y-%m-%d %H:%M"))
            .replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
    write_text(out, page)
    t = data["總覽"]
    print(f"完成：{t['筆數']} 筆 × {t['欄數']} 欄，缺值 {t['缺值格數']} 格，完整列 {t['完整列數']} 筆，CHD 比例 {t['CHD比例']:.2%}")
    for i in data["異常"]:
        print(f"  {i['檢查']}：{i['筆數']} 筆 {i['數值'] or ''}")
    print(f"報告：{out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
