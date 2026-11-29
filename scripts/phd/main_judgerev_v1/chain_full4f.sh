#!/bin/bash
# 151동 사슬 v4f(13:0x): 루트 디스크가 채점 부분 파일(70 GB)로 가득 차 멈춤 -> 부분 파일을 8TB 디스크(tmp/fast_full)로 옮기고 FAST_DIR 도 그곳으로. 깨진 부분 파일은 지우고 다시 셈.
#  지금 도는 채점 끝 -> 지역 나눔 넷을 둘씩 다시(끝낸 지역 부분 파일은 건너뜀) -> 이어 쓰기 -> j10 -> j31 -> j32. 끝나면 logs/full4c_chain.log 에 CHAIN ALL DONE / FAIL.
cd "$(dirname "$0")"; O=../../../../JointBuildGS-artifacts/phase-payloads/phd/main_judgerev_v1/PHD-MAIN-JUDGEREV-v1; P=../../../docs/experiments/phd/main_judgerev_v1/progress.md; F=$1; L=$O/logs/full4c_chain.log
fail(){ echo "CHAIN FAIL $1" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 $1 실패" >> $P; exit 1; }
run(){ local n=$1; shift; echo "- $(date -Iseconds): 151동 사슬 $n 시작" >> $P; env JR_STAGE=full FAST_DIR=$F "$@" > $O/logs/full_$n.log 2>&1 || fail $n; echo "CHAIN DONE $n $(date -Iseconds)" | tee -a $L; echo "- $(date -Iseconds): 151동 사슬 $n 끝" >> $P; }
python3 - "$F/parts" <<"PY" || fail "부분 파일 점검"
import sys, zipfile, pathlib
bad = []
for f in sorted(pathlib.Path(sys.argv[1]).glob("*.npz")):
    try:
        with zipfile.ZipFile(f) as z: z.namelist()
    except Exception: bad.append(f); f.unlink()
print("BAD_PARTS", len(bad), [b.name for b in bad])
PY
ARGS=("설정 1 1단계" "설정 1 1+2단계" "설정 1 1+2+3단계" "설정 1 판단" "영상 단독" "사전 정보 단독")
E="EVAL_V=2 GT_MEM=28g GT_CPUS=30 GT_THREADS=30"
for wave in "LoD2 0/2|ALS 0/2" "LoD2 1/2|ALS 1/2"; do pids=(); IFS='|'; for it in $wave; do unset IFS; pr=${it% *}; sp=${it#* }; n=j5f_e_${pr}_${sp/\//of}
  echo "- $(date -Iseconds): 151동 사슬 $n 시작" >> $P; env JR_STAGE=full FAST_DIR=$F $E JR_PRIORS=$pr JR_SITES=$sp ./run.sh j5f_eval.py "${ARGS[@]}" > $O/logs/full_$n.log 2>&1 & pids+=($!); IFS='|'; done; unset IFS
  for p in ${pids[@]}; do wait $p || fail "j5f 다시"; done; echo "CHAIN DONE j5f wave $(date -Iseconds)" | tee -a $L; done
pids=(); for pr in LoD2 ALS; do env JR_STAGE=full FAST_DIR=$F EVAL_V=2 GT_MEM=32g JR_PRIORS=$pr JR_CONCAT=1 ./run.sh j5f_eval.py "${ARGS[@]}" > $O/logs/full_j5fcat_$pr.log 2>&1 & pids+=($!); done
for p in ${pids[@]}; do wait $p || fail j5fcat; done; echo "CHAIN DONE j5fcat $(date -Iseconds)" | tee -a $L
[ "$(ls $O/jr_full/eval_v2/*.npz | wc -l)" -eq 12 ] || fail "채점 판 12개 아님"
run j10 GT_MEM=32g GT_THREADS=30 ./run.sh j10_obs.py
run j31 GT_MEM=32g GT_THREADS=30 ./run.sh j31_thin.py
run j32 GT_MEM=32g GT_THREADS=30 J32_PROCS=2 ./run.sh j32_tables_v6.py
echo "CHAIN ALL DONE" >> $L
