#!/bin/bash
# 묶음 타 사슬: j43 끝 기다림 -> j44 조각 -> j5f 채점(10동: 사전 정보마다 한 프로세스에 판 13개, 둘 함께; 더한 두 동: 판단 판 9개) -> j10 관측 -> j45 표 -> j46 그림.
# 사용: chain_t.sh <FAST_DIR>
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1
until grep -q "묶음 타 신규 면 ③ 창 점 넓힘 끝" $P; do grep -qE "Traceback|Killed" $O/logs/t_j43.log && { echo "CHAIN FAIL j43"; exit 1; }; sleep 20; done
step(){ local n=$1; shift; echo "- $(date -Iseconds): 묶음 타 사슬 $n 시작" >> $P; env "$@" > $O/logs/t_$n.log 2>&1 || { echo "CHAIN FAIL $n"; echo "- $(date -Iseconds): 묶음 타 사슬 $n 실패(logs/t_$n.log)" >> $P; exit 1; }; echo "CHAIN DONE $n $(date -Iseconds)"; }
step j44 GT_MEM=31g GT_THREADS=30 ./run.sh j44_sens_pieces.py
grep -q '"base_equals_설정1_pieces": {[^}]*false' $O/logs/t_j44.log && { echo "CHAIN FAIL j44 본값 다름"; exit 1; }
V3="높이 2.0|높이 3.0|흩어짐 0.10|흩어짐 0.20|흩어짐 0.30"; V3b="비율 0.3|비율 0.7|최소 표본 2|최소 표본 8"
PL=(); IFS='|'; for v in $V3; do PL+=("민감도 $v 판단"); done; for v in $V3b; do PL+=("민감도 $v 1+2+3단계" "민감도 $v 판단"); done; AD=(); for v in $V3 $V3b; do AD+=("민감도 $v 판단"); done; unset IFS
echo "- $(date -Iseconds): 묶음 타 사슬 채점 시작(판 ${#PL[@]} x 사전 정보 둘 함께)" >> $P
pids=(); for pr in LoD2 ALS; do EVAL_V=2 JR_PRIORS=$pr FAST_DIR=$F GT_MEM=31g GT_CPUS=30 GT_THREADS=30 ./run.sh j5f_eval.py "${PL[@]}" > $O/logs/t_j5f_$pr.log 2>&1 & pids+=($!); done
for p in "${pids[@]}"; do wait $p || { echo "CHAIN FAIL j5f"; echo "- $(date -Iseconds): 묶음 타 사슬 j5f 실패" >> $P; exit 1; }; done; echo "CHAIN DONE j5f $(date -Iseconds)"
step j5f_add EVAL_V=2 JR_SCOPE=add FAST_DIR=$F GT_MEM=31g GT_CPUS=30 GT_THREADS=30 ./run.sh j5f_eval.py "${AD[@]}"
step j10 GT_MEM=31g GT_THREADS=30 ./run.sh j10_obs.py
step j45 GT_MEM=31g J32_PROCS=6 ./run.sh j45_sens_tables.py
step j46 GT_MEM=31g ./run.sh j46_figs_sens.py
echo CHAIN ALL DONE
