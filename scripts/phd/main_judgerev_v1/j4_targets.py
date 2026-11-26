"""2.4 두 갈래 합치기와 목표 면 조각(참값 읽지 않음). 판마다 조각 = 가운데(목표 위치), 법선, t1, 판정, τ, 세기, 경우, 자리, 건물, 지붕·벽, 갈래.
판: 판 4 v2 / 판 4 + C / 새 판(+ 갈래 나 새 면, 합치기) / 영상 단독 / 사전 정보 단독, 민감도 새 판(높이 2.0·3.0, 평평함 0.10·0.30).
판정 코드: 0 두 자료, 1 영상, 2 사전 정보(영상 없음), 3 사전 정보(영상 틀림), 4 새 면. 경우 코드: 가3 정답(0 두 자료, 1 영상, 2 영상 틀림, 3 영상 없음, 4 둘 다 틀림, 5 정답 없음, -1 높이 없음), 10 새 면.
-> /out/jr/pieces/<prior>__<판>.npz, /out/jr/target_surface_<prior>.npz(새 판), 표 사2/t3_branchb_stages·t3_branchb_sens. 사용: run.sh j4_targets.py"""
from jr_common import *
import pandas as pd
from scipy.spatial import cKDTree
J = jcfg(); BF = J['branch_b']['building_face']; PD = JR/'pieces'; PD.mkdir(parents=True, exist_ok=True)
PLANS = ['판 4 v2', '판 4 + C', '새 판', '영상 단독', '사전 정보 단독']
SENS = [('새 판(높이 2.0)', 2.0, .15), ('새 판(높이 3.0)', 3.0, .15), ('새 판(평평함 0.10)', 2.5, .10), ('새 판(평평함 0.30)', 2.5, .30)]
def site_of(B, b): s = B[b].get('experiment_sites') or ['-']; return SITES.get(s[0], s[0])
def branch_b_all(prior, B):
    """갈래 나 표본점 모두(범위 건물) + 단계 열."""
    parts = []
    for f in sorted((JR/'branchb').glob('*.npz')) + sorted((JR/'branchb_add').glob('*.npz')):
        z = loadz(f)
        if 'xyz' not in z: continue
        bn = np.array([str(x) for x in z['buildings']])[z['bidx']]; keep = np.isin(bn, list(B))
        parts.append(dict(xyz=z['xyz'][keep], normal=z['normal'][keep], kind=z['kind'][keep], building=bn[keep], hag=z['hag'][keep], explained=z[f'{prior}_explained'][keep], has=z[f'{prior}_has'][keep],
                          L_none=z[f'{prior}_L_none'][keep], ring_status=z['ring_status'][keep], ring_s=z['ring_s'][keep], cons=z['cons'][keep], target=z['target'][keep], uM=z['uM'][keep], uM_src=z['uM_src'][keep], tile=np.full(keep.sum(), f.stem)))
    if not parts: return None
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
def perp_t1(n):
    a = np.where(np.abs(n[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); u = np.cross(a, n); return u/np.linalg.norm(u, axis=1, keepdims=True)
def merge(ga, nb_c):
    """새 면 목표 위치 nb_c 가 가장 가까운 갈래 가 조각(목표 위치) 평면에 투영해 정사각형 안·법선 거리 ≤ 0.15 이면 True(버림)."""
    if not len(nb_c) or not len(ga['c']): return np.zeros(len(nb_c), bool)
    _, j = cKDTree(ga['c']).query(nb_c, workers=24); c = ga['c'][j]; m = ga['n'][j]; u = ga['t1'][j]; u = u - np.einsum('ij,ij->i', u, m)[:, None]*m; u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(m, u)
    x = nb_c - c; dn = np.einsum('ij,ij->i', x, m); return (np.abs(dn) <= J['merge']['normal_m'][0]) & (np.abs(np.einsum('ij,ij->i', x, u)) <= .125) & (np.abs(np.einsum('ij,ij->i', x, v)) <= .125)
def dedupe(c):
    g = np.floor(c/0.25).astype(np.int64); _, first = np.unique(g, axis=0, return_index=True); k = np.zeros(len(c), bool); k[first] = True; return k
def main():
    T = Timer(); B = buildings('ga3'); stages = []; sens_rows = []
    for prior in PRIORS:
        Z = loadz(JR/f'judgeC_{prior}.npz'); idx = Z['patch_index']; P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'prior_height_m', 'kind', 'building', 'place', 'sigma_P', 'region'])
        ph = P['prior_height_m'][idx]; nrm = P['normal'][idx]; good = np.isfinite(ph) & np.isfinite(nrm).all(1); cen = P['centre'][idx]; t1 = P['tangent1'][idx]; kind = P['kind'][idx]; bld = P['building'][idx]; place = P['place'][idx]
        tP = np.array([tauP(prior, k) for k in kind]); sP = Z['sP']; uM = Z['uM']
        def ga(hT, j4, tau, sig):
            m = good & np.isfinite(hT); return dict(c=(cen + (ph + np.nan_to_num(hT))[:, None]*nrm)[m], n=nrm[m], t1=t1[m], judg=j4[m].astype(np.int8), tau=tau[m], sigma=sig[m], case=Z['answer'][m].astype(np.int16), place=place[m].astype(np.int8),
                                                    building=bld[m], kind=kind[m], branch=np.zeros(m.sum(), np.int8), patch=idx[m], two=Z['two'][m], uM_src=Z['uM_src'][m])
        sig2 = lambda j4: np.where(j4 == 0, sP*uM/np.sqrt(sP**2 + uM**2), np.where(j4 == 1, uM, sP))
        GA = {'판 4 v2': ga(Z['hT_v2'], Z['J4_v2'], Z['tauT_v2'], sig2(Z['J4_v2'])), '판 4 + C': ga(Z['hT'], Z['J4'], Z['tauT'], sig2(Z['J4'])),
              '영상 단독': ga(Z['hb'], np.ones(len(idx), np.int8), np.full(len(idx), tauI()), uM), '사전 정보 단독': ga(np.zeros(len(idx)), np.full(len(idx), 2, np.int8), tP, sP)}
        S = branch_b_all(prior, B); ns = len(S['xyz']); area = lambda m: float(m.sum())*0.0625
        pc = loadz(inp('patches', prior=prior), ['centre'])['centre']; psel = np.flatnonzero(np.isin(P['building'], list(B))); _, pj = cKDTree(pc[psel]).query(S['xyz'], distance_upper_bound=1.0)
        splace = np.where(pj < len(psel), P['place'][psel[np.minimum(pj, len(psel)-1)]], -1).astype(np.int8)
        cand = ~S['explained']; flatok = S['ring_status'] == 0
        def nb(hmin, fmax, extra=None):
            pb = cand & (S['hag'] >= hmin) & flatok & (S['ring_s'] <= fmax); p3 = pb & (np.nan_to_num(S['cons']) >= 4); return pb, p3
        def piecesB(sel, judg):
            return dict(c=S['target'][sel], n=S['normal'][sel], t1=perp_t1(S['normal'][sel]), judg=np.full(sel.sum(), judg, np.int8), tau=np.full(sel.sum(), tauI()), sigma=S['uM'][sel], case=np.full(sel.sum(), 10, np.int16),
                        place=splace[sel], building=S['building'][sel], kind=S['kind'][sel], branch=np.ones(sel.sum(), np.int8), patch=np.full(sel.sum(), -1), two=np.zeros(sel.sum(), bool), uM_src=S['uM_src'][sel])
        def cat(a, b): return {k: np.concatenate([a[k], b[k]]) for k in a}
        def finish(name, pcs, extra={}):
            k = dedupe(pcs['c']); pcs = {kk: v[k] for kk, v in pcs.items()}; savez(PD/f'{prior}__{name}.npz', **pcs, **extra); return int((~k).sum())
        DDG = {nm: finish(nm, GA[nm]) for nm in ['판 4 v2', '판 4 + C', '사전 정보 단독']}
        # 새 판 + 민감도
        for name, hmin, fmax in [('새 판', BF['height_m'][0], BF['flat_nmad_m'][0])] + SENS:
            pb, p3 = nb(hmin, fmax); drop = np.zeros(ns, bool); drop[p3] = merge(GA['판 4 + C'], S['target'][p3]); fin_ = p3 & ~drop; pcs = cat(GA['판 4 + C'], piecesB(fin_, 4)); dd = finish(name, pcs)
            for sn, km in [('지붕', S['kind'] == 1), ('벽', S['kind'] == 2), ('모두', np.ones(ns, bool))]:
                r = dict(prior=PN[prior], surface=sn, plan=name, height_m=hmin, flat_m=fmax, samples_m2=area(km), a_pass_m2=area(km & cand), b_pass_m2=area(km & pb), step3_pass_m2=area(km & p3), merged_drop_m2=area(km & p3 & drop), final_m2=area(km & fin_))
                (stages if name == '새 판' else sens_rows).append(r)
            if name == '새 판':
                for sn, km in [('지붕', S['kind'] == 1), ('벽', S['kind'] == 2), ('모두', np.ones(ns, bool))]:
                    stages[-3 + ['지붕', '벽', '모두'].index(sn)].update(explained_m2=area(km & S['explained']), no_prior_m2=area(km & ~S['has']), L_none_m2=area(km & S['L_none']), b_height_fail_m2=area(km & cand & (S['hag'] < hmin)),
                                                                          b_ring_fail_m2=area(km & cand & (S['hag'] >= hmin) & ~flatok), b_flat_fail_m2=area(km & cand & (S['hag'] >= hmin) & flatok & (S['ring_s'] > fmax)), step3_fail_m2=area(km & pb & ~p3), dedupe_dropped=dd)
                st = np.full(ns, 0, np.int8); st[cand] = 1; st[pb] = 2; st[p3] = 3; st[fin_] = 4
                savez(JR/f'branchb_state_{prior}.npz', xyz=S['xyz'], target=S['target'], normal=S['normal'], kind=S['kind'], building=S['building'], state=st, merged=drop)
                ts = {k: v for k, v in np.load(PD/f'{prior}__새 판.npz').items()}
                savez(JR/f'target_surface_{prior}.npz', piece=np.arange(len(ts['c'])), centre=ts['c'], normal=ts['n'], size_m=np.full(len(ts['c']), .25), branch=np.where(ts['branch'] == 0, '가', '나'), judgment=ts['judg'],
                      target_position=ts['c'], sigma=ts['sigma'], uM_src=np.array(['고리', 'C', '없음'])[np.where(ts['uM_src'] < 0, 2, ts['uM_src'])], building=ts['building'], site=np.array([site_of(buildings('full'), b) for b in ts['building']]),
                      kind=np.where(ts['kind'] == 1, '지붕', '벽'), place=np.array([PLACE[int(x)] for x in ts['place']]), case=ts['case'])
        # 영상 단독: 가 영상 위치 + ⓐ 통과 모두
        drop = np.zeros(ns, bool); drop[cand] = merge(GA['영상 단독'], S['target'][cand]); finish('영상 단독', cat(GA['영상 단독'], piecesB(cand & ~drop, 1)))
        print('PIECES', prior, round(T.s()), flush=True)
    note = ('2.3 갈래 나 단계별 넓이(m², 표본점 수 x 0.0625). samples = 법선 있는 표본점, a_pass = ⓐ 설명 안 됨(사전 정보 없음 포함), b_pass = ⓑ 통과, step3_pass = ③ 통과(새 면), merged_drop = 합치기에서 버림, final = 목표 조각. '
            'explained + a_pass = samples, ⓑ 탈락 셋 + b_pass = a_pass, step3_fail + step3_pass = b_pass, merged_drop + final = step3_pass')
    df = pd.DataFrame(stages); write('사2', 't3_branchb_stages', df, note); write('사2', 't3_branchb_sens', pd.DataFrame(sens_rows), '2.3 ⓑ 민감도: 높이·평평함 문턱마다 남는 넓이(m²)')
    chk = [dict(prior=r['prior'], surface=r['surface'], a=np.isclose(r['explained_m2'] + r['a_pass_m2'], r['samples_m2']), b=np.isclose(r['b_height_fail_m2'] + r['b_ring_fail_m2'] + r['b_flat_fail_m2'] + r['b_pass_m2'], r['a_pass_m2']),
                c=np.isclose(r['step3_fail_m2'] + r['step3_pass_m2'], r['b_pass_m2']), d=np.isclose(r['merged_drop_m2'] + r['final_m2'], r['step3_pass_m2'])) for r in stages]
    dump(TD/'사2'/'checks_stages.json', dict(at=now(), rows=chk, all=bool(all(all(v for k, v in c.items() if k not in ('prior', 'surface')) for c in chk)), scientific_verdict=None))
    jprogress(f'2.4 조각 끝 {T.s():.0f} s, 단계 합 점검 {all(all(v for k, v in c.items() if k not in ("prior", "surface")) for c in chk)}')
if __name__ == '__main__': main()
