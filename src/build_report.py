"""第 4 題：把 results/ 與 autoresearch/ 的輸出整理成最終互動網頁報告。

用法：python src/build_report.py --version v1.0 [--repo https://github.com/帳號/專案]
報告中的數字全部由結果檔帶入，不手動輸入。
沒有指定 --repo 時會讀取 git remote；都沒有的話，程式連結指向本機檔案。
"""
import argparse
import ast
import csv
import json
import re
import subprocess
from datetime import datetime

from common import ROOT, check_raw, sha256, write_text


def git(*a):
    p = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return p.stdout.strip() if p.returncode == 0 else ""


def load(name):
    return json.loads((ROOT / "results" / name).read_text(encoding="utf-8"))


def source(path, func, repo, commit):
    """找出函式目前的起訖行號，並擷取程式碼片段，避免行號寫死後過期。"""
    text = (ROOT / path).read_text(encoding="utf-8")
    node = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == func)
    a, b = node.lineno, node.end_lineno
    if repo:
        if git("status", "--porcelain", "--", path):
            raise SystemExit(f"錯誤：{path} 有未 commit 的修改，GitHub 行號會對不上。")
        url = f"{repo}/blob/{commit}/{path}#L{a}-L{b}"
    else:
        url = f"../{path}"
    return {"檔案": path, "函式": func, "起": a, "迄": b, "網址": url, "程式碼": "\n".join(text.splitlines()[a - 1:b])}


def read_tsv(path):
    lines = [x for x in path.read_text(encoding="utf-8").splitlines() if not x.startswith("#")]
    return list(csv.DictReader(lines, delimiter="\t"))


def rounds():
    """讀取 autoresearch 各輪分數與分折分數。"""
    d = ROOT / (ROOT / "autoresearch" / "CURRENT").read_text(encoding="utf-8").strip()
    folds = {f["iteration"]: [float(f[f"fold{k}"]) for k in range(1, 6)] for f in read_tsv(d / "folds.tsv")}
    out = []
    for r in read_tsv(d / "loop-results.tsv"):
        fs, score = folds[r["iteration"]], float(r["metric"])
        assert abs(sum(fs) / 5 - score) < 2e-6, "分折平均與紀錄的分數不一致"
        out.append({"輪次": int(r["iteration"]), "commit": r["commit"], "分數": score, "狀態": r["status"],
                    "說明": r["description"], "分折": fs})
    return d.relative_to(ROOT).as_posix(), out


def conclusions(D, C, R, T, coef):
    """各圖結論；數字一律由結果檔帶入。"""
    miss = {r["欄位"]: r["缺值"] for r in D["摘要"]}
    base, best = R[0], max(R, key=lambda r: r["分數"])
    lo, hi = T["CI95_DeLong"]
    zero = [n for n, c in coef if c == 0]
    top = coef[0]
    wins = sum(a > b for a, b in zip(best["分折"], base["分折"]))
    cal = T["校準"]
    return {
        "miss": f"缺值共 {D['總覽']['缺值格數']} 格，血糖占 {miss['glucose']} 格，超過一半。只留完整列會少掉 {D['總覽']['筆數'] - D['總覽']['完整列數']} 筆，所以不刪列。",
        "issue": f"真正超出合理範圍的只有 {sum(i['筆數'] for i in D['異常'] if i['類別'] == '範圍')} 格；沒有發現直接矛盾的欄位，其餘項目看似可疑但無法判定有誤。",
        "clean": f"只有總膽固醇多了 {C['改為缺值格數']} 格缺值，其他欄位不變。完整列由 {C['完整列數']['清理前']:,} 變成 {C['完整列數']['清理後']:,}，筆數維持 {C['筆數']['清理後']:,}。",
        "rounds": f"{len(R) - 1} 輪中保留 {sum(r['狀態'] == 'keep' for r in R)} 輪，最佳是第 {best['輪次']} 輪。CV AUC 由 {base['分數']:.4f} 升到 {best['分數']:.4f}，只增加 {best['分數'] - base['分數']:.4f}。",
        "folds": f"最佳模型 5 折的 AUC 介於 {min(best['分折']):.3f}–{max(best['分折']):.3f}，折間差異遠大於 {best['分數'] - base['分數']:.4f} 的提升；5 折中有 {wins} 折高於基準。不能說新模型明顯優於基準。",
        "roc": f"test AUC 為 {T['AUC']:.4f}，95% CI {lo:.4f}–{hi:.4f}。區間不含 0.5，模型有中等的區分能力；test 只有 {T['CHD人數']} 個事件，所以區間偏寬。",
        "cal": f"預測風險最高的一組，平均預測 {cal[-1][0]:.1%}，實際發生 {cal[-1][1]:.1%}；最低的一組預測 {cal[0][0]:.1%}，實際 {cal[0][1]:.1%}。每組只有 {min(q[2] for q in cal)}–{max(q[2] for q in cal)} 人，單一組的起伏不宜過度解讀。",
        "coef": f"係數最大的是 {top[0]}（{top[1]:.2f}）。L1 把 {len(zero)} 個特徵的係數壓到 0。變項彼此相關，係數為 0 不代表和冠心病無關，也不能解讀成因果。",
    }


