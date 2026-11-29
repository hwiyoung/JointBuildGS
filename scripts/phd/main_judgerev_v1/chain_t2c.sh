#!/bin/bash
# 묶음 타-2 사슬 v3(14:4x): j49 끝, 151동 표를 기다리지 않고 채점(10동 판 3 x 사전 정보 둘, 더한 두 동) -> j10 -> j50. 메모리는 감시로 봄.
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1
step(){ local n=$1; shift; echo "- $(date -Iseconds): 묶음 타-2 사슬 $n 시작" >> $P; env "$@" > $O/logs/t2_$n.log 2>&1 || { echo "CHAIN FAIL $n"; echo "- $(date -Iseconds): 묶음 타-2 사슬 $n 실패(logs/t2_$n.log)" >> $P; exit 1; }; echo "CHAIN DONE $n $(date -Iseconds)"; }
PL=("민감도 고리 ×0.67 판단" "민감도 고리 ×1.33 판단" "민감도 고리 ×2 판단")
step j5f_LoD2 EVAL_V=2 JR_PRIORS=LoD2 FAST_DIR=$F GT_MEM=31g GT_CPUS=30 GT_THREADS=30 ./run.sh j5f_eval.py "${PL[@]}"
step j5f_ALS EVAL_V=2 JR_PRIORS=ALS FAST_DIR=$F GT_MEM=31g GT_CPUS=30 GT_THREADS=30 ./run.sh j5f_eval.py "${PL[@]}"
step j5f_add EVAL_V=2 JR_SCOPE=add FAST_DIR=$F GT_MEM=31g GT_CPUS=30 GT_THREADS=30 ./run.sh j5f_eval.py "${PL[@]}"
step j10 GT_MEM=31g GT_THREADS=30 ./run.sh j10_obs.py
step j50 GT_MEM=31g J32_PROCS=3 ./run.sh j50_ring_tables.py
echo CHAIN ALL DONE
