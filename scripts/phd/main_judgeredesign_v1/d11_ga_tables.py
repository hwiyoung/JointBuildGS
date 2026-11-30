"""2.5 확인 표: 0.36 m 원통(첫 계산) 안 MVS 점 수 분포(자료별 지붕·벽, 중앙값·사분위, 20 개 이상 비율), 가장 높은 건물 높이. 참값 읽지 않음. 사용: run.sh d11_ga_tables.py"""
from jd_common import *
import pandas as pd
rows = []
for prior in PRIORS:
    z = loadz(JD/f'detect_{prior}.npz')
    for kn, kv in [('지붕', 1), ('벽', 2)]:
        m = z['kind'] == kv; n = z['n1'][m].astype(float); a = z['area'][m]
        if not m.any(): rows.append(dict(data=PN[prior], kind=kn, patches=0)); continue
        rows.append(dict(data=PN[prior], kind=kn, patches=int(m.sum()), area_m2=float(a.sum()), q25=np.percentile(n, 25), median=np.median(n), q75=np.percentile(n, 75),
                         pct_ge20_area=100*a[n >= 20].sum()/a.sum(), pct_lt4_area=100*a[n < 4].sum()/a.sum()))
write('t_2_5_cylinder_counts', pd.DataFrame(rows), '2.5: 지름 0.36 m·반길이 1 m 원통 첫 계산 안 MVS 점 수(모든 사전 정보 면 조각). 20 개 이상·4 개 미만은 면적 비율', sub='가')
h = json.load(open(OUT/'hmax.json')); write('t_2_5_tallest', pd.DataFrame([h]), '2.5: 범위 안 가장 높은 건물 높이(두 번째 계산 반길이, [제안])', sub='가'); print(rows, h)