def main():
    ap = argparse.ArgumentParser(description="產生最終互動網頁報告")
    ap.add_argument("--version", required=True)
    ap.add_argument("--repo", default="")
    args = ap.parse_args()
    out = ROOT / "reports" / f"04_最終互動報告_{args.version}.html"
    if out.exists():
        raise SystemExit(f"錯誤：{out.name} 已存在，改版請換版本號另存新檔。")
    check_raw()
    remote = args.repo or git("remote", "get-url", "origin")
    m = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", remote)
    repo = f"https://github.com/{m.group(1)}" if m else ""
    commit = git("rev-parse", "HEAD")

    D, C, T, S, coef = (load(f) for f in ("01_describe.json", "02_clean.json", "03_test.json", "03_split.json", "03_coefficients.json"))
    assert C["清理檔SHA256"] == S["來源SHA256"] == sha256(ROOT / "QC" / "framingham_clean_v1.csv"), "清理檔與切分來源不一致"
    assert T["model.py SHA256"] == sha256(ROOT / "model.py"), "model.py 在 test 評估後被改過"
    folder, R = rounds()
    src = {k: source(p, f, repo, commit) for k, (p, f) in {
        "miss": ("src/describe.py", "summary"), "dist": ("src/describe.py", "by_outcome"), "issue": ("src/rules.py", "checks"),
        "clean": ("src/clean.py", "main"), "rounds": ("evaluate.py", "cv_scores"), "folds": ("evaluate.py", "cv_scores"),
        "roc": ("src/final_test.py", "report"), "cal": ("src/final_test.py", "report"), "coef": ("src/explain.py", "coefficients"),
    }.items()}
    data = {"描述": D, "清理": C, "切分": S, "輪次": R, "輪次資料夾": folder, "test": T, "係數": coef,
            "結論": conclusions(D, C, R, T, coef), "來源": src, "repo": repo}
    web = ROOT / "src" / "web"
    page = (web / "final.html").read_text(encoding="utf-8")
    page = (page.replace("/*CSS*/", (web / "style.css").read_text(encoding="utf-8"))
            .replace("/*JS*/", (web / "charts.js").read_text(encoding="utf-8"))
            .replace("__VERSION__", args.version).replace("__TIME__", datetime.now().strftime("%Y-%m-%d %H:%M"))
            .replace("__COMMIT__", commit[:7])
            .replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
    write_text(out, page)
    print(f"報告：{out.relative_to(ROOT)}")
    print(f"程式連結：{repo or '尚無 GitHub 網址，暫時指向本機檔案'}")


if __name__ == "__main__":
    main()
