"""2.5 사전 확인(설정 잠금 전, 참값 읽지 않음): 범위 건물·구역, 국소 표면 넓이 합, 사전 정보 높이 값, 항공 LiDAR 정합 이동, 원통 안 점 수 시험(한 구역)."""
import os; os.environ.setdefault('JD_STAGE', 'ga3')
from jd_common import *
from scipy.spatial import cKDTree
B, site = scope_buildings(); print(len(B), {b: (site[b], B[b]['tiles'], B[b].get('als_shift_m')) for b in B})
print('row keys', list(next(iter(B.values())).keys()))
for p in PRIORS:
    P = loadz(inp('patches', prior=p), ['building', 'area', 'kind', 'prior_height_m', 'normal', 'centre', 'tile'])
    m = np.isin(P['building'], list(B)); ph = P['prior_height_m'][m]; good = np.isfinite(ph) & np.isfinite(P['normal'][m]).all(1)
    print(p, 'patches', m.sum(), 'area', P['area'][m].sum(), 'area good', P['area'][m][good].sum(), 'kind', np.unique(P['kind'][m], return_counts=True), 'ph', np.nanpercentile(ph, [0, 50, 100]), 'nan', (~np.isfinite(ph)).sum())
    Bf = buildings('full'); mf = np.isin(P['building'], list(Bf)); print(p, 'full patches', mf.sum(), 'area', P['area'][mf].sum(), 'all patches incl context', len(P['area']))
