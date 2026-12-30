#!/usr/bin/env bash
# 執行一輪：bash autoresearch/step.sh <輪次> "<這輪改了什麼>"（第 0 輪為基準，不 commit）
set -u
export PYTHONIOENCODING=utf-8  # evaluate.py 已凍結，由這裡統一輸出編碼
cd "$(dirname "$0")/.."
D=$(cat autoresearch/CURRENT); T=$D/loop-results.tsv; N=$1; DESC=$2
best=$(awk -F'\t' '$8=="baseline"||$8=="keep"{b=$4} END{print b}' "$T")
if [ "$N" != 0 ]; then
  if git diff --quiet -- model.py; then echo "model.py 沒有變動，停止"; exit 1; fi
  git commit -qm "experiment: 第 $N 輪 $DESC" -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>" -- model.py
fi
sha=$(git rev-parse --short HEAD)
out=$(python evaluate.py --detail 2>"$D/stderr.tmp"); ok=$?
score=$(echo "$out" | tail -1)
if python src/guard.py; then g=pass; else g=fail; fi
if [ "$N" = 0 ]; then st=baseline; delta=0.0
elif [ $ok != 0 ]; then st=crash; score=-; delta=-; tail -3 "$D/stderr.tmp"
else
  delta=$(awk "BEGIN{printf \"%+.6f\", $score-$best}")
  if [ $g = pass ] && awk "BEGIN{exit !($score>$best)}"; then st=keep; else st=discard; fi
fi
rm -f "$D/stderr.tmp"
printf '%s\t%s\t%s\t%s\t%s\t%s\t-\t%s\t%s\n' "$N" "$(date +%FT%T)" "$sha" "$score" "$delta" "$g" "$st" "$DESC" >> "$T"
[ $ok = 0 ] && echo "$out" | head -1 | sed "s/各折 AUC：/$N\t/; s/、/\t/g" >> "$D/folds.tsv"
if [ "$st" = discard ] || [ "$st" = crash ]; then git revert --no-edit HEAD >/dev/null; fi
echo "第 $N 輪 $st：$score（與目前最佳相差 $delta）｜$DESC"
