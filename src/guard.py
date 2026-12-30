"""autoresearch 的 Guard：每輪都要通過，否則該輪放棄。

檢查：1. 自凍結標籤 eval-frozen 以來，程式與資料只有 model.py 變動
      2. train / test 檔的雜湊值沒有改變（只計算雜湊，不解析內容）
      3. model.py 沒有讀取任何檔案，也沒有提到 test set
"""
import json
import re
import subprocess

from common import ROOT, check_raw, sha256


def main():
    check_raw()
    out = subprocess.run(["git", "diff", "--name-only", "eval-frozen", "--", ".", ":!autoresearch", ":!logs"],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout.split()
    extra = [f for f in out if f != "model.py"]
    if extra:
        raise SystemExit(f"未通過：model.py 以外的檔案有變動：{extra}")
    info = json.loads((ROOT / "results" / "03_split.json").read_text(encoding="utf-8"))
    for part in ("train", "test"):
        if sha256(ROOT / "data" / "split" / f"{part}.csv") != info[part]["SHA256"]:
            raise SystemExit(f"未通過：{part}.csv 有變動")
    code = (ROOT / "model.py").read_text(encoding="utf-8")
    if re.search(r"read_csv|open\(|Path\(|\.csv|test\.csv|TenYearCHD", code):
        raise SystemExit("未通過：model.py 不可讀取檔案或接觸結果變項")
    print("通過")


if __name__ == "__main__":
    main()
