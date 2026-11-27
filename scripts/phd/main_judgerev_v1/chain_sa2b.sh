#!/bin/bash
# 사-2 사슬 v2(옛 chain_sa2.sh 대신): 더한 건물 j3 컨테이너 끝 -> j3c(더한 건물) -> 조각 파일 옛 판 복사(NVMe) -> j4 -> 10동 조각 같음 확인 -> j5f 끝 기다림 -> j6.
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1
while [ -n "$(docker ps -q -f name=zealous_dirac)" ]; do sleep 60; done
step(){ echo "- $(date -Iseconds): 사슬 v2 $3 시작" >> $P; env $2 FAST_DIR=$F ./run.sh $1 > $O/logs/chain_${3}.log 2>&1 || { echo "CHAIN FAIL $3"; echo "- $(date -Iseconds): 사슬 v2 $3 실패" >> $P; exit 1; }; echo "CHAIN DONE $3"; }
ls $O/jr/branchb_add/*.npz > /dev/null || { echo "CHAIN FAIL j3add no files"; echo "- $(date -Iseconds): 사슬 v2 더한 건물 j3 파일 없음" >> $P; exit 1; }
step j3c_branchb_add1.py "JR_PART=add" j3cadd
mkdir -p $F/pieces_before_j4; cp $O/jr/pieces/*.npz $F/pieces_before_j4/
step j4_targets.py "" j4b
step j4_same10.py "" same10
until grep -qE "EVF-DONE|Traceback" $O/logs/e5f.log; do sleep 60; done; grep -q EVF-DONE $O/logs/e5f.log || { echo "CHAIN FAIL j5f"; exit 1; }
step j5f_eval.py "" j5f_rest
step j6_tables.py "" j6
echo CHAIN ALL DONE
