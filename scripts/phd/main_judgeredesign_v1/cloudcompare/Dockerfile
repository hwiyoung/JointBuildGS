# PHD-MAIN-JUDGEREDESIGN-v1 2.2: CloudCompare(공개 구현) M3C2 플러그인 — 정밀도 지도 방식 대조용. 판 v2.13.2, 명령줄(-SILENT, 화면 없음).
FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends git ca-certificates build-essential cmake qtbase5-dev qttools5-dev libqt5opengl5-dev libqt5svg5-dev libeigen3-dev libtbb-dev xvfb >/dev/null && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 --branch v2.13.2 --recursive https://github.com/CloudCompare/CloudCompare.git /src/cc
RUN mkdir /src/cc/build && cd /src/cc/build && cmake .. -DCMAKE_BUILD_TYPE=Release -DPLUGIN_STANDARD_QM3C2=ON -DCCCORELIB_USE_TBB=OFF -DCMAKE_INSTALL_PREFIX=/opt/cc > /tmp/cmake.log && make -j32 > /tmp/make.log 2>&1 && make install > /dev/null
ENV LD_LIBRARY_PATH=/opt/cc/lib:/opt/cc/lib/cloudcompare QT_QPA_PLATFORM=offscreen
