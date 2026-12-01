#!/bin/bash
# 덧붙임 1: CloudCompare 명령줄 실행기. 폴더(들)마다 이름 붙인 컨테이너, 제한 시간 넘으면 그 컨테이너를 끝냄. 실행한 명령줄은 폴더의 cmd.txt 에 남김.
# 사용: e1_cc_run.sh <이미지> <제한초> <폴더> ...   (폴더 = PH 아래 경로, 그 안의 cmd 파일 'cc_args.txt' 한 줄을 CloudCompare 인자로 씀)
IMG=$1; LIM=$2; shift 2
for D in "$@"; do [ -d "$D" ] || continue
  ARGS=$(cat "$D/cc_args.txt"); NAME=jdcc_$(echo "$D" | md5sum | cut -c1-10)
  echo "docker run --rm --name $NAME --memory 32g --cpus 32 --network none --user $(id -u):$(id -g) -v $D:/w -w /w $IMG nice -n 19 /opt/cc/bin/CloudCompare $ARGS" > "$D/cmd.txt"
  T0=$(date +%s)
  timeout --foreground $LIM docker run --rm --name $NAME --memory 32g --cpus 32 --network none --user $(id -u):$(id -g) -v "$D":/w -w /w $IMG nice -n 19 /opt/cc/bin/CloudCompare $ARGS > "$D/cc.log" 2>&1
  RC=$?; if [ $RC -eq 124 ]; then docker kill $NAME >/dev/null 2>&1; echo "TIMEOUT $LIM s" >> "$D/cc.log"; fi
  echo "RC $RC $(( $(date +%s) - T0 )) s $D"
done
