"""資料品質規則：第 1 題（檢視）與第 2 題（清理）共用同一份，避免兩邊說法不一。

合理範圍是本專案自訂的寬鬆界線，用來挑出需要人工判斷的值，
並非引用臨床指引（文獻依據：未驗證）。超出範圍不等於一定錯誤。
"""

RANGES = {
    "age": (18, 100), "cigsPerDay": (0, 100), "totChol": (50, 500),
    "sysBP": (70, 260), "diaBP": (40, 150), "BMI": (12, 60),
    "heartRate": (30, 200), "glucose": (30, 500),
}


def out_of_range(df):
    """回傳超出合理範圍的 (欄位, 遮罩)。"""
    return {c: (df[c] < lo) | (df[c] > hi) for c, (lo, hi) in RANGES.items()}


def checks(df):
    """欄位間矛盾與極端值檢查：（說明, 遮罩, 判讀）。"""
    d = df
    high_bp = (d.sysBP >= 140) | (d.diaBP >= 90)
    return [
        ("目前吸菸但每日吸菸量缺值", (d.currentSmoker == 1) & d.cigsPerDay.isna(),
         "吸菸量的缺值全部出在吸菸者，不能補成 0"),
        ("目前吸菸但每日吸菸量為 0", (d.currentSmoker == 1) & (d.cigsPerDay == 0), "直接矛盾"),
        ("目前不吸菸但每日吸菸量大於 0", (d.currentSmoker == 0) & (d.cigsPerDay > 0), "直接矛盾"),
        ("舒張壓大於或等於收縮壓", d.diaBP >= d.sysBP, "生理上不可能"),
        ("服用降血壓藥但高血壓為 0", (d.BPMeds == 1) & (d.prevalentHyp == 0), "與欄位定義矛盾（服藥者應算高血壓）"),
        ("血壓達 140/90 但高血壓為 0", high_bp & (d.prevalentHyp == 0),
         "看似矛盾，但定義檔沒有寫出血壓切點與量測次數，無法判定哪一欄有誤"),
        ("血糖達 200 但糖尿病為 0", (d.diabetes == 0) & (d.glucose >= 200), "看似矛盾"),
        ("糖尿病為 1 但血糖低於 100", (d.diabetes == 1) & (d.glucose < 100), "可能是治療後的血糖，不算矛盾"),
        ("BMI 大於 50", d.BMI > 50, "極端但在合理範圍內"),
        ("心率大於或等於 140", d.heartRate >= 140, "極端但在合理範圍內"),
        ("血糖小於或等於 45", d.glucose <= 45, "極端但在合理範圍內"),
    ]
