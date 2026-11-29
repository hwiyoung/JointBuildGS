#!/bin/bash
# 151동 사슬 v4h(14:4x): 관측 판정을 사전 정보 둘로 나눔 — 항공 LiDAR j10 을 따로 띄우고, 돌던 j10(condescending_galileo)은 LoD2 6판 파일이 나오면 멈춤(값 같음).
#  j31(gifted_moore) 끝 -> 둘 끝 -> j32(프로세스 셋). 끝나면 logs/full4c_chain.log 에 CHAIN ALL DONE / FAIL.
cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1; L=$O/logs/full4c_chain.log
fail(){ echo "CHAIN FAIL $1" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 $1 실패" >> $P; exit 1; }
env JR_STAGE=full FAST_DIR=$F GT_MEM=32g GT_THREADS=30 JR_PRIORS=ALS ./run.sh j10_obs.py > $O/logs/full_j10_ALS.log 2>&1 & b=$!
until [ "$(ls $O/jr_full/eval_v3/10__LoD2__*.npz 2>/dev/null | wc -l)" -ge 6 ]; do [ -n "$(docker ps -q -f name=condescending_galileo)" ] || break; sleep 20; done
sleep 30; docker stop -t 5 condescending_galileo >/dev/null 2>&1
[ "$(ls $O/jr_full/eval_v3/10__LoD2__*.npz | wc -l)" -eq 6 ] || fail "j10 LoD2"
echo "CHAIN DONE j10 LoD2 $(date -Iseconds)" | tee -a $L
wait $b || fail "j10 ALS"; [ "$(ls $O/jr_full/eval_v3/10__ALS__*.npz | wc -l)" -eq 6 ] || fail "j10 ALS 판"; echo "CHAIN DONE j10 ALS $(date -Iseconds)" | tee -a $L
while [ -n "$(docker ps -q -f name=gifted_moore)" ]; do sleep 20; done
grep -qaE "Traceback|Killed" $O/logs/full_j31.log && fail j31; grep -q "1.2 솎기·밀도 끝" $P || true; echo "CHAIN DONE j31 $(date -Iseconds)" | tee -a $L
echo "- $(date -Iseconds): 151동 사슬 j32 시작" >> $P
env JR_STAGE=full FAST_DIR=$F GT_MEM=32g GT_THREADS=30 J32_PROCS=3 ./run.sh j32_tables_v6.py > $O/logs/full_j32.log 2>&1 || fail j32
echo "CHAIN DONE j32 $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 j32 끝" >> $P
echo "CHAIN ALL DONE" >> $L
