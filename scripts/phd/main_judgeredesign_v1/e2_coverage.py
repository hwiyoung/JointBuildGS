"""덧붙임 1 3.1: '사전 정보가 없음'(어느 원통에도 들지 않은 MVS 점)을 세고 표본점을 만듦 — 직접 코드로 해도 되는 일(원통에 든 점 세기).
묶음 나 d3_stage1 을 그대로 쓰되 두 번째 계산 대상만 CloudCompare 방식에 맞춤: 첫 계산 원통 안 MVS 점이 0개인 지붕(묶음 나는 4개 미만).
(CloudCompare 는 점 1개 이상이면 값을 내므로 값이 없는 핵심점 = 점 0개.) 여기서 나오는 거리·평균은 쓰지 않고 덮임·표본점만 씀.
-> /out/jdcc/stage1/<prior>__<group>.npz. 사용: run.sh e2_coverage.py [prior ...]"""
from jd_common import *
import d3_stage1 as D3
D3.MINP = 1; D3.SD = OUT/'jdcc'/'stage1'; D3.SD.mkdir(parents=True, exist_ok=True)
if __name__ == '__main__': D3.main(sys.argv[1:] or PRIORS)
