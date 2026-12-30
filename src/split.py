"""第 3 題：依結果變項分層，切出 80% train 與 20% test，只需執行一次。

用法：python src/split.py
"""
import pandas as pd
from sklearn.model_selection import train_test_split

from common import ROOT, TARGET, sha256, write_json, write_text

SEED = 20261230
CLEAN = ROOT / "QC" / "framingham_clean_v1.csv"


def main():
    # 以純文字切分，保留每一格原本的寫法
    text = pd.read_csv(CLEAN, dtype=str, keep_default_na=False)
    text.insert(0, "資料列", range(1, len(text) + 1))
    train, test = train_test_split(text, test_size=0.2, random_state=SEED, stratify=text[TARGET])
    info = {"亂數種子": SEED, "來源": "QC/framingham_clean_v1.csv", "來源SHA256": sha256(CLEAN)}
    for name, part in (("train", train.sort_index()), ("test", test.sort_index())):
        path = ROOT / "data" / "split" / f"{name}.csv"
        write_text(path, part.to_csv(index=False, lineterminator="\n"))
        info[name] = {"筆數": len(part), "CHD人數": int((part[TARGET] == "1").sum()), "SHA256": sha256(path)}
        print(f"{name}：{len(part)} 筆，CHD {info[name]['CHD人數']} 人（{info[name]['CHD人數'] / len(part):.2%}）")
    write_json(ROOT / "results" / "03_split.json", info)


if __name__ == "__main__":
    main()
