#!/bin/bash
# 151동 기반 사슬 v4a2(4a 를 바꿈, 2026-11-29): j3c 는 j8 결과를 쓰지 않으므로 j8(돌고 있는 컨테이너)과 함께 j3c 셋을 돌린다 -> 둘 끝 -> j4. 값은 같음.
# 사용: chain_full4a2.sh <FAST_DIR> <j8 컨테이너 이름>. 끝나면 logs/full4a_chain.log 에 CHAIN ALL DONE / CHAIN FAIL 을 적는다(4b 가 기다림).
cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1; J8=$2; L=$O/logs/full4a_chain.log
fail(){ echo "CHAIN FAIL $1" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 $1 실패" >> $P; exit 1; }
echo "- $(date -Iseconds): 151동 사슬 j3c(셋, j8 과 함께) 시작" >> $P
C="GT_MEM=28g GT_CPUS=30 GT_THREADS=30 JR_WORKERS=30 JR_OMP=1 RING_FAST=1"; pids=(); i=0
for TS in 6909_53361,6908_53359,6910_53360,6911_53362,6910_53359,6908_53358,6907_53360,6912_53362 6909_53360,6908_53360,6909_53362,6908_53361,6909_53358,6908_53362,6907_53359 6909_53359,6910_53361,6910_53362,6910_53363,6909_53363,6911_53363,6911_53361; do
  env JR_STAGE=full FAST_DIR=$F $C JR_TILES=$TS ./run.sh j3c_branchb_add1.py > $O/logs/full_j3c_$i.log 2>&1 & pids+=($!); i=$((i+1)); done
for p in "${pids[@]}"; do wait $p || fail j3c; done
[ "$(ls $O/jr_full/branchb2/*.npz | wc -l)" -eq 22 ] || fail "j3c 구역 22개 아님"
echo "CHAIN DONE j3c $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 j3c 끝" >> $P
while [ -n "$(docker ps -q -f name=$J8)" ]; do sleep 30; done
grep -q "^D ALS" $O/logs/full_j8_0.log && ! grep -qE "Traceback|Error" $O/logs/full_j8_0.log || fail j8
echo "CHAIN DONE j8 $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 j8 끝" >> $P
echo "- $(date -Iseconds): 151동 사슬 j4 시작" >> $P
env JR_STAGE=full FAST_DIR=$F GT_MEM=32g ./run.sh j4_targets.py > $O/logs/full_j4_0.log 2>&1 || fail j4
echo "CHAIN DONE j4 $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 j4 끝" >> $P
echo "CHAIN ALL DONE" >> $L
