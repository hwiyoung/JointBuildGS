#!/bin/bash
# 151동 뒤 사슬 v3(chain_full2 의 j8 다음부터, 값은 같고 차례만 나눔): j8 컨테이너 끝 -> j3c 넷(구역 나눔, 빠른 고리) -> j4 -> j5f 넷(사전 정보 둘 x 지역 둘) -> 사전 정보마다 이어 쓰기 -> j6.
# 사용: chain_full3.sh <FAST_DIR> <j8 컨테이너 이름>
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1; J8=$2
DOCS=../../../docs/experiments/phd/main_judgerev_v1/full/tables
while [ -n "$(docker ps -q -f name=$J8)" ]; do sleep 30; done
{ [ -f $DOCS/사1/checks_add1.json ] && [ $DOCS/사1/checks_add1.json -nt $O/logs/full_j2.log ] && ! grep -qE "Traceback|Error" $O/logs/full_j8.log; } || { echo "CHAIN FAIL j8"; echo "- $(date -Iseconds): 151동 j8 실패 또는 점검 파일 없음(logs/full_j8.log)" >> $P; exit 1; }
echo "CHAIN DONE j8 $(date -Iseconds)"; echo "- $(date -Iseconds): 151동 사슬 j8 끝" >> $P
par(){ local name=$1; shift; local pids=(); local i=0
  while [ $# -gt 0 ]; do local envs=$1; shift; env JR_STAGE=full FAST_DIR=$F $envs ./run.sh ${SCRIPT} > $O/logs/full_${name}_$i.log 2>&1 & pids+=($!); i=$((i+1)); done
  for p in "${pids[@]}"; do wait $p || { echo "CHAIN FAIL $name"; echo "- $(date -Iseconds): 151동 사슬 $name 실패(logs/full_${name}_*.log)" >> $P; exit 1; }; done
  echo "CHAIN DONE $name $(date -Iseconds)"; echo "- $(date -Iseconds): 151동 사슬 $name 끝" >> $P; }
echo "- $(date -Iseconds): 151동 사슬 j3c(넷) 시작" >> $P
C="GT_MEM=28g GT_CPUS=30 GT_THREADS=30 JR_WORKERS=30 JR_OMP=1 RING_FAST=1"
SCRIPT=j3c_branchb_add1.py par j3c \
  "$C JR_TILES=6909_53361,6910_53362,6910_53363,6910_53359,6911_53361" \
  "$C JR_TILES=6909_53359,6908_53359,6911_53362,6909_53358,6908_53362" \
  "$C JR_TILES=6909_53360,6910_53360,6908_53361,6909_53363,6908_53358" \
  "$C JR_TILES=6908_53360,6910_53361,6909_53362,6911_53363,6907_53359,6907_53360,6912_53362"
[ "$(ls $O/jr_full/branchb2/*.npz | wc -l)" -eq 22 ] || { echo "CHAIN FAIL j3c tiles"; exit 1; }
echo "- $(date -Iseconds): 151동 사슬 j4 시작" >> $P
JR_STAGE=full GT_MEM=48g ./run.sh j4_targets.py > $O/logs/full_j4.log 2>&1 || { echo "CHAIN FAIL j4"; echo "- $(date -Iseconds): 151동 사슬 j4 실패" >> $P; exit 1; }
echo "CHAIN DONE j4 $(date -Iseconds)"; echo "- $(date -Iseconds): 151동 사슬 j4 끝" >> $P
echo "- $(date -Iseconds): 151동 사슬 j5f(넷: 사전 정보 둘 x 지역 둘) 시작" >> $P
E="EVAL_V=2 GT_MEM=28g GT_CPUS=30 GT_THREADS=30"
SCRIPT=j5f_eval.py par j5f "$E JR_PRIORS=LoD2 JR_SITES=0/2" "$E JR_PRIORS=LoD2 JR_SITES=1/2" "$E JR_PRIORS=ALS JR_SITES=0/2" "$E JR_PRIORS=ALS JR_SITES=1/2"
SCRIPT=j5f_eval.py par j5fcat "EVAL_V=2 GT_MEM=40g JR_PRIORS=LoD2 JR_CONCAT=1" "EVAL_V=2 GT_MEM=40g JR_PRIORS=ALS JR_CONCAT=1"
echo "- $(date -Iseconds): 151동 사슬 j6 시작" >> $P
JR_STAGE=full EVAL_V=2 GT_MEM=48g ./run.sh j6_tables.py > $O/logs/full_j6.log 2>&1 || { echo "CHAIN FAIL j6"; echo "- $(date -Iseconds): 151동 사슬 j6 실패" >> $P; exit 1; }
echo "CHAIN DONE j6 $(date -Iseconds)"; echo "- $(date -Iseconds): 151동 사슬 j6 끝" >> $P
echo CHAIN ALL DONE
