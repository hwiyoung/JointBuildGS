#!/bin/bash
# 덧붙임 2 2단계 구동(호스트): 자료·건물 묶음마다 prep1 → CloudCompare(세 실행) → prep2 → CloudCompare → store(작은 파일 옮김, /dev/shm 비움). 마지막에 collect.
# 사용: JD_STAGE=ga3 g_m3c2.sh <묶음 크기> [건물 ...]   (건물을 안 주면 범위 전부)
H=$(cd "$(dirname "$0")" && pwd); S=${JD_STAGE:-ga3}; IMG=jointbuildgs:judgeredesign-cc-v2; N=$1; shift
set -e
if [ $# -eq 0 ]; then mapfile -t BL < <(JD_STAGE=$S $H/run.sh -c "from jd_common import *; B,_=scope_buildings(); print('\n'.join(sorted(B)))"); else BL=("$@"); fi
for P in LoD2 ALS; do
  for ((i=0; i<${#BL[@]}; i+=N)); do G=("${BL[@]:i:N}")
    JD_STAGE=$S $H/run2.sh g3_m3c2.py prep1 $P "${G[@]}"
    $H/e1_cc_run.sh $IMG 3600 /dev/shm/jdcc2/$S/m3c2/$P/*_1/ /dev/shm/jdcc2/$S/m3c2/$P/*_1[prs]/
    JD_STAGE=$S $H/run2.sh g3_m3c2.py prep2 $P "${G[@]}"
    ls -d /dev/shm/jdcc2/$S/m3c2/$P/*_2/ >/dev/null 2>&1 && $H/e1_cc_run.sh $IMG 3600 /dev/shm/jdcc2/$S/m3c2/$P/*_2/ /dev/shm/jdcc2/$S/m3c2/$P/*_2[prs]/
    JD_STAGE=$S $H/run2.sh g3_m3c2.py store $P "${G[@]}"
    echo "GROUP_DONE $P $i $(date -Iseconds)"
  done
done
JD_STAGE=$S $H/run2.sh g3_m3c2.py collect
echo M3C2_DONE
