#!/bin/bash
# 151동 갈래 가 판정 사슬(앞 작업 스크립트, GT_STAGE=full, 이 작업 ev151 폴더): v2 평가 사슬 끝 -> g4 ① -> g5 ② -> g6 ③ -> g8 채점 -> g14 높이 -> g15 judge4 -> g20 judge4_v2.
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md
until grep -qE "ALL DONE|FAIL" $O/logs/chain_v2eval.log 2>/dev/null; do sleep 60; done
for s in g4_step1 g5_step2 g6_step3 g8_score g14_heights g15_score_add1 g20_score_add2; do
  echo "- $(date -Iseconds): 151동 갈래 가 $s 시작" >> $P
  GT_MEM=48g ./run_ev151.sh $s.py > $O/logs/ev151_$s.log 2>&1 || { echo "CHAIN FAIL $s"; echo "- $(date -Iseconds): 151동 갈래 가 $s 실패(logs/ev151_$s.log)" >> $P; exit 1; }
  echo "CHAIN DONE $s $(date -Iseconds)"; echo "- $(date -Iseconds): 151동 갈래 가 $s 끝" >> $P
done
echo CHAIN ALL DONE
