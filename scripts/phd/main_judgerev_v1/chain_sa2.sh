#!/bin/bash
# 사-2 사슬: 갈래 나 10동 11구역 끝 -> j3c -> 더한 건물 j3·j3c -> j4 -> j5 -> j6. 각 단계 로그 logs/<단계>.log, 실패하면 멈춤.
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md
until [ $(ls $O/jr/branchb/*.npz 2>/dev/null | wc -l) -ge 11 ]; do sleep 60; done; sleep 30
step(){ echo "- $(date -Iseconds): 사슬 $1 시작" >> $P; env $2 ./run.sh $1 > $O/logs/chain_${3}.log 2>&1 || { echo "CHAIN FAIL $3"; echo "- $(date -Iseconds): 사슬 $3 실패" >> $P; exit 1; }; echo "CHAIN DONE $3"; }
step j3c_branchb_add1.py "" j3c
step j3_branchb.py "JR_PART=add" j3add
step j3c_branchb_add1.py "JR_PART=add" j3cadd
step j4_targets.py "" j4
step j5_eval.py "" j5
step j6_tables.py "" j6
echo CHAIN ALL DONE
