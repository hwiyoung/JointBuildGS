#!/bin/bash
# v2 평가 사슬: 더한 건물 v1 평가 끝 -> v2 10동(j5f EVAL_V=2) -> v2 더한 건물 -> j6(v2) . 실패하면 멈춤.
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1
while [ -n "$(docker ps -q -f name=serene_dijkstra)" ]; do sleep 30; done
step(){ echo "- $(date -Iseconds): v2 사슬 $3 시작" >> $P; env $2 FAST_DIR=$F GT_MEM=40g ./run.sh $1 > $O/logs/v2_${3}.log 2>&1 || { echo "CHAIN FAIL $3"; echo "- $(date -Iseconds): v2 사슬 $3 실패" >> $P; exit 1; }; echo "CHAIN DONE $3"; }
step j5f_eval.py "EVAL_V=2" eval10
step j6_tables.py "EVAL_V=2" tables
echo CHAIN ALL DONE
