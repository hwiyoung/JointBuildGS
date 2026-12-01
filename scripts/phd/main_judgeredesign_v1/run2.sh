#!/bin/bash
# PHD-MAIN-JUDGEREDESIGN-v1 컨테이너 실행기(CPU만, 학습 없음). 산출물은 /out(PH/main_judgeredesign_v1/PHD-MAIN-JUDGEREDESIGN-v1), /docs, /cfg 에만 쓴다.
# 읽기만: 저장소(/repo), 산출물 저장소(/art), 앞 작업 결과(/jr = JUDGEREV-v1 결과, /ev = JUDGEEVAL-v1, /gt = JUDGEGT-v1).
# 이미지: jointbuildgs:judgeredesign-v1 (= jointbuildgs:dev + pycolmap 4.0.4, Dockerfile 같은 폴더)
# 덧붙임 2: run.sh 와 같고 /dev/shm/jdcc2 를 /shm 으로 붙임(CloudCompare 입력 임시 자리). 사용: run2.sh <script.py> [args...]   환경: JD_STAGE=ga3(10동)|full(151동), JD_CPUS, JD_MEM
R=$(cd "$(dirname "$0")/../../.." && pwd); ART=$(cd "$R/../JointBuildGS-artifacts" && pwd); PH=$ART/phase-payloads/phd
O=$PH/main_judgeredesign_v1/PHD-MAIN-JUDGEREDESIGN-v1; D=$R/docs/experiments/phd/main_judgeredesign_v1; C=$R/configs/phd/main_judgeredesign_v1; mkdir -p "$O/tmp/mpl" "$D" "$C"
exec docker run --rm --network none --user "$(id -u):$(id -g)" --cpus ${JD_CPUS:-32} --memory ${JD_MEM:-32g} --shm-size 2g \
  --runtime runc -e NVIDIA_VISIBLE_DEVICES=void -e CUDA_VISIBLE_DEVICES= \
  -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONUNBUFFERED=1 -e OMP_NUM_THREADS=${JD_OMP:-8} -e TZ=Asia/Seoul -e JD_STAGE=${JD_STAGE:-ga3} -e GT_STAGE=${JD_STAGE:-ga3} -e JR_STAGE=${JD_STAGE:-ga3} -e GT_THREADS=${GT_THREADS:-24} \
  -e JD_ARGS="${JD_ARGS:-}" -e MPLCONFIGDIR=/out/tmp/mpl -e TMPDIR=/out/tmp -e JR_TMP=/out/tmp \
  -v "$R:/repo:ro" -v "$ART:/art:ro" -v "$PH/main_judgegt_v1/PHD-MAIN-JUDGEGT-v1:/gt:ro" -v "$PH/main_judgeeval_v1/PHD-MAIN-JUDGEEVAL-v1:/ev:ro" \
  -v "$PH/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1:/jr:ro" -v "$O:/out:rw" -v "$D:/docs:rw" -v "$C:/cfg:rw" -v /dev/shm/jdcc2:/shm:rw -v "$R/configs/phd/main_judgeeval_v1:/evcfg:ro" -v "$R/configs/phd/main_judgerev_v1:/jrcfg:ro" -v /usr/share/fonts/opentype/noto:/fonts:ro \
  -w /repo/scripts/phd/main_judgeredesign_v1 --entrypoint nice jointbuildgs:judgeredesign-v1 -n 19 python -B "$@"
