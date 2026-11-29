"""묶음 하2(덧붙임 7) 2절: 그림마다 건물 고르기(t49_figure_buildings). 참값은 채점·분류·귀속·건물 고르기에만. 판단 규칙·값 그대로.
지표(건물마다, 넓이 = 목표 점 x 1/400 m² 또는 솎은 참값 점 x 0.0025 m²; 잴 수 있음 = 관측 0.5 m · 정답 있음 · 거리 있음):
 fig46 LoD2 판단 판 F(0.15 m, 지붕+벽) / 고르기 = 중앙값에 가장 가까운 한 동
 fig43 LoD2 지붕·벽: 참값 변화 & 판단 오관측 & 거리 > 0.30 m 넓이
 fig47 항공 LiDAR 지붕·LoD2 지붕: 참값 오관측 & 판단 변화 & 거리 > 0.30 m 넓이
 fig42 항공 LiDAR 벽: 영상 단독으로 덮이나 판단으로 안 덮이는 솎은 참값 벽 점 넓이(0.15 m, 덧붙임 6 t44 와 같은 정의)
 fig48 LoD2 지붕: 틀림(> 0.15 m) & σ < 맞은 신호 σ 중앙값(덧붙임 6 t43 의 0.15 m 값) 넓이
 fig45 LoD2: 신규 조각 틀림(> 0.15 m) 넓이
 fig44 LoD2 지붕: 참값 변화·오관측 & 판단 일치 & 0.15 < 거리 <= 0.30 m 넓이
고르기: 그 자료의 잴 수 있는 목표 넓이가 20 m² 안인 건물은 뺌. 최악 = 지표 가장 큼, 중앙 = 지표 > 0 인 건물의 지표 중앙값에 가장 가까움(fig46 은 F 의 중앙값).
-> /docs/full/tables/하2/t49_figure_buildings, /out/jr_full/ha2/bmetrics.json. 사용: JR_STAGE=full run.sh j58a_ha2_select.py"""
from jr_common import *
import pandas as pd
import j11_tables as J11
HA = CJ/'judgerev_v1_ha2_v1.json'; assert json.loads((CJ/'judgerev_v1_ha2_v1.lock.json').read_text())['config_sha256'] == sha(HA), 'ha2 v1 config changed after lock'
H = json.loads(HA.read_text()); AG = H['truth_point_area_m2'][0]; AMIN = H['figure_min_area_m2'][0]; NCAND = H['figure_candidates'][0]
SUB = '하2'; HD = JR/'ha2'; JUD = '설정 1 판단'; IMG = '영상 단독'; PRI = '사전 정보 단독'
def tl(prior, plan, keys):
    z = np.load(JR/'eval_v2'/f'{prior}__{plan}.npz', mmap_mode='r'); t = {k: np.asarray(z['t_' + k]) for k in keys}; t['obs05'] = np.load(J11.OD/f'10__{prior}__{plan}.npz')['obs05']
    t['meas'] = t['obs05'] & (t['case'] != 5) & np.isfinite(t['dist']); t['d'] = np.nan_to_num(t['dist'], nan=np.inf); return t, z
