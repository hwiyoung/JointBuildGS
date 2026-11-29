#!/bin/bash
# 묶음 타-2 사슬(ⓑ 나 고리 점 수 문턱): j47 끝 -> j48 창 점 -> j49 조각(본값 = 설정 1 확인) -> [151동 4b 끝 기다림: 메모리] -> j5f 채점(10동 판 3 x 사전 정보 둘, 더한 두 동 판 3) -> j10 관측 -> j50 표.
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1; J47C=$2
while [ -n "$(docker ps -q -f name=$J47C)" ]; do sleep 30; done
grep -q "묶음 타-2 고리 점 수 다시 셈 끝: 본값 = 저장값 True" $P || { echo "CHAIN FAIL j47"; exit 1; }
step(){ local n=$1; shift; echo "- $(date -Iseconds): 묶음 타-2 사슬 $n 시작" >> $P; env "$@" > $O/logs/t2_$n.log 2>&1 || { echo "CHAIN FAIL $n"; echo "- $(date -Iseconds): 묶음 타-2 사슬 $n 실패(logs/t2_$n.log)" >> $P; exit 1; }; echo "CHAIN DONE $n $(date -Iseconds)"; }
step j48 GT_MEM=28g GT_CPUS=30 GT_THREADS=30 ./run.sh j48_newwin2.py
step j49 GT_MEM=31g GT_THREADS=30 ./run.sh j49_ring_pieces.py
grep -q '"base_equals_설정1_pieces": {[^}]*false' $O/logs/t2_j49.log && { echo "CHAIN FAIL j49 본값 다름"; exit 1; }
until grep -qE "CHAIN ALL DONE|CHAIN FAIL" $O/logs/full4b_chain.log; do sleep 30; done
PL=("민감도 고리 ×2/3 판단" "민감도 고리 ×4/3 판단" "민감도 고리 ×2 판단")
step j5f_LoD2 EVAL_V=2 JR_PRIORS=LoD2 FAST_DIR=$F GT_MEM=31g GT_CPUS=30 GT_THREADS=30 ./run.sh j5f_eval.py "${PL[@]}"
step j5f_ALS EVAL_V=2 JR_PRIORS=ALS FAST_DIR=$F GT_MEM=31g GT_CPUS=30 GT_THREADS=30 ./run.sh j5f_eval.py "${PL[@]}"
step j5f_add EVAL_V=2 JR_SCOPE=add FAST_DIR=$F GT_MEM=31g GT_CPUS=30 GT_THREADS=30 ./run.sh j5f_eval.py "${PL[@]}"
step j10 GT_MEM=31g GT_THREADS=30 ./run.sh j10_obs.py
step j50 GT_MEM=31g J32_PROCS=3 ./run.sh j50_ring_tables.py
echo CHAIN ALL DONE
