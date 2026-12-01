#!/bin/bash
# 덧붙임 2 묶음 사·아 사슬(호스트): [m3c2 ∥ 덮임] → 조각 → 채점 → 상한 → 채점 → 표 → 그림. 단계마다 표시줄. 사용: JD_STAGE=ga3 g_chain.sh <M3C2 묶음 크기> [시작 단계]
H=$(cd "$(dirname "$0")" && pwd); S=${JD_STAGE:-ga3}; N=${1:-10}; ST=${2:-m3c2}; export JD_STAGE=$S
set -e
step() { echo "STEP $1 $(date -Iseconds)"; }
go=0; for s in m3c2 pieces score upper score2 tables figs; do [ "$s" = "$ST" ] && go=1; [ $go = 1 ] || continue
 case $s in
  m3c2) step m3c2; ( $H/g_m3c2.sh $N > $H/../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgeredesign_v1/PHD-MAIN-JUDGEREDESIGN-v1/tmp/g_m3c2_$S.log 2>&1 ) & P1=$!
        $H/run2.sh g2_cov.py; wait $P1 || { echo "M3C2 FAIL"; exit 1; } ;;
  pieces) step pieces; $H/run2.sh g4_pieces.py build ;;
  score) step score; $H/run2.sh g5_score.py 'MVS 점군 단독 + 이상치 제거' '새 판단' '새 판단, 정밀도 지도로 가중' '고정 기준 판단' '사전 정보 값' ;;
  upper) step upper; $H/run2.sh g4_pieces.py upper ;;
  score2) step score2; $H/run2.sh g5_score.py '상한' ;;
  tables) step tables; $H/run2.sh g6_tables.py surf f0 f1 f4 f56 f789 ;;
  figs) step figs; $H/run2.sh g7_figs.py cases check54 ;;
 esac
done
echo CHAIN_DONE
