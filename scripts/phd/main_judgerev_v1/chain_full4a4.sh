#!/bin/bash
# 151동 기반 사슬 v4a4(2026-11-29 10:16): 4a3 을 바꿈 — 남은 j3c 구역을 j8 과 함께 바로 돌림(무거운 프로세스 둘). 값은 같음.
# 남은 j3c 둘과 j8 컨테이너 끝 -> 빠진 구역 j3c(한 프로세스, 있는 구역은 건너뜀) -> j4. 값은 같음. 끝나면 logs/full4a_chain.log 에 CHAIN ALL DONE / FAIL.
cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1; L=$O/logs/full4a_chain.log
fail(){ echo "CHAIN FAIL $1" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 $1 실패" >> $P; exit 1; }
echo "- $(date -Iseconds): 151동 사슬 j3c 남은 구역 시작(j8 과 함께)" >> $P
env JR_STAGE=full FAST_DIR=$F GT_MEM=32g GT_CPUS=60 GT_THREADS=60 JR_WORKERS=60 JR_OMP=1 RING_FAST=1 ./run.sh j3c_branchb_add1.py > $O/logs/full_j3c_3.log 2>&1 || fail "j3c 남은"
while [ -n "$(docker ps -q -f name=trusting_matsumoto)" ]; do sleep 30; done
grep -qE "Traceback|Killed" $O/logs/full_j3c_0.log $O/logs/full_j3c_2.log && fail "j3c 0·2"
grep -q "^D ALS" $O/logs/full_j8_0.log && ! grep -qE "Traceback|Error" $O/logs/full_j8_0.log || fail j8
echo "CHAIN DONE j8 + j3c 둘 $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 j8·j3c 둘 끝" >> $P
[ "$(ls $O/jr_full/branchb2/*.npz | wc -l)" -eq 22 ] || fail "j3c 구역 22개 아님"
echo "CHAIN DONE j3c $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 j3c 끝" >> $P
echo "- $(date -Iseconds): 151동 사슬 j4 시작" >> $P
env JR_STAGE=full FAST_DIR=$F GT_MEM=32g ./run.sh j4_targets.py > $O/logs/full_j4_0.log 2>&1 || fail j4
echo "CHAIN DONE j4 $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 j4 끝" >> $P
echo "CHAIN ALL DONE" >> $L
