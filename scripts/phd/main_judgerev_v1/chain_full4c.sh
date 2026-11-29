#!/bin/bash
# 151동 표 사슬 v4c: 4b(관측 j10 까지) 끝 -> j31 참값 솎기 -> j32 표(묶음 카 정의; 151동은 묶음 차 대조 없음). 메모리 때문에 표 프로세스 둘.
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1
until grep -qE "CHAIN ALL DONE|CHAIN FAIL" $O/logs/full4b_chain.log 2>/dev/null; do sleep 30; done
grep -q "CHAIN FAIL" $O/logs/full4b_chain.log && { echo "CHAIN FAIL 4b"; exit 1; }
step(){ local n=$1; shift; echo "- $(date -Iseconds): 151동 사슬 $n 시작" >> $P; env JR_STAGE=full FAST_DIR=$F "$@" > $O/logs/full_$n.log 2>&1 || { echo "CHAIN FAIL $n"; echo "- $(date -Iseconds): 151동 사슬 $n 실패(logs/full_$n.log)" >> $P; exit 1; }; echo "CHAIN DONE $n $(date -Iseconds)"; echo "- $(date -Iseconds): 151동 사슬 $n 끝" >> $P; }
step j31 GT_MEM=32g GT_THREADS=30 ./run.sh j31_thin.py
step j32 GT_MEM=32g GT_THREADS=30 J32_PROCS=2 ./run.sh j32_tables_v6.py
echo CHAIN ALL DONE
