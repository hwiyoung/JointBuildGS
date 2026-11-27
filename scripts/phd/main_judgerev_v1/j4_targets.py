"""2.4 두 갈래 합치기와 목표 면 조각(참값 읽지 않음; 경우 열은 표 나누기용 정답 코드). 덧붙임 1 반영: 갈래 나 = branchb2(m3c2 ⓐ, ③ 새 기준).
판(갈래 가 / 갈래 나):
  판 4 v2 / -,  판 4 + C(③ 지금) / -,  판 4 + C(③ 새) / -,  새 판 = 판 4 + C(③ 새) / 새 면(③ 새),  새 판(③ 지금) = 판 4 + C / 새 면(③ 지금),
  새 판(비율 0.3·0.7), 새 판(높이 2.0·3.0, 평평함 0.10·0.30), 영상 단독, 사전 정보 단독.
판정 코드: 0 두 자료, 1 영상, 2 사전 정보(영상 없음), 3 사전 정보(영상 틀림), 4 새 면. 경우 코드: 가3 정답(0..5, -1), 10 새 면.
-> /out/jr/pieces/<prior>__<판>.npz, /out/jr/target_surface_<prior>.npz, 표 사2/t3_branchb_stages·sens, 사2/t9_m3c2_pairs. 사용: run.sh j4_targets.py"""
from jr_common import *
import pandas as pd
from scipy.spatial import cKDTree
J = jcfg(); BF = J['branch_b']['building_face']; A1 = J['addendum1']; PD = JR/'pieces'; PD.mkdir(parents=True, exist_ok=True)
PLANS = ['판 4 v2', '판 4 + C', '판 4 + C(③ 새)', '새 판', '새 판(③ 지금)', '영상 단독', '사전 정보 단독']
SENS = [('새 판(높이 2.0)', 2.0, .15, .5), ('새 판(높이 3.0)', 3.0, .15, .5), ('새 판(평평함 0.10)', 2.5, .10, .5), ('새 판(평평함 0.30)', 2.5, .30, .5), ('새 판(비율 0.3)', 2.5, .15, .3), ('새 판(비율 0.7)', 2.5, .15, .7)]
ALLPLANS = PLANS + [s[0] for s in SENS]
def site_of(B, b): s = B[b].get('experiment_sites') or ['-']; return SITES.get(s[0], s[0])
def branch_b_all(prior, B):
    parts = []
    for f in sorted((JR/'branchb2').glob('*.npz')) + sorted((JR/'branchb2_add').glob('*.npz')):
        z = loadz(f); bn = np.array([str(x) for x in z['buildings']])[z['bidx']]; keep = np.isin(bn, list(B))
        if not keep.any(): continue
        q = {k: z[k][keep] for k in ['xyz', 'normal', 'kind', 'hag', 'ring_status', 'ring_s', 'n_win', 'cons_win', 'cons_all', 'target', 'uM', 'uM_src', 'ref_pos', f'{prior}_res', f'{prior}_cand', f'{prior}_d', f'{prior}_L', f'{prior}_patch', f'{prior}_sigma_P']}
        q['building'] = bn[keep]; parts.append(q)
    S = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    for k in ['res', 'cand', 'd', 'L', 'patch', 'sigma_P']: S[k] = S.pop(f'{prior}_{k}')
    return S
