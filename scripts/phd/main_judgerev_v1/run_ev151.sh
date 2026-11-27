#!/bin/bash
# 151동 갈래 가 판정: 앞 작업(JUDGEEVAL-v1) 판정 스크립트를 GT_STAGE=full 로, 이 작업 폴더에 써서 돌린다(앞 작업 페이로드·설정은 읽기만).
# /out = PH/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1/ev151 (vis·work/full/truth* 는 앞 작업 것을 기호 연결), /docs = docs/.../main_judgerev_v1/ev151, /cfg = 앞 작업 설정(읽기만)
# 사용: run_ev151.sh <앞 작업 스크립트.py> [인자...]
R=$(cd "$(dirname "$0")/../../.." && pwd); ART=$(cd "$R/../JointBuildGS-artifacts" && pwd); PH=$ART/phase-payloads/phd
EO=$PH/main_judgeeval_v1/PHD-MAIN-JUDGEEVAL-v1; O=$PH/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1/ev151; D=$R/docs/experiments/phd/main_judgerev_v1/ev151; C=$R/configs/phd/main_judgeeval_v1
mkdir -p "$O/tmp/mpl" "$O/work/full" "$D"; [ -e "$O/vis" ] || ln -s /ev/vis "$O/vis"
for f in truth.json truth_ALS.npz truth_LoD2.npz; do [ -e "$O/work/full/$f" ] || ln -s /ev/work/full/$f "$O/work/full/$f"; done
# g15·g20 은 forward_<prior>_ga3.csv.gz 이름이 박혀 있음 -> 같은 g2 가 151동에 쓴 forward151_<prior>.csv.gz(같은 열) 로 연결
for p in LoD2 ALS; do [ -e "$O/forward_${p}_ga3.csv.gz" ] || ln -s /ev/forward151_${p}.csv.gz "$O/forward_${p}_ga3.csv.gz"; done
exec docker run --rm --network none --user "$(id -u):$(id -g)" --cpus ${GT_CPUS:-32} --memory ${GT_MEM:-32g} --shm-size 2g \
  --runtime runc -e NVIDIA_VISIBLE_DEVICES=void -e CUDA_VISIBLE_DEVICES= \
  -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONUNBUFFERED=1 -e OMP_NUM_THREADS=4 -e TZ=Asia/Seoul -e GT_STAGE=full -e GT_WORKERS=${GT_WORKERS:-12} -e VIEWER_V=1 \
  -e MPLCONFIGDIR=/out/tmp/mpl -e TMPDIR=/out/tmp \
  -v "$R:/repo:ro" -v "$ART:/art:ro" -v "$PH/main_judgegt_v1/PHD-MAIN-JUDGEGT-v1:/gt:ro" -v "$EO:/ev:ro" -v "$O:/out:rw" -v "$D:/docs:rw" -v "$C:/cfg:ro" -v /usr/share/fonts/opentype/noto:/fonts:ro \
  -w /repo/scripts/phd/main_judgeeval_v1 --entrypoint nice sha256:251f83c17879a83b0c3dda5b9d71cbf45ca72cc0fdcbc89994194dc3edb86774 -n 19 python -B "$@"
