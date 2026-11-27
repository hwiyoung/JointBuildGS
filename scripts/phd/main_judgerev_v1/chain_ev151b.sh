#!/bin/bash
# chain_ev151.sh 이어서: g15 에서 forward 파일 이름 때문에 멈춘 뒤(run_ev151.sh 에 연결 넣음) g15 -> g20.
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md
for s in g15_score_add1 g20_score_add2; do
  echo "- $(date -Iseconds): 151동 갈래 가 $s 시작(이어서)" >> $P
  GT_MEM=48g ./run_ev151.sh $s.py > $O/logs/ev151_$s.log 2>&1 || { echo "CHAIN FAIL $s"; echo "- $(date -Iseconds): 151동 갈래 가 $s 실패(logs/ev151_$s.log)" >> $P; exit 1; }
  echo "CHAIN DONE $s $(date -Iseconds)"; echo "- $(date -Iseconds): 151동 갈래 가 $s 끝" >> $P
done
echo CHAIN ALL DONE
