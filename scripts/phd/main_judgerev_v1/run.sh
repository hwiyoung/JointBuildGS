#!/bin/bash
# PHD-MAIN-JUDGEREV-v1 container launcher (CPU only, no training). Reads artifacts and the JUDGEEVAL-v1 payload read-only (/ev);
# writes only /out (PH/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1), /docs, /cfg. The JUDGEEVAL-v1 scripts are imported from /repo (read-only).
# usage: run.sh <script.py> [args...]
R=$(cd "$(dirname "$0")/../../.." && pwd); ART=$(cd "$R/../JointBuildGS-artifacts" && pwd); PH=$ART/phase-payloads/phd
O=$PH/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; D=$R/docs/experiments/phd/main_judgerev_v1; C=$R/configs/phd/main_judgerev_v1; mkdir -p "$O/tmp/mpl" "$D"
exec docker run --rm --network none --user "$(id -u):$(id -g)" --cpus ${GT_CPUS:-32} --memory ${GT_MEM:-32g} --shm-size 2g \
  --runtime runc -e NVIDIA_VISIBLE_DEVICES=void -e CUDA_VISIBLE_DEVICES= \
  -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONUNBUFFERED=1 -e OMP_NUM_THREADS=${JR_OMP:-4} -e JR_WORKERS=${JR_WORKERS:-24} -e RING_FAST=${RING_FAST:-} -e JR_TILES=${JR_TILES:-} -e JR_SITES=${JR_SITES:-} -e JR_CONCAT=${JR_CONCAT:-} -e RING_MODE=${RING_MODE:-0} -e TZ=Asia/Seoul -e GT_STAGE=${JR_STAGE:-ga3} -e JR_STAGE=${JR_STAGE:-ga3} -e GT_THREADS=${GT_THREADS:-24} -e JR_PART=${JR_PART:-} -e EVAL_OUT=${EVAL_OUT:-} -e JR_PRIORS=${JR_PRIORS:-} -e JR_SCOPE=${JR_SCOPE:-} -e EVAL_V=${EVAL_V:-} -e J36_FIG_S=${J36_FIG_S:-} -e J32_PROCS=${J32_PROCS:-} -e J42_ADDED=${J42_ADDED:-} \
  -e MPLCONFIGDIR=/out/tmp/mpl -e TMPDIR=/out/tmp \
  -v "$R:/repo:ro" -v "$ART:/art:ro" -v "$PH/main_judgegt_v1/PHD-MAIN-JUDGEGT-v1:/gt:ro" -v "$PH/main_judgeeval_v1/PHD-MAIN-JUDGEEVAL-v1:/ev:ro" \
  ${FAST_DIR:+-v "$FAST_DIR:/fast:rw" -e JR_TMP=/fast} -v "$O:/out:rw" -v "$D:/docs:rw" -v "$C:/cfg:rw" -v "$R/configs/phd/main_judgeeval_v1:/evcfg:ro" -v "$R/docs/experiments/phd/main_judgeeval_v1:/evdocs:ro" -v /usr/share/fonts/opentype/noto:/fonts:ro \
  -w /repo/scripts/phd/main_judgerev_v1 --entrypoint nice sha256:251f83c17879a83b0c3dda5b9d71cbf45ca72cc0fdcbc89994194dc3edb86774 -n 19 python -B "$@"
