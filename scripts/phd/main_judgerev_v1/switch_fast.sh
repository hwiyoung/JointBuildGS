#!/bin/bash
# 151동 갈래 나를 빠른 고리(RING_FAST=1, 같은 답)로 바꿈: 느린 세 컨테이너는 지금 구역을 끝내면 멈추고, 아직 아무도 안 잡은 구역을 빠른 컨테이너 넷이 나눔.
# 빠른 1 은 바로(느린 셋이 다음에 잡을 일 없는 구역만), 빠른 2~4 는 느린 셋이 모두 멈춘 뒤. 끝으로 뒤 사슬(chain_full2)을 빠른 넷 이름으로 다시 건다.
cd "$(dirname "$0")"; SLOW=${SLOW:-"optimistic_keller competent_mcnulty fervent_wu"}; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; FD=$1
launch(){ local tag=$1; shift; local before=$(docker ps -q | sort); JR_STAGE=full GT_MEM=32g GT_CPUS=30 JR_WORKERS=30 JR_OMP=1 RING_FAST=1 nohup ./run.sh j3_branchb.py "$@" > $O/logs/full_j3_fast$tag.log 2>&1 &
  sleep 15; local nm=$(comm -13 <(echo "$before") <(docker ps -q | sort) | head -1); nm=$(docker inspect -f '{{.Name}}' $nm | tr -d /); echo "$nm"; echo "- $(date -Iseconds): 151동 갈래 나 빠른 $tag 시작($nm): $*" >> $P; }
[ -n "$SKIP1" ] && F1=$SKIP1 || { F1=$(launch 1 6909_53359 6910_53362 6912_53362 6911_53361); echo "LAUNCH fast1 $F1"; }
stopafter(){ local c=$1 L=$2; local n0=$(cat $L | grep -c "^BB"); while [ -n "$(docker ps -q -f name=$c)" ] && [ "$(cat $L | grep -c '^BB')" -le "$n0" ]; do sleep 30; done
  [ -n "$(docker ps -q -f name=$c)" ] && docker stop -t 5 $c > /dev/null; echo "STOPPED $c $(date -Iseconds)"; echo "- $(date -Iseconds): 151동 갈래 나 느린 $c 지금 구역 끝내고 멈춤" >> $P; }
F2=$(launch 2 6909_53362 6909_53360 6908_53362); F3=$(launch 3 6910_53360 6910_53363 6911_53363); F4=$(launch 4 6908_53361 6911_53362 6909_53358 6909_53363 6910_53359); echo "LAUNCH fast2-4 $F2 $F3 $F4"
# 빠른 2~4 는 느린 셋 가운데 아무도 안 잡을 구역만이라 바로 띄움(느린 셋이 지금 구역을 끝내기를 기다리지 않음). 느린 셋은 지금 구역 끝내면 멈춤.
nohup ./chain_full2.sh $FD $F1,$F2,$F3,$F4,${SLOW// /,} chain_ev151b.log >> $O/logs/chain_full.log 2>&1 &
echo "- $(date -Iseconds): 뒤 사슬 chain_full2 를 빠른 넷·남은 느린 것 기다리게 다시 걺" >> $P
for c in $SLOW; do case $c in optimistic_keller) L=full_j3.log;; competent_mcnulty) L=full_j3c.log;; fervent_wu) L=full_j3b.log;; esac; stopafter $c $O/logs/$L & done; wait
echo SWITCH DONE; exit 0
nohup ./chain_full2.sh $FD $F1,$F2,$F3,$F4 chain_ev151b.log >> $O/logs/chain_full.log 2>&1 &
echo "- $(date -Iseconds): 뒤 사슬 chain_full2 를 빠른 넷($F1,$F2,$F3,$F4) 기다리게 다시 걺" >> $P; echo SWITCH DONE
