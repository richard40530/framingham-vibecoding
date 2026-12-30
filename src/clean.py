"""第 2 題：依第 1 題的發現清理資料，另存到 QC/，不動原始檔。

用法：python src/clean.py
輸出：QC/framingham_clean_v1.csv、QC/逐格修改明細.csv、QC/資料修改紀錄.md、results/02_clean.json
"""
import csv
import io

import pandas as pd

from common import COLUMNS, RAW, RAW_SHA256, ROOT, check_raw, sha256, write_json, write_text
from rules import checks, out_of_range

# 超出合理範圍的值逐格決定。鍵為 (資料列, 欄位)，資料列以第一筆資料為 1。
# 理由只根據輸入欄位，不使用結果變項 TenYearCHD。
DECISIONS = {
    (1112, "totChol"): ("改為缺值", "600 遠高於第三高的 464，中間完全沒有資料，也沒有第二次量測可佐證"),
    (3161, "totChol"): ("改為缺值", "696 是全體最高，與第三高的 464 相差 232，也沒有第二次量測可佐證"),
    (482, "sysBP"): ("保留", "同列舒張壓 135、BMI 38.82、高血壓為 1，彼此一致，較像真實的極高血壓"),
}


def main():
    check_raw()
    # 以純文字讀入，沒有修改的格子會原封不動保留原本寫法
    text = pd.read_csv(RAW, dtype=str, keep_default_na=False)
    before = pd.read_csv(RAW)
    clean = text.copy()
    detail = []

    # 1. NA 統一改成空白格：值沒有變，只是換成標準的缺值寫法
    for c in text:
        for i in text.index[text[c] == "NA"]:
            detail.append([i + 1, c, "NA", "", "缺值寫法統一", "原本就是遺漏，不補值；推估留到建模時在訓練折內進行"])
            clean.loc[i, c] = ""

    # 2. 超出合理範圍的值：必須逐格有人工決定，否則停止
    judged = []
    for c, mask in out_of_range(before).items():
        for i in before.index[mask]:
            key = (i + 1, c)
            if key not in DECISIONS:
                raise SystemExit(f"錯誤：資料列 {i + 1} 的 {c} = {text.loc[i, c]} 超出範圍，但沒有處理決定。")
            action, why = DECISIONS[key]
            judged.append([i + 1, c, text.loc[i, c], action, why])
            if action == "改為缺值":
                detail.append([i + 1, c, text.loc[i, c], "", "不合理值改為缺值", why])
                clean.loc[i, c] = ""
    if len(judged) != len(DECISIONS):
        raise SystemExit("錯誤：處理決定與實際超出範圍的值不一致。")

    out = ROOT / "QC" / "framingham_clean_v1.csv"
    write_text(out, clean.to_csv(index=False, lineterminator="\n"))
    order = {c: k for k, c in enumerate(text.columns)}
    detail.sort(key=lambda d: (d[0], order[d[1]]))
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["資料列", "欄位", "原值", "新值", "類型", "理由"])
    w.writerows(detail)
    # 加上 BOM，讓 Excel 正確顯示中文
    write_text(ROOT / "QC" / "逐格修改明細.csv", "\ufeff" + buf.getvalue())

    # 3. 驗證：重新讀檔，逐格比對差異是否與明細完全一致
    after = pd.read_csv(out)
    diff = {(i + 1, c) for c in text for i in text.index[text[c] != clean[c]]}
    assert after.shape == before.shape, "筆數或欄數改變"
    assert diff == {(d[0], d[1]) for d in detail}, "明細與實際差異不一致"
    changed = [d for d in detail if d[4] == "不合理值改為缺值"]
    assert int(after.isna().sum().sum()) == int(before.isna().sum().sum()) + len(changed), "缺值數不一致"
    assert sha256(RAW) == RAW_SHA256, "原始檔被改動"

    res = {
        "筆數": {"清理前": len(before), "清理後": len(after)},
        "完整列數": {"清理前": int(before.notna().all(axis=1).sum()), "清理後": int(after.notna().all(axis=1).sum())},
        "缺值格數": {"清理前": int(before.isna().sum().sum()), "清理後": int(after.isna().sum().sum())},
        "各欄缺值": {c: [int(before[c].isna().sum()), int(after[c].isna().sum())] for c in before},
        "totChol": {k: [round(float(getattr(x.totChol, f)()), 2) for x in (before, after)]
                    for k, f in {"平均": "mean", "標準差": "std", "中位數": "median", "最大": "max"}.items()},
        "判斷": [dict(zip(["資料列", "欄位", "原值", "處理", "理由"], j)) for j in judged],
        "寫法統一格數": len(detail) - len(changed), "改為缺值格數": len(changed), "清理檔SHA256": sha256(out),
    }
    write_json(ROOT / "results" / "02_clean.json", res)
    write_text(ROOT / "QC" / "資料修改紀錄.md", record(res, before))
    print(f"完成：{len(after)} 筆；完整列 {res['完整列數']['清理前']} → {res['完整列數']['清理後']}；"
          f"缺值 {res['缺值格數']['清理前']} → {res['缺值格數']['清理後']}；實際改值 {len(changed)} 格")
    print(f"清理檔 SHA-256：{res['清理檔SHA256']}")


def record(res, before):
    """產生資料修改紀錄，數字全部由程式帶入。"""
    L = ["# 資料修改紀錄", "", "由 `src/clean.py` 產生，請勿手動修改。", "",
         "- 輸入：`data/framingham.csv`（未修改）", "- 輸出：`QC/framingham_clean_v1.csv`", "- 每一格的修改：`QC/逐格修改明細.csv`", "",
         "## 清理前後比較", "", "| 項目 | 清理前 | 清理後 |", "|---|---:|---:|"]
    L += [f"| {k} | {res[k]['清理前']:,} | {res[k]['清理後']:,} |" for k in ("筆數", "完整列數", "缺值格數")]
    L += [f"| totChol {k} | {v[0]} | {v[1]} |" for k, v in res["totChol"].items()]
    L += ["", "資料列 3161 原本就缺 education，所以改掉 2 格只讓完整列少 1 筆。", "",
          "## 超出合理範圍的值", "", "處理理由只根據輸入欄位，不使用結果變項。", "",
          "| 資料列 | 欄位 | 原值 | 處理 | 理由 |", "|---:|---|---:|---|---|"]
    L += [f"| {j['資料列']} | {j['欄位']} | {j['原值']} | {j['處理']} | {j['理由']} |" for j in res["判斷"]]
    L += ["", "嚴重高血脂的人確實可能超過 500 mg/dL，所以這 2 格改為缺值是保守判斷，不是確認有誤。", "",
          "## 遺漏值", "", f"- 原有的 {res['寫法統一格數']} 格 `NA` 改寫成空白格，意義不變，**沒有補值**。",
          "- 不刪除有缺值的列，避免樣本變少，也避免只留下資料完整的人。",
          "- 缺值推估放到第 3 題，在 train 的訓練折內進行，以免 test 的資訊外洩。",
          "- cigsPerDay 的缺值全部是吸菸者，不補 0。", "",
          "## 檢查後保留的可疑值", "", "| 檢查 | 筆數 | 保留理由 |", "|---|---:|---|"]
    keep = {"目前吸菸但每日吸菸量缺值": "維持缺值，建模時推估"}
    for name, m, note in checks(before):
        if m.any():
            L.append(f"| {name} | {int(m.sum())} | {keep.get(name, note)} |")
    L += ["", f"## 欄位", "", "、".join(COLUMNS) + " 共 16 欄，名稱與順序都沒有變。", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
