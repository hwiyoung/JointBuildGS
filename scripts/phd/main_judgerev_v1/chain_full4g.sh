#!/bin/bash
# 151동 사슬 v4g(14:0x): 4f 의 뒤 차례를 줄임 — 이어 쓰기 컨테이너 끝 -> j10 관측과 j31 솎기를 함께(서로 기대지 않음) -> j32 표(프로세스 셋). 값은 같음.
cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1; L=$O/logs/full4c_chain.log
fail(){ echo "CHAIN FAIL $1" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 $1 실패" >> $P; exit 1; }
for c in $2; do while [ -n "$(docker ps -q -f name=$c)" ]; do sleep 20; done; done
grep -qaE "Traceback|Killed" $O/logs/full_j5fcat_LoD2.log $O/logs/full_j5fcat_ALS.log && fail j5fcat
[ "$(ls $O/jr_full/eval_v2/*__*.npz | wc -l)" -eq 12 ] || fail "채점 판 12개 아님"
echo "CHAIN DONE j5fcat $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 이어 쓰기 끝, j10·j31 함께 시작" >> $P
env JR_STAGE=full FAST_DIR=$F GT_MEM=32g GT_THREADS=30 ./run.sh j10_obs.py > $O/logs/full_j10.log 2>&1 & a=$!
env JR_STAGE=full FAST_DIR=$F GT_MEM=32g GT_THREADS=30 ./run.sh j31_thin.py > $O/logs/full_j31.log 2>&1 & b=$!
wait $a || fail j10; echo "CHAIN DONE j10 $(date -Iseconds)" | tee -a $L; wait $b || fail j31; echo "CHAIN DONE j31 $(date -Iseconds)" | tee -a $L
echo "- $(date -Iseconds): 151동 사슬 j32 시작" >> $P
env JR_STAGE=full FAST_DIR=$F GT_MEM=32g GT_THREADS=30 J32_PROCS=3 ./run.sh j32_tables_v6.py > $O/logs/full_j32.log 2>&1 || fail j32
echo "CHAIN DONE j32 $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 j32 끝" >> $P
echo "CHAIN ALL DONE" >> $L
