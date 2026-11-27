#!/bin/bash
# 묶음 아 사슬: j10_obs(이미 도는 컨테이너) 끝 -> j11 표 -> j12 뷰어·단면·fig13 -> 갈무리 -> j13 그림.
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md
until grep -qE "OBS-DONE|Traceback|Killed" $O/logs/a_obs.log; do sleep 20; done; grep -q OBS-DONE $O/logs/a_obs.log || { echo "CHAIN FAIL obs"; exit 1; }
echo "CHAIN DONE obs $(date -Iseconds)"
for s in j11_tables j12_viewer; do echo "- $(date -Iseconds): 묶음 아 $s 시작" >> $P
  GT_MEM=30g GT_THREADS=30 GT_CPUS=30 ./run.sh $s.py > $O/logs/a_$s.log 2>&1 || { echo "CHAIN FAIL $s"; tail -5 $O/logs/a_$s.log; exit 1; }; echo "CHAIN DONE $s $(date -Iseconds)"; done
./shot_v3.sh > $O/logs/a_shot.log 2>&1; echo "CHAIN DONE shot $(grep -c ok $O/logs/a_shot.log) ok $(grep -c FAIL $O/logs/a_shot.log) fail"
GT_MEM=16g ./run.sh j13_figs.py > $O/logs/a_j13.log 2>&1 || { echo "CHAIN FAIL j13"; tail -5 $O/logs/a_j13.log; exit 1; }; echo "CHAIN ALL DONE $(date -Iseconds)"
