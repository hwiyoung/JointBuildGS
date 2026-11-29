#!/bin/bash
# 묶음 하2 차례: 곡선 표·그림(셈은 끝남) → 건물 고르기 → 그림 재료·t48. 앞 단계가 실패하면 멈춤.
cd "$(dirname "$0")"; export JR_STAGE=full
./run.sh j57b_ha2_curves.py ${J57B_STEPS:-tables figs} && echo STEP j57b-done && ./run.sh j58a_ha2_select.py && echo STEP j58a-done && ./run.sh j58b_ha2_extract.py extract t48 && echo STEP j58b-done
