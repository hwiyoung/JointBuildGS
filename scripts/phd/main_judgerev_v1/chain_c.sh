#!/bin/bash
# 묶음 차 사슬: j21·j22 컨테이너 끝 -> j23 조각 -> j5f 채점(사전 정보 x 설정마다 네 판, 10동) -> j5f 더한 두 동(판단 판) -> j10 관측 -> j25 길이 재료·겹침 -> j24 표 -> j26 표 -> j28 그림 -> j27 뷰어·그림.
# 사용: chain_c.sh <FAST_DIR> <j21 컨테이너> <j22 컨테이너>
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1
[ -n "$2" ] && while [ -n "$(docker ps -q -f name=$2)$(docker ps -q -f name=$3)" ]; do sleep 30; done
grep -q "^CHK ALS" $O/logs/c_j21.log && ! grep -qE "Traceback|Error" $O/logs/c_j21.log $O/logs/c_j22.log || { echo "CHAIN FAIL j21/j22"; echo "- $(date -Iseconds): 묶음 차 사슬: j21·j22 실패" >> $P; exit 1; }
step(){ local n=$1; shift; echo "- $(date -Iseconds): 묶음 차 사슬 $n 시작" >> $P; env "$@" > $O/logs/c_$n.log 2>&1 || { echo "CHAIN FAIL $n"; echo "- $(date -Iseconds): 묶음 차 사슬 $n 실패(logs/c_$n.log)" >> $P; exit 1; }; echo "CHAIN DONE $n $(date -Iseconds)"; }
step j23 GT_MEM=32g GT_THREADS=30 ./run.sh j23_pieces.py
grep -q '"setting0_rebuild_equal": {[^}]*false' $O/logs/c_j23.log && { echo "CHAIN FAIL j23 설정 0 조각 다름"; exit 1; }
for pr in LoD2 ALS; do for s in "설정 1-원" "설정 1" "설정 2" "설정 3"; do
  step "j5f_${pr}_${s// /}" EVAL_V=2 JR_PRIORS=$pr FAST_DIR=$F GT_MEM=30g GT_CPUS=30 GT_THREADS=30 ./run.sh j5f_eval.py "$s 1단계" "$s 1+2단계" "$s 1+2+3단계" "$s 판단"
done; done
step j5f_add EVAL_V=2 JR_SCOPE=add FAST_DIR=$F GT_MEM=30g GT_CPUS=30 GT_THREADS=30 ./run.sh j5f_eval.py "설정 1-원 판단" "설정 1 판단" "설정 2 판단" "설정 3 판단"
step j10 GT_MEM=32g GT_THREADS=30 ./run.sh j10_obs.py
step j25 GT_MEM=32g GT_THREADS=30 ./run.sh j25_reach.py
step j24 GT_MEM=32g GT_THREADS=30 ./run.sh j24_tables.py
step j26 GT_MEM=32g ./run.sh j26_tables2.py
step j28 GT_MEM=30g ./run.sh j28_figs.py
step j27 GT_MEM=32g GT_THREADS=30 ./run.sh j27_viewer_v5.py
echo CHAIN ALL DONE
