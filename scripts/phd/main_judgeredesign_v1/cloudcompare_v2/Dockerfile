# PHD-MAIN-JUDGEREDESIGN-v1 덧붙임 1: CloudCompare(공개 구현) M3C2·CSF 플러그인과 SOR 도구, 명령줄(-SILENT, 화면 없음; 가상 화면 xvfb 포함).
# 판 v2.14.beta4(Qt6 필요 → ubuntu 24.04, Qt 6.4): 2.13.2 의 M3C2 명령줄은 핵심점 구름을 매개변수 읽기 뒤에 붙여 '핵심점 법선'(NormalMode=5)을 고를 수 없음.
# v2.14.beta 부터 핵심점 구름을 대화상자 만들 때 넘기도록 고쳐짐(qM3C2Commands.h). 그래서 이 판을 씀.
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends git ca-certificates build-essential cmake qt6-base-dev qt6-tools-dev qt6-svg-dev libqt6opengl6-dev libqt6svg6-dev libgl-dev libglu1-mesa-dev qt6-l10n-tools qt6-tools-dev-tools libeigen3-dev libtbb-dev xvfb xdotool >/dev/null && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 --branch v2.14.beta4 --recursive https://github.com/CloudCompare/CloudCompare.git /src/cc
RUN mkdir /src/cc/build && cd /src/cc/build && cmake .. -DCMAKE_BUILD_TYPE=Release -DPLUGIN_STANDARD_QM3C2=ON -DPLUGIN_STANDARD_QCSF=ON -DCCCORELIB_USE_TBB=OFF -DCMAKE_INSTALL_PREFIX=/opt/cc > /tmp/cmake.log && make -j32 > /tmp/make.log 2>&1 && make install > /dev/null || (tail -30 /tmp/cmake.log; grep -n -i "error" /tmp/make.log | head -20; false)
ENV LD_LIBRARY_PATH=/opt/cc/lib:/opt/cc/lib/cloudcompare QT_QPA_PLATFORM=offscreen
