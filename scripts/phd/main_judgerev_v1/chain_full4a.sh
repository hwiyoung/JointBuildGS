#!/bin/bash
# 151동 기반 사슬 v4a(묶음 카 정의로 151동, 2026-11-29): j8(덧붙임 1 갈래 가) -> j3c 넷(갈래 나, 구역 나눔, 빠른 고리) -> j4(조각). chain_full3 의 앞 부분과 같은 값.
# 사용: chain_full4a.sh <FAST_DIR>
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1
par(){ local name=$1; shift; local pids=(); local i=0
  while [ $# -gt 0 ]; do local envs=$1; shift; env JR_STAGE=full FAST_DIR=$F $envs nice -n 19 ./run.sh ${SCRIPT} > $O/logs/full_${name}_$i.log 2>&1 & pids+=($!); i=$((i+1)); done
  for p in "${pids[@]}"; do wait $p || { echo "CHAIN FAIL $name"; echo "- $(date -Iseconds): 151동 사슬 $name 실패(logs/full_${name}_*.log)" >> $P; exit 1; }; done
  echo "CHAIN DONE $name $(date -Iseconds)"; echo "- $(date -Iseconds): 151동 사슬 $name 끝" >> $P; }
echo "- $(date -Iseconds): 151동 사슬 j8 시작" >> $P
SCRIPT=j8_branchA_add1.py par j8 "GT_MEM=32g"
echo "- $(date -Iseconds): 151동 사슬 j3c(넷) 시작" >> $P
C="GT_MEM=28g GT_CPUS=30 GT_THREADS=30 JR_WORKERS=30 JR_OMP=1 RING_FAST=1"
SCRIPT=j3c_branchb_add1.py par j3c \
  "$C JR_TILES=6909_53361,6910_53362,6910_53363,6910_53359,6911_53361" \
  "$C JR_TILES=6909_53359,6908_53359,6911_53362,6909_53358,6908_53362" \
  "$C JR_TILES=6909_53360,6910_53360,6908_53361,6909_53363,6908_53358" \
  "$C JR_TILES=6908_53360,6910_53361,6909_53362,6911_53363,6907_53359,6907_53360,6912_53362"
[ "$(ls $O/jr_full/branchb2/*.npz | wc -l)" -eq 22 ] || { echo "CHAIN FAIL j3c tiles"; echo "- $(date -Iseconds): 151동 j3c 구역 22개 아님" >> $P; exit 1; }
echo "- $(date -Iseconds): 151동 사슬 j4 시작" >> $P
SCRIPT=j4_targets.py par j4 "GT_MEM=32g"
echo CHAIN ALL DONE
