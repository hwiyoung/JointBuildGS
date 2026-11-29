#!/bin/bash
# 151동 사슬 v4d(12:3x): 채점 넷이 호스트 메모리를 넘어(압박 63 %) LoD2 지역 1/2 채점을 멈추고 셋으로. 남은 셋 가운데 하나 끝 -> LoD2 1/2 다시(지역 부분 파일 이어 씀)
#  -> 넷 끝 -> 이어 쓰기 -> j10 -> j31 -> j32. 값은 같음. 끝나면 logs/full4c_chain.log 에 CHAIN ALL DONE / FAIL.
cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1; L=$O/logs/full4c_chain.log
fail(){ echo "CHAIN FAIL $1" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 $1 실패" >> $P; exit 1; }
run(){ local n=$1; shift; echo "- $(date -Iseconds): 151동 사슬 $n 시작" >> $P; env JR_STAGE=full FAST_DIR=$F "$@" > $O/logs/full_$n.log 2>&1 || fail $n; echo "CHAIN DONE $n $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 $n 끝" >> $P; }
A=(flamboyant_varahamihira bold_saha gracious_hawking)
while [ "$(for c in ${A[@]}; do docker ps -q -f name=$c; done | wc -l)" -ge 3 ]; do sleep 30; done
ARGS=("설정 1 1단계" "설정 1 1+2단계" "설정 1 1+2+3단계" "설정 1 판단" "영상 단독" "사전 정보 단독")
run j5f_3b EVAL_V=2 GT_MEM=28g GT_CPUS=30 GT_THREADS=30 JR_PRIORS=LoD2 JR_SITES=1/2 ./run.sh j5f_eval.py "${ARGS[@]}"
for c in ${A[@]}; do while [ -n "$(docker ps -q -f name=$c)" ]; do sleep 30; done; done
grep -qE "Traceback|Killed" $O/logs/full_j5f_0.log $O/logs/full_j5f_1.log $O/logs/full_j5f_2.log && fail "j5f 셋"
pids=(); for pr in LoD2 ALS; do env JR_STAGE=full FAST_DIR=$F EVAL_V=2 GT_MEM=32g JR_PRIORS=$pr JR_CONCAT=1 ./run.sh j5f_eval.py "${ARGS[@]}" > $O/logs/full_j5fcat_$pr.log 2>&1 & pids+=($!); done
for p in ${pids[@]}; do wait $p || fail j5fcat; done; echo "CHAIN DONE j5fcat $(date -Iseconds)" | tee -a $L
[ "$(ls $O/jr_full/eval_v2/*.npz | wc -l)" -eq 12 ] || fail "채점 판 12개 아님"
run j10 GT_MEM=32g GT_THREADS=30 ./run.sh j10_obs.py
run j31 GT_MEM=32g GT_THREADS=30 ./run.sh j31_thin.py
run j32 GT_MEM=32g GT_THREADS=30 J32_PROCS=2 ./run.sh j32_tables_v6.py
echo "CHAIN ALL DONE" >> $L
