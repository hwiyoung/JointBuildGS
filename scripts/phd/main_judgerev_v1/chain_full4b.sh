#!/bin/bash
# 151동 사슬 v4b(묶음 카 정의, 판 6개): chain_full4a 끝 -> j16(1단계·1+2단계) -> j21 + j22(함께, 둘) -> j23(설정마다 조각, 설정 0 대조)
#  -> j5f 판 6개(사전 정보 둘 x 지역 둘) -> 이어 쓰기 -> j10 관측. 값은 10동과 같은 정의, 나눠 돌리기는 값 같음.
# 사용: chain_full4b.sh <FAST_DIR>
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1
until grep -qE "CHAIN ALL DONE|CHAIN FAIL" $O/logs/full4a_chain.log 2>/dev/null; do sleep 30; done
grep -q "CHAIN FAIL" $O/logs/full4a_chain.log && { echo "CHAIN FAIL 4a"; exit 1; }
par(){ local name=$1; shift; local pids=(); local i=0
  echo "- $(date -Iseconds): 151동 사슬 $name 시작" >> $P
  while [ $# -gt 0 ]; do local envs=$1; shift; env JR_STAGE=full FAST_DIR=$F $envs nice -n 19 ./run.sh ${SCRIPT} "${ARGS[@]}" > $O/logs/full_${name}_$i.log 2>&1 & pids+=($!); i=$((i+1)); done
  for p in "${pids[@]}"; do wait $p || { echo "CHAIN FAIL $name"; echo "- $(date -Iseconds): 151동 사슬 $name 실패(logs/full_${name}_*.log)" >> $P; exit 1; }; done
  echo "CHAIN DONE $name $(date -Iseconds)"; echo "- $(date -Iseconds): 151동 사슬 $name 끝" >> $P; }
ARGS=()
SCRIPT=j16_stageplans.py par j16 "GT_MEM=32g GT_THREADS=30"
# 메모리: 무거운 프로세스(fuse 깊이·법선 지도 10~19 GB)는 둘까지(11-29 j3c 셋 + j8 에서 호스트 쓰래싱)
SCRIPT=j21_patchcols.py par j21 "GT_MEM=32g GT_CPUS=60 GT_THREADS=60" &
w1=$!
SCRIPT=j22_newcols.py par j22 "GT_MEM=32g GT_CPUS=60 GT_THREADS=60" &
w2=$!
wait $w1 || { echo "CHAIN FAIL j21"; exit 1; }; wait $w2 || { echo "CHAIN FAIL j22"; exit 1; }
[ "$(ls $O/jr_full/column/newface/*.npz | wc -l)" -eq 22 ] || { echo "CHAIN FAIL j22 tiles"; exit 1; }
SCRIPT=j23_pieces.py par j23 "GT_MEM=32g GT_THREADS=30"
grep -q '"setting0_rebuild_equal": {[^}]*false' $O/logs/full_j23_0.log && { echo "CHAIN FAIL j23 설정 0 조각 다름"; echo "- $(date -Iseconds): 151동 j23 설정 0 조각 다름" >> $P; exit 1; }
ARGS=("설정 1 1단계" "설정 1 1+2단계" "설정 1 1+2+3단계" "설정 1 판단" "영상 단독" "사전 정보 단독")
E="EVAL_V=2 GT_MEM=28g GT_CPUS=30 GT_THREADS=30"
SCRIPT=j5f_eval.py par j5f "$E JR_PRIORS=LoD2 JR_SITES=0/2" "$E JR_PRIORS=LoD2 JR_SITES=1/2" "$E JR_PRIORS=ALS JR_SITES=0/2" "$E JR_PRIORS=ALS JR_SITES=1/2"
SCRIPT=j5f_eval.py par j5fcat "EVAL_V=2 GT_MEM=32g JR_PRIORS=LoD2 JR_CONCAT=1" "EVAL_V=2 GT_MEM=32g JR_PRIORS=ALS JR_CONCAT=1"
ARGS=()
SCRIPT=j10_obs.py par j10 "GT_MEM=32g GT_THREADS=30"
echo CHAIN ALL DONE
