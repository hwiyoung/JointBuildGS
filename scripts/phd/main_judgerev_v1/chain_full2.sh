#!/bin/bash
# 151동 사슬(JR_STAGE=full, 평가 v2 = 사용자 결정): 갈래 가 판정 사슬(chain_ev151) 끝 + 갈래 나 j3 컨테이너 끝
#  -> j2(2.1 C 채움) -> j8(덧붙임 1 갈래 가) -> j3c(덧붙임 1 갈래 나) -> j4(조각) -> j5f(v2 평가) -> j6(v2 표). 실패하면 멈춤.
# (chain_full.sh 에서 j5f 만 사전 정보 둘 함께) 사용: chain_full2.sh <FAST_DIR> <j3 컨테이너 이름, 쉼표로 여럿>
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1; J3S=$2; EVL=$O/logs/${3:-chain_ev151.log}
until grep -qE "ALL DONE|CHAIN FAIL" $EVL 2>/dev/null; do sleep 60; done
grep -q "CHAIN FAIL" $EVL && { echo "CHAIN FAIL ev151"; exit 1; }
for J3 in ${J3S//,/ }; do while [ -n "$(docker ps -q -f name=$J3)" ]; do sleep 60; done; done
grep -qE "Traceback|Error" $O/logs/full_j3.log $O/logs/full_j3b.log $O/logs/full_j3c.log && { echo "CHAIN FAIL j3"; echo "- $(date -Iseconds): 151동 j3 실패(logs/full_j3*.log)" >> $P; exit 1; }
[ "$(ls $O/jr_full/branchb/*.npz | wc -l)" -eq 22 ] || { echo "CHAIN FAIL j3 tiles"; echo "- $(date -Iseconds): 151동 j3 구역 파일이 22개가 아님" >> $P; exit 1; }
step(){ echo "- $(date -Iseconds): 151동 사슬 $3 시작" >> $P; env JR_STAGE=full $2 FAST_DIR=$F GT_MEM=48g ./run.sh $1 > $O/logs/full_${3}.log 2>&1 || { echo "CHAIN FAIL $3"; echo "- $(date -Iseconds): 151동 사슬 $3 실패(logs/full_$3.log)" >> $P; exit 1; }; echo "CHAIN DONE $3 $(date -Iseconds)"; echo "- $(date -Iseconds): 151동 사슬 $3 끝" >> $P; }
step j2_fill.py "" j2
step j8_branchA_add1.py "" j8
step j3c_branchb_add1.py "" j3c
step j4_targets.py "" j4
# v2 평가: 사전 정보 둘을 함께(결과 파일이 사전 정보마다 따로라 같음; records.json 은 끝에 둘 다 있는지 확인)
echo "- $(date -Iseconds): 151동 사슬 j5f(LoD2·ALS 함께) 시작" >> $P
env JR_STAGE=full EVAL_V=2 JR_PRIORS=LoD2 FAST_DIR=$F GT_MEM=48g ./run.sh j5f_eval.py > $O/logs/full_j5f_LoD2.log 2>&1 & a=$!
env JR_STAGE=full EVAL_V=2 JR_PRIORS=ALS FAST_DIR=$F GT_MEM=40g ./run.sh j5f_eval.py > $O/logs/full_j5f_ALS.log 2>&1 & b=$!
wait $a || { echo "CHAIN FAIL j5f LoD2"; exit 1; }; wait $b || { echo "CHAIN FAIL j5f ALS"; exit 1; }
echo "CHAIN DONE j5f $(date -Iseconds)"; echo "- $(date -Iseconds): 151동 사슬 j5f 끝" >> $P
step j6_tables.py "EVAL_V=2" j6
echo CHAIN ALL DONE
