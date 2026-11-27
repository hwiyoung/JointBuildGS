#!/bin/bash
# 묶음 아 사슬 이어 하기: j11(3·4절만) -> j12 -> 갈무리 -> j13
set -e; cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md
echo "- $(date -Iseconds): 묶음 아 j11(3·4절) 다시(앞 실행은 신규 무리에서 KeyError, 표 t11~t13 은 냄)" >> $P
J11_REST=1 GT_MEM=30g GT_THREADS=30 GT_CPUS=30 ./run.sh j11_tables.py > $O/logs/a_j11_rest.log 2>&1 || { echo "CHAIN FAIL j11rest"; tail -5 $O/logs/a_j11_rest.log; exit 1; }; echo "CHAIN DONE j11rest $(date -Iseconds)"
echo "- $(date -Iseconds): 묶음 아 j12 시작" >> $P
GT_MEM=30g GT_THREADS=30 GT_CPUS=30 ./run.sh j12_viewer.py > $O/logs/a_j12_viewer.log 2>&1 || { echo "CHAIN FAIL j12"; tail -5 $O/logs/a_j12_viewer.log; exit 1; }; echo "CHAIN DONE j12 $(date -Iseconds)"
./shot_v3.sh > $O/logs/a_shot.log 2>&1; echo "CHAIN DONE shot $(grep -c ok $O/logs/a_shot.log) ok $(grep -c FAIL $O/logs/a_shot.log) fail"
GT_MEM=16g ./run.sh j13_figs.py > $O/logs/a_j13.log 2>&1 || { echo "CHAIN FAIL j13"; tail -5 $O/logs/a_j13.log; exit 1; }; echo "CHAIN ALL DONE $(date -Iseconds)"
