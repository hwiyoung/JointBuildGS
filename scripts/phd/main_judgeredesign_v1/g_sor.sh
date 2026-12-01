#!/bin/bash
# 덧붙임 2 1단계 SOR 구동(호스트): prep(/dev/shm 에 PLY) → CloudCompare → collect → 임시 PLY 지움. 사용: JD_STAGE=ga3 g_sor.sh [건물 ...]
H=$(cd "$(dirname "$0")" && pwd); S=${JD_STAGE:-ga3}; IMG=jointbuildgs:judgeredesign-cc-v2
set -e
JD_STAGE=$S $H/run2.sh g1_sor.py prep "$@"
$H/e1_cc_run.sh $IMG 3600 /dev/shm/jdcc2/$S/sor/*/
JD_STAGE=$S $H/run2.sh g1_sor.py collect "$@"
rm -rf /dev/shm/jdcc2/$S/sor
echo SOR_DONE
