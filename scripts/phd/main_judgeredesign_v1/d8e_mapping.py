"""7.2 대응표: 앞 작업 참값 분류(judgeC answer: 0 일치·1 변화·2 오관측·3 미관측·4 둘 다 틀림·5 정답 없음, 사전 정보 면 밖 = 10 신규) x 이번 참값 분류 네 가지, 넓이(m²)와 앞 분류 안 %.
앞 작업 이름은 앞 작업 j18_tables_v4.py CASES. 사용: run.sh d8e_mapping.py"""
from jd_common import *
import pandas as pd
SUB = '나' if JS == 'ga3' else '다'; NM = {0: '일치', 1: '변화', 2: '오관측', 3: '미관측', 4: '둘 다 틀림', 5: '정답 없음', 10: '신규', -3: '앞 작업 판단 없음'}
rows = []
for prior in PRIORS:
    Dz = loadz(JD/f'detect_{prior}.npz', ['patch']); Zc = loadz(JRP.parent/('jr' if JS == 'ga3' else 'jr_full')/f'judgeC_{prior}.npz', ['patch_index', 'answer'])
    am = np.full(int(max(Zc['patch_index'].max(), Dz['patch'].max())) + 1, -3, np.int16); am[Zc['patch_index']] = Zc['answer']
    S = pd.read_csv(OUT/'surfaces'/SUB/f'surfaces_{prior}.csv.gz', usecols=['surface', 'surface_kind', 'area_m2', 'source', 'truth_class_015', 'truth_class_030'])
    pr = S['source'] == '사전 정보 국소 표면'; case = np.full(len(S), 10, np.int16); case[pr.to_numpy()] = am[S.loc[pr, 'surface'].to_numpy().astype(np.int64)]
    S['prev'] = [NM.get(int(c), f'앞 작업 코드 {int(c)}') for c in case]
    for tau, col in [(0.15, 'truth_class_015'), (0.30, 'truth_class_030')]:
        for kn, g in S.groupby('surface_kind', sort=False):
            t = g.pivot_table(index='prev', columns=col, values='area_m2', aggfunc='sum', fill_value=0)
            for prev, r in t.iterrows():
                tot = r.sum(); rows.append(dict(data=f'{PN[prior]} {kn}', tau_m=tau, previous_class=prev, area_m2=tot, **{f'{c}_m2': r[c] for c in t.columns}, **{f'{c}_pct': 100*r[c]/tot if tot else np.nan for c in t.columns}))
write('t11_class_mapping', pd.DataFrame(rows).fillna(0), '7.2 대응표: 앞 작업 참값 분류(줄) x 이번 참값 분류(칸). 넓이 m² 와 앞 분류 넓이에 대한 %. 사전 정보 면 밖 조각 = 신규', sub=SUB); print('done')