def bsum(bidx, w, nb): return np.bincount(bidx, weights=w.astype(np.float64), minlength=nb)
def main():
    T = Timer(); Bsc = sorted(buildings(JS)); bl = np.array(Bsc); bpos = {b: i for i, b in enumerate(Bsc)}; nb = len(Bsc); M = {}
    gb = np.load(HD/'gt_building.npz')['building']; keep = np.load(JR/'eval_v6'/'thin_10.npz')['keep_0050']; gbi = np.array([bpos.get(b, -1) for b in gb]) if False else pd.Series(gb).map(bpos).fillna(-1).astype(int).to_numpy()
    t43 = pd.read_csv(TD/'하'/'t43_strength.csv'); sig_med = float(t43[(t43.data == 'LoD2 지붕') & (t43.case == '전체') & np.isclose(t43.tau, .15)].right_p50.iloc[0])
    for prior in PRIORS:
        pj = loadz(JR/'pieces'/f'{prior}__{JUD}.npz', ['building', 'sigma']); pbi = pd.Series(pj['building']).map(bpos).fillna(-1).astype(int).to_numpy()
        t, z = tl(prior, JUD, ['dist', 'case', 'judg', 'kind', 'branch', 'piece']); bi = pbi[t['piece']]; ok = bi >= 0; bi_ = np.where(ok, bi, 0); m = t['meas'] & ok
        for kk, sn in [(1, '지붕'), (2, '벽'), (0, '모두')]:
            km = m & ((t['kind'] == kk) if kk else True); M[f'{PN[prior]}|{sn}|base'] = bsum(bi_, km, nb)/400
        if prior == 'LoD2':
            r = m & (t['d'] <= .15); M['LoD2|모두|P015_n'] = bsum(bi_, m, nb); M['LoD2|모두|P015_ok'] = bsum(bi_, r, nb)
            for kk, sn in [(1, '지붕'), (2, '벽')]:
                km = m & (t['kind'] == kk); M[f'fig43|LoD2 {sn}|030'] = bsum(bi_, km & (t['case'] == 1) & (t['judg'] == 3) & (t['d'] > .30), nb)/400; M[f'fig43|LoD2 {sn}|015'] = bsum(bi_, km & (t['case'] == 1) & (t['judg'] == 3) & (t['d'] > .15), nb)/400
            km = m & (t['kind'] == 1); sg = pj['sigma'][t['piece']]
            M['fig48|LoD2 지붕|015'] = bsum(bi_, km & (t['d'] > .15) & (np.nan_to_num(sg, nan=np.inf) < sig_med), nb)/400
            M['fig45|LoD2|015'] = bsum(bi_, m & (t['branch'] == 1) & (t['d'] > .15), nb)/400
            M['fig44|LoD2 지붕|015_030'] = bsum(bi_, km & np.isin(t['case'], [1, 2]) & (t['judg'] == 0) & (t['d'] > .15) & (t['d'] <= .30), nb)/400
        for sn, kk in [('지붕', 1)]:
            km = m & (t['kind'] == kk)
            for x, tt in [(.30, '030'), (.15, '015')]: M[f'fig47|{PN[prior]} {sn}|{tt}'] = bsum(bi_, km & (t['case'] == 2) & (t['judg'] == 1) & (t['d'] > x), nb)/400
        del t, z
        # 완전성(판단 F 용)과 잃은 벽
        zj = np.load(JR/'eval_v2'/f'{prior}__{JUD}.npz', mmap_mode='r'); dj = np.nan_to_num(np.asarray(zj['g_dist']), nan=np.inf); gk = np.asarray(zj['g_kind']); ok = keep & (gbi >= 0); gbi_ = np.maximum(gbi, 0)
        if prior == 'LoD2': M['LoD2|모두|R015_n'] = bsum(gbi_, ok, nb); M['LoD2|모두|R015_ok'] = bsum(gbi_, ok & (dj <= .15), nb)
        if prior == 'ALS':
            di = np.nan_to_num(np.asarray(np.load(JR/'eval_v2'/f'{prior}__{IMG}.npz', mmap_mode='r')['g_dist']), nan=np.inf)
            M['fig42|항공 LiDAR 벽|015'] = bsum(gbi_, ok & (gk == 2) & (di <= .15) & (dj > .15), nb)*AG; M['항공 LiDAR|벽|truth'] = bsum(gbi_, ok & (gk == 2), nb)*AG
        print('PRIOR', prior, round(T.s()), flush=True)
    P = 100*M['LoD2|모두|P015_ok']/np.maximum(M['LoD2|모두|P015_n'], 1); R = 100*M['LoD2|모두|R015_ok']/np.maximum(M['LoD2|모두|R015_n'], 1); M['fig46|LoD2|F015'] = np.where(P + R > 0, 2*P*R/np.maximum(P + R, 1e-9), np.nan)
    spec = [('fig46_overview', 'LoD2', 'fig46|LoD2|F015', None, 'LoD2|모두|base', '판단 F(0.15 m, 지붕+벽) %'),
            ('fig43_change_reverted', 'LoD2 지붕', 'fig43|LoD2 지붕|030', 'fig43|LoD2 지붕|015', 'LoD2|지붕|base', '참값 변화·판단 오관측·> 0.30 m 넓이 m²'),
            ('fig43_change_reverted', 'LoD2 벽', 'fig43|LoD2 벽|030', 'fig43|LoD2 벽|015', 'LoD2|벽|base', '참값 변화·판단 오관측·> 0.30 m 넓이 m²'),
            ('fig47_misobs_passed', '항공 LiDAR 지붕', 'fig47|항공 LiDAR 지붕|030', 'fig47|항공 LiDAR 지붕|015', '항공 LiDAR|지붕|base', '참값 오관측·판단 변화·> 0.30 m 넓이 m²'),
            ('fig47_misobs_passed', 'LoD2 지붕', 'fig47|LoD2 지붕|030', 'fig47|LoD2 지붕|015', 'LoD2|지붕|base', '참값 오관측·판단 변화·> 0.30 m 넓이 m²'),
            ('fig42_als_wall', '항공 LiDAR 벽', 'fig42|항공 LiDAR 벽|015', None, '항공 LiDAR|벽|truth', '영상 단독은 덮고 판단은 못 덮은 참값 벽 넓이(0.15 m) m²'),
            ('fig48_strength_map', 'LoD2 지붕', 'fig48|LoD2 지붕|015', None, 'LoD2|지붕|base', f'틀림(> 0.15 m)·σ < {sig_med:.3f} m 넓이 m²'),
            ('fig45_newface_wrong', 'LoD2', 'fig45|LoD2|015', None, 'LoD2|모두|base', '신규 틀림(> 0.15 m) 넓이 m²'),
            ('fig44_step1_averaged', 'LoD2 지붕', 'fig44|LoD2 지붕|015_030', None, 'LoD2|지붕|base', '참값 변화·오관측·판단 일치·0.15~0.30 m 넓이 m²')]
    rows = []; pick = {}
    for fig, dn, key, key2, base, lab in spec:
        v = M[key]; a = M[base]; el = np.flatnonzero((a >= AMIN) & np.isfinite(v)); order = el[np.argsort(-v[el], kind='stable')]; rank = {int(i): r + 1 for r, i in enumerate(order)}
        pos = el[v[el] > 0] if fig != 'fig46_overview' else el; med = float(np.median(v[pos])) if len(pos) else np.nan; near = pos[np.argsort(np.abs(v[pos] - med), kind='stable')]
        def row(i, role, rk=None): return dict(figure=fig, data=dn, role=role, building=bl[i], metric=lab, value=float(v[i]), value_015=float(M[key2][i]) if key2 else np.nan, rank_desc=rank[int(i)], eligible=len(el), median_of=float(med), base_area_m2=float(a[i]))
        sel = [] if fig == 'fig46_overview' else [row(order[0], '고름: 최악')]
        sel.append(row(near[0], '고름: 중앙값에 가장 가까움')); rows += sel; pick[f'{fig}|{dn}'] = [r['building'] for r in sel]
        rows += [row(i, '후보: 상위 10') for i in order[:NCAND]] + [row(i, '후보: 중앙값 주변 10') for i in near[:NCAND]]
    d = pd.DataFrame(rows); write(SUB, 't49_figure_buildings', d, '그림마다 고른 건물과 후보(상위 10, 중앙값 주변 10). value = 지표(0.30 m 그림은 0.30 m 값, value_015 = 같은 지표 0.15 m), rank_desc = 지표 큰 차례 순위(그 자료 잴 수 있는 목표 넓이 >= 20 m² 인 건물 가운데), median_of = 지표 > 0 건물의 중앙값(fig46 = F 중앙값). 참값은 고르기에만')
    dump(HD/'bmetrics.json', dict(at=now(), buildings=Bsc, metrics={k: v.tolist() for k, v in M.items()}, sigma_right_median_LoD2_roof_015=sig_med, pick=pick, scientific_verdict=None))
    jprogress(f'묶음 하2 t49 건물 고르기 끝: {pick}, {T.s():.0f} s'); print('PICK', json.dumps(pick, ensure_ascii=False), flush=True)
if __name__ == '__main__': main()
