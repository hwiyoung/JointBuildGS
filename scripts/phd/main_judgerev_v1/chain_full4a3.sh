#!/bin/bash
# 151동 기반 사슬 v4a3(2026-11-29 09:5x): 메모리 압박(호스트 PSI full 93 %)으로 j3c 셋 가운데 하나(구역 묶음 2)를 멈춤.
# 남은 j3c 둘과 j8 컨테이너 끝 -> 빠진 구역 j3c(한 프로세스, 있는 구역은 건너뜀) -> j4. 값은 같음. 끝나면 logs/full4a_chain.log 에 CHAIN ALL DONE / FAIL.
cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1; L=$O/logs/full4a_chain.log
fail(){ echo "CHAIN FAIL $1" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 $1 실패" >> $P; exit 1; }
for c in epic_mcnulty interesting_fermat trusting_matsumoto; do while [ -n "$(docker ps -q -f name=$c)" ]; do sleep 30; done; done
grep -qE "Traceback|Killed" $O/logs/full_j3c_0.log $O/logs/full_j3c_2.log && fail "j3c 0·2"
grep -q "^D ALS" $O/logs/full_j8_0.log && ! grep -qE "Traceback|Error" $O/logs/full_j8_0.log || fail j8
echo "CHAIN DONE j8 + j3c 둘 $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 j8·j3c 둘 끝" >> $P
echo "- $(date -Iseconds): 151동 사슬 j3c 남은 구역 시작" >> $P
env JR_STAGE=full FAST_DIR=$F GT_MEM=32g GT_CPUS=30 GT_THREADS=30 JR_WORKERS=30 JR_OMP=1 RING_FAST=1 ./run.sh j3c_branchb_add1.py > $O/logs/full_j3c_3.log 2>&1 || fail "j3c 남은"
[ "$(ls $O/jr_full/branchb2/*.npz | wc -l)" -eq 22 ] || fail "j3c 구역 22개 아님"
echo "CHAIN DONE j3c $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 j3c 끝" >> $P
echo "- $(date -Iseconds): 151동 사슬 j4 시작" >> $P
env JR_STAGE=full FAST_DIR=$F GT_MEM=32g ./run.sh j4_targets.py > $O/logs/full_j4_0.log 2>&1 || fail j4
echo "CHAIN DONE j4 $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 j4 끝" >> $P
echo "CHAIN ALL DONE" >> $L
