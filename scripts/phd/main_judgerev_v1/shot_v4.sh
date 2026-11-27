#!/bin/bash
# viewer_v4 갈무리(fig12_pair_v2 재료, 두 배 해상도): 호스트 google-chrome(swiftshader), 건물마다 판단 분류·평가 x 방위 45°·225°(고도 35°). 사용: shot_v3.sh
cd "$(dirname "$0")"; V=$(cd ../../../docs/experiments/phd/main_judgerev_v1/figures/자/viewer_v4 && pwd); mkdir -p $V/shots
for f in $V/*.html; do n=$(basename $f .html); [ "$n" = index ] && continue; grep -q '"picked": true' $V/$n.json || continue
  for l in judg eval; do for a in 45 225; do o=$V/shots/${n}__${l}__${a}.png; [ -f $o ] && continue
    timeout 600 nice -n 19 google-chrome --headless=new --no-sandbox --use-angle=swiftshader --enable-unsafe-swiftshader --hide-scrollbars --window-size=1100,850 --force-device-scale-factor=2 --virtual-time-budget=120000 \
      --user-data-dir=/tmp/claude-1000/chrome_v4 --screenshot=$o "file://$f#layers=$l&az=$a&el=35&shot=1" >/dev/null 2>&1; echo "SHOT $n $l $a $([ -f $o ] && echo ok || echo FAIL)"
  done; done; done
