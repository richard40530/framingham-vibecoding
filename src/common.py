"""共用設定：路徑、欄位定義、原始檔完整性檢查。"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "framingham.csv"
# 下載當下計算的雜湊值；任何修改都會讓程式停止
RAW_SHA256 = "2c0e57dc0361b420becf1facec0a054af06c420eae0ae2faf0fdc8591fadb018"
SOURCE_COMMIT = "43cda49873de043c4f155e7cde17d6be9a196d0a"
TARGET = "TenYearCHD"

# 欄位：（中文名稱, 單位或編碼, 類型）；依 docs/ 內的欄位定義 PDF
COLUMNS = {
    "male": ("性別", "1 = 男、0 = 女", "類別"),
    "age": ("年齡", "歲", "連續"),
    "education": ("教育程度", "1 = 高中肄業、2 = 高中畢業/GED、3 = 大學肄業/職校、4 = 大學", "類別"),
    "currentSmoker": ("目前吸菸", "1 = 是、0 = 否", "類別"),
    "cigsPerDay": ("每日吸菸量", "支/日", "連續"),
    "BPMeds": ("服用降血壓藥", "1 = 是、0 = 否", "類別"),
    "prevalentStroke": ("曾中風", "1 = 是、0 = 否", "類別"),
    "prevalentHyp": ("高血壓", "1 = 是、0 = 否", "類別"),
    "diabetes": ("糖尿病", "1 = 是、0 = 否", "類別"),
    "totChol": ("總膽固醇", "mg/dL", "連續"),
    "sysBP": ("收縮壓", "mmHg", "連續"),
    "diaBP": ("舒張壓", "mmHg", "連續"),
    "BMI": ("身體質量指數", "kg/m²", "連續"),
    "heartRate": ("心率", "次/分", "連續"),
    "glucose": ("血糖", "mg/dL", "連續"),
    "TenYearCHD": ("10 年冠心病風險", "1 = 是、0 = 否", "類別"),
}

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_raw():
    """確認原始檔未被修改，否則中止。"""
    got = sha256(RAW)
    if got != RAW_SHA256:
        raise SystemExit(f"錯誤：原始檔雜湊值不符（{got}），可能已被修改，停止執行。")
    return got


def write_text(path, text):
    """一律以 UTF-8 與 LF 換行寫檔，讓不同系統重跑的結果一致。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path, obj):
    write_text(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
