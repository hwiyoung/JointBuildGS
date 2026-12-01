"""덧붙임 2 2절: '사전 정보가 없음' = 정제된 MVS 점 가운데 어느 원통에도 들지 않은 점(세는 방식·0.25 m 표본 = 덧붙임 1 e2_coverage, 묶음 나 d3_stage1 그대로, 두 번째 원통은 점 0개 지붕).
d3_stage1 의 점 읽기(load_region)만 정제된 MVS 점군으로 바꿈(지운 점 합집합 뺌). 표본점 법선(pca)은 묶음 나와 같이 구역 파일(정제 전)에서 셈 [기록].
여기서 나오는 거리·평균은 쓰지 않고 덮임·표본점·표본점 목표 거리만 씀. -> /out/jdcc2/stage1/<prior>__<group>.npz. 사용: run2.sh g2_cov.py [prior ...]"""
from g_common import *
import d3_stage1 as D3
D3.MINP = 1; D3.SD = JC2/'stage1'; D3.SD.mkdir(parents=True, exist_ok=True)
_lr = D3.load_region
def load_refined(tiles, keep_fn):
    X, T, L = _lr(tiles, keep_fn); k = ~is_removed(tkey(T, L)); return X[k], T[k], L[k]
D3.load_region = load_refined
if __name__ == '__main__': D3.main(sys.argv[1:] or PRIORS)