def perp_t1(n):
    a = np.where(np.abs(n[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); u = np.cross(a, n); return u/np.linalg.norm(u, axis=1, keepdims=True)
def merge(ga, nb_c):
    if not len(nb_c) or not len(ga['c']): return np.zeros(len(nb_c), bool)
    _, j = cKDTree(ga['c']).query(nb_c, workers=24); c = ga['c'][j]; m = ga['n'][j]; u = ga['t1'][j]; u = u - np.einsum('ij,ij->i', u, m)[:, None]*m; u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(m, u)
    x = nb_c - c; dn = np.einsum('ij,ij->i', x, m); return (np.abs(dn) <= J['merge']['normal_m'][0]) & (np.abs(np.einsum('ij,ij->i', x, u)) <= .125) & (np.abs(np.einsum('ij,ij->i', x, v)) <= .125)
def dedupe(c):
    g = np.floor(c/0.25).astype(np.int64); _, first = np.unique(g, axis=0, return_index=True); k = np.zeros(len(c), bool); k[first] = True; return k
def main():
    T = Timer(); B = buildings(JS); Bf = buildings('full'); stages = []; sens_rows = []; pair_rows = []; Bsc = dict(B)
    if JS == 'ga3' and (JR/'cases_added.json').exists(): Bsc.update({b: Bf[b] for b in json.loads((JR/'cases_added.json').read_text())['added']})
    import g8_score as G8
    for prior in PRIORS:
        Z = loadz(JR/f'judgeC_{prior}.npz'); D_ = loadz(JR/f'judgeD_{prior}.npz'); idx = Z['patch_index']; assert np.array_equal(D_['patch_index'], idx)
        P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'prior_height_m', 'kind', 'building', 'place'])
        ph = P['prior_height_m'][idx]; nrm = P['normal'][idx]; good = np.isfinite(ph) & np.isfinite(nrm).all(1); cen = P['centre'][idx]; t1 = P['tangent1'][idx]; kind = P['kind'][idx]; bld = P['building'][idx]; place = P['place'][idx]
        tP = np.array([tauP(prior, k) for k in kind]); sP = Z['sP']; uM = Z['uM']
        def ga(hT, j4, tau, sig):
            m = good & np.isfinite(hT); return dict(c=(cen + (ph + np.nan_to_num(hT))[:, None]*nrm)[m], n=nrm[m], t1=t1[m], judg=j4[m].astype(np.int8), tau=tau[m], sigma=sig[m], case=Z['answer'][m].astype(np.int16), place=place[m].astype(np.int8),
                                                    building=bld[m], kind=kind[m], branch=np.zeros(m.sum(), np.int8), patch=idx[m], uM_src=Z['uM_src'][m])
        sig2 = lambda j4: np.where(j4 == 0, sP*uM/np.sqrt(sP**2 + uM**2), np.where(j4 == 1, uM, sP))
        GA = {'판 4 v2': ga(Z['hT_v2'], Z['J4_v2'], Z['tauT_v2'], sig2(Z['J4_v2'])), '판 4 + C': ga(Z['hT'], Z['J4'], Z['tauT'], sig2(Z['J4'])),
              '영상 단독': ga(Z['hb'], np.ones(len(idx), np.int8), np.full(len(idx), tauI()), uM), '사전 정보 단독': ga(np.zeros(len(idx)), np.full(len(idx), 2, np.int8), tP, sP)}
        for r in [.5, .3, .7]: vn = f'새 기준(비율 > {r})'; GA[f'③ 새 {r}'] = ga(D_[f'hT|{vn}'], D_[f'J4|{vn}'], D_[f'tau|{vn}'], sig2(D_[f'J4|{vn}']))
        S = branch_b_all(prior, Bsc); ns = len(S['xyz']); area = lambda m: float(m.sum())*0.0625; ten = np.isin(S['building'], list(B))
        psel = np.flatnonzero(np.isin(P['building'], list(Bsc))); _, pj = cKDTree(P['centre'][psel]).query(S['xyz'], distance_upper_bound=1.0)
        splace = np.where(pj < len(psel), P['place'][psel[np.minimum(pj, len(psel)-1)]], -1).astype(np.int8)
        cand = S['cand']; res = S['res']; flatok = S['ring_status'] == 0; frac = np.where(S['n_win'] >= 4, S['cons_win']/np.maximum(S['n_win'], 1), np.nan)
        def nb(hmin, fmax, crit):
            pb = cand & (S['hag'] >= hmin) & flatok & (S['ring_s'] <= fmax)
            p3 = pb & ((np.nan_to_num(S['cons_all']) >= 4) if crit == 'old' else ((S['n_win'] >= 4) & (np.nan_to_num(frac) > crit))); return pb, p3
        def piecesB(sel):
            return dict(c=S['target'][sel], n=S['normal'][sel], t1=perp_t1(S['normal'][sel]), judg=np.full(sel.sum(), 4, np.int8), tau=np.full(sel.sum(), tauI()), sigma=S['uM'][sel], case=np.full(sel.sum(), 10, np.int16),
                        place=splace[sel], building=S['building'][sel], kind=S['kind'][sel], branch=np.ones(sel.sum(), np.int8), patch=np.full(sel.sum(), -1), uM_src=S['uM_src'][sel])
        def cat(a, b): return {k: np.concatenate([a[k], b[k]]) for k in a}
        def finish(name, pcs):
            k = dedupe(pcs['c']); pcs = {kk: v[k] for kk, v in pcs.items()}; savez(PD/f'{prior}__{name}.npz', **pcs); return int((~k).sum())
        for nm, src in [('판 4 v2', '판 4 v2'), ('판 4 + C', '판 4 + C'), ('판 4 + C(③ 새)', '③ 새 0.5'), ('사전 정보 단독', '사전 정보 단독')]: finish(nm, GA[src])
        runs = [('새 판', BF['height_m'][0], BF['flat_nmad_m'][0], .5, '③ 새 0.5'), ('새 판(③ 지금)', 2.5, .15, 'old', '판 4 + C')] + [(n_, h_, f_, r_, f'③ 새 {r_}') for n_, h_, f_, r_ in SENS]
        for name, hmin, fmax, crit, gsrc in runs:
            pb, p3 = nb(hmin, fmax, crit); drop = np.zeros(ns, bool); drop[p3] = merge(GA[gsrc], S['target'][p3]); fin_ = p3 & ~drop; dd = finish(name, cat(GA[gsrc], piecesB(fin_)))
            for sn, km in [('지붕', S['kind'] == 1), ('벽', S['kind'] == 2), ('모두', np.ones(ns, bool))]:
                for scope_n, sc in [('10동', ten), ('더한 건물', ~ten)]:
                    k_ = km & sc
                    r = dict(prior=PN[prior], scope=scope_n, surface=sn, plan=name, samples_m2=area(k_), a_same_drop_m2=area(k_ & (res == SAME_)), a_Lnone_drop_m2=area(k_ & (res == L_NONE)), a_refnone_drop_m2=area(k_ & (res == REF_NONE)),
                             a_diff_m2=area(k_ & (res == DIFF_)), a_cmpnone_m2=area(k_ & (res == CMP_NONE)), a_pass_m2=area(k_ & cand),
                             b_height_fail_m2=area(k_ & cand & (S['hag'] < hmin)), b_ring_fail_m2=area(k_ & cand & (S['hag'] >= hmin) & ~flatok), b_flat_fail_m2=area(k_ & cand & (S['hag'] >= hmin) & flatok & (S['ring_s'] > fmax)),
                             b_pass_m2=area(k_ & pb), step3_cannot_count_m2=area(k_ & pb & ~(S['n_win'] >= 4)) if crit != 'old' else np.nan, step3_fail_m2=area(k_ & pb & ~p3), step3_pass_m2=area(k_ & p3),
                             merged_drop_m2=area(k_ & p3 & drop), final_m2=area(k_ & fin_), dedupe_dropped_pieces=dd)
                    (stages if name in ('새 판', '새 판(③ 지금)') else sens_rows).append(r)
            if name == '새 판':
                st = np.zeros(ns, np.int8); st[cand] = 1; st[pb] = 2; st[p3] = 3; st[fin_] = 4
                savez(JR/f'branchb_state_{prior}.npz', xyz=S['xyz'], target=S['target'], normal=S['normal'], kind=S['kind'], building=S['building'], state=st, merged=drop)
                ts = loadz(PD/f'{prior}__새 판.npz')
                savez(JR/f'target_surface_{prior}.npz', piece=np.arange(len(ts['c'])), centre=ts['c'], normal=ts['n'], size_m=np.full(len(ts['c']), .25), branch=np.where(ts['branch'] == 0, '가', '나'), judgment=ts['judg'],
                      target_position=ts['c'], sigma=ts['sigma'], uM_src=np.array(['고리', 'C', '없음'])[np.where(ts['uM_src'] < 0, 2, ts['uM_src'])], building=ts['building'], site=np.array([site_of(Bf, b) for b in ts['building']]),
                      kind=np.where(ts['kind'] == 1, '지붕', '벽'), place=np.array([PLACE[int(x)] for x in ts['place']]), case=ts['case'])
        drop = np.zeros(ns, bool); drop[cand] = merge(GA['영상 단독'], S['target'][cand]); finish('영상 단독', cat(GA['영상 단독'], piecesB(cand & ~drop)))
        # 덧붙임 1 1절: 두 갈래의 d, L, u_M, σ_P 분포와 같은 면 짝
        pos = -np.ones(int(idx.max()) + 1, np.int64); pos[idx] = np.arange(len(idx)); d8 = G8.Data(prior, cfg()); S1 = d8.S1; d1 = S1['d_mean'][:, 2]; L1 = 1.96*(np.sqrt(uM**2 + sP**2 + S1['sigma_W']**2) + np.abs(S1['r_m']))
        q = lambda a: np.nanpercentile(a, [10, 50, 90]) if np.isfinite(a).any() else [np.nan]*3
        from scipy.stats import ks_2samp
        for sn, k1, kb in [('지붕', kind == 1, S['kind'] == 1), ('벽', kind == 2, S['kind'] == 2)]:
            if not k1.any(): continue
            for nm_, a1, ab in [('d', d1, S['d']), ('L', L1, S['L']), ('u_M', uM, S['uM']), ('σ_P', sP, S['sigma_P'])]:
                x1 = q(a1[k1]); xb = q(ab[kb & ten]); pair_rows.append(dict(prior=PN[prior], surface=sn, quantity=nm_, A_p10=x1[0], A_p50=x1[1], A_p90=x1[2], B_p10=xb[0], B_p50=xb[1], B_p90=xb[2]))
            sm = kb & ten & (res == SAME_) & (S['patch'] >= 0); pq = S['patch'][sm]; pp = np.where(pq < pos.size, pos[np.minimum(pq, pos.size - 1)], -1); okp = pp >= 0
            if okp.any():
                for lab, a_, b_ in [('짝 d: d(①, 만난 패치) 대 −d(ⓐ 같다)', d1[pp[okp]], -S['d'][sm][okp]), ('짝 L: L(①) 대 L(ⓐ)', L1[pp[okp]], S['L'][sm][okp])]:
                    f_ = np.isfinite(a_) & np.isfinite(b_)
                    if f_.sum() < 10: continue
                    pair_rows.append(dict(prior=PN[prior], surface=sn, quantity=lab, pairs=int(f_.sum()), A_p10=np.percentile(a_[f_], 10), A_p50=np.median(a_[f_]), A_p90=np.percentile(a_[f_], 90),
                                          B_p10=np.percentile(b_[f_], 10), B_p50=np.median(b_[f_]), B_p90=np.percentile(b_[f_], 90), ks=ks_2samp(a_[f_], b_[f_]).statistic, median_abs_diff=np.median(np.abs(a_[f_] - b_[f_]))))
        print('PIECES', prior, round(T.s()), flush=True)
    note = ('2.3 갈래 나 단계별 넓이(m², 표본점 수 x 0.0625, 덧붙임 1 m3c2 ⓐ). a_same/Lnone/refnone_drop = ⓐ 버림(같다·한계 없음·기준 값 없음), a_pass = 다르다 + 비교 값 없음 = 후보, '
            'ⓑ 탈락 셋 + b_pass = a_pass, step3_fail + step3_pass = b_pass(셀 수 없음은 fail 에 듦), merged_drop + final = step3_pass')
    write('사2', 't3_branchb_stages', pd.DataFrame(stages), note); write('사2', 't3_branchb_sens', pd.DataFrame(sens_rows), '2.3 민감도: ⓑ 높이·평평함, ③ 비율 문턱마다 남는 넓이(m²)')
    write('사2', 't9_m3c2_pairs', pd.DataFrame(pair_rows), '덧붙임 1 1절: 두 갈래 d·L·u_M·σ_P 분포(10·50·90 % 값; A = 갈래 가 10동 사전 정보 패치(C 채움), B = 갈래 나 10동 영상 표본점)와 같은 면 짝(ⓐ 같다 표본점과 그 축이 만난 사전 정보 패치): ks = 두 표본 KS 통계, median_abs_diff = 짝 차이 절댓값 중앙값')
    chk = [dict(prior=r['prior'], scope=r['scope'], surface=r['surface'], plan=r['plan'], a=bool(np.isclose(r['a_same_drop_m2'] + r['a_Lnone_drop_m2'] + r['a_refnone_drop_m2'] + r['a_pass_m2'], r['samples_m2'])),
                b=bool(np.isclose(r['b_height_fail_m2'] + r['b_ring_fail_m2'] + r['b_flat_fail_m2'] + r['b_pass_m2'], r['a_pass_m2'])), c=bool(np.isclose(r['step3_fail_m2'] + r['step3_pass_m2'], r['b_pass_m2'])),
                d=bool(np.isclose(r['merged_drop_m2'] + r['final_m2'], r['step3_pass_m2']))) for r in stages]
    ok = all(c['a'] and c['b'] and c['c'] and c['d'] for c in chk); dump(TD/'사2'/'checks_stages.json', dict(at=now(), rows=chk, all=ok, scientific_verdict=None)); jprogress(f'2.4 조각 끝 {T.s():.0f} s, 단계 합 점검 {ok}')
if __name__ == '__main__': main()
