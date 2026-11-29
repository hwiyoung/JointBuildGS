"""3절 점군 평가(참값은 여기서만). 판마다 목표 조각 -> 조각마다 5 x 5 목표 점(0.05 m 간격, 400점/m²).
정확성: 목표 점 법선 원통(r_g, 지붕 ±10 / 벽 ±5 m) 안, 법선이 30° 안인 참값 점의 |t| 최소(jrtool acc). 벽 목표 점 앞 0.30~5 m·옆 0.125 m 참값 점 = 관측 불확실.
완전성: 참값 건물 점 법선 원통(0.125 m) 이 지나는 조각(법선 30° 안)의 |s| 최소(jrtool comp). 비교용: 3차원 가장 가까운 점 거리.
관측 범위: 1 m 평면 칸에 참값 점이 있는 칸. -> /out/jr/eval/<prior>__<판>.npz. 사용: run.sh j5_eval.py [판 ...]"""
from jr_common import *
from scipy.spatial import cKDTree
import j4_targets as J4T
J = jcfg(); EV = J['evaluation']; ED = JR/'eval'; ED.mkdir(parents=True, exist_ok=True); COS = np.cos(np.deg2rad(EV['accuracy']['normal_max_deg'][0]))
def sites_of_scope():
    B = buildings(JS); out = {}
    # 151동: 실험 지역 이름 대신 첫 구역으로 묶음(한 묶음이 너무 커지지 않게; 정의는 같음)
    for b, r in B.items(): out.setdefault(J4T.site_of(B, b) if JS == 'ga3' else sorted(r['tiles'])[0], []).append(b)
    # 참값 구역 파일이 하나도 없는 지역(151동: 6912_53362 안 건물, 참값 점 0개)은 채점할 수 없어 뺌(확인 불가). 10동에는 없음
    nogt = {s_: bl for s_, bl in out.items() if not any((JR/'gt'/f'{t}.npz').exists() for b in bl for t in B[b]['tiles'])}
    if nogt: print('NO-GT SITES (확인 불가: 참값 점 없음)', nogt, flush=True)
    return {s_: bl for s_, bl in out.items() if s_ not in nogt}, B
def gt_site(blds, B, cache={}):
    key = tuple(sorted(blds))
    if key in cache: return cache[key]
    Bf = buildings('full'); bl = sorted(Bf); tiles = sorted({t for b in blds for t in B[b]['tiles']}); parts = []
    for t in tiles:
        if not (JR/'gt'/f'{t}.npz').exists(): continue   # 참값 점 0개 구역(j1 이 건너뜀, 6912_53362): 더할 점 없음
        z = loadz(JR/'gt'/f'{t}.npz'); parts.append(z)
    G = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}; G['bname'] = np.where(G['bidx'] >= 0, np.array(bl)[np.maximum(G['bidx'], 0)], '')
    G['bpt'] = (G['hag'] >= 2.5) & (G['resid'] <= .10) & np.isin(G['bname'], blds); X = G['xyz'].astype(np.float64)
    rng = np.random.default_rng(J['seed']); s = rng.choice(len(X), min(300000, len(X)), replace=False); d, _ = cKDTree(X).query(X[s], k=2, workers=24); G['spacing_median'] = float(np.median(d[:, 1]))
    G['obs_cells'] = np.unique(ckey(X)); cache.clear(); cache[key] = G; return G
def ckey(X): c = np.floor(X[:, :2]).astype(np.int64) + 100000; return c[:, 0]*1000000 + c[:, 1]
def observed(G, P_): return np.isin(ckey(P_), G['obs_cells'])
def expand(pc):
    n = pc['n']; u = pc['t1'] - np.einsum('ij,ij->i', pc['t1'], n)[:, None]*n; un = np.linalg.norm(u, axis=1); bad = un < 1e-9; u[bad] = J4T.perp_t1(n[bad]); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(n, u)
    off = np.arange(-2, 3)*0.05; ou, ov = np.meshgrid(off, off); ou = ou.ravel(); ov = ov.ravel()
    P_ = (pc['c'][:, None, :] + ou[None, :, None]*u[:, None, :] + ov[None, :, None]*v[:, None, :]).reshape(-1, 3); return P_, np.repeat(np.arange(len(n)), 25)
def main(plans=None):
    T = Timer(); SB, B = sites_of_scope(); plans = plans or (J4T.PLANS + [s[0] for s in J4T.SENS]); rec = {}
    for prior in PRIORS:
        Pp = loadz(inp('patches', prior=prior), ['place']); Zc = loadz(JR/f'judgeC_{prior}.npz'); amap = -3*np.ones(len(Pp['place']), np.int16); amap[Zc['patch_index']] = Zc['answer']
        for plan in plans:
            f = ED/f'{prior}__{plan}.npz'
            if f.exists(): continue
            pcs = loadz(JR/'pieces'/f'{prior}__{plan}.npz'); t0 = T.s(); TO = {}; GO = {}
            for site, blds in SB.items():
                G = gt_site(blds, B); rg = max(.05, 2*G['spacing_median']); Xg = G['xyz'].astype(np.float64); Ng = G['normal'].astype(np.float64)
                pm = np.isin(pcs['building'], blds); pc = {k: v[pm] for k, v in pcs.items()}; P_, owner = expand(pc); H = np.where(pc['kind'][owner] == 2, 5., 10.)
                lo, hi = P_.min(0) - 12, P_.max(0) + 12; gm = ((Xg >= lo) & (Xg <= hi)).all(1)
                a = jr('acc', Xg[gm], np.c_[P_, pc['n'][owner], np.full(len(P_), rg), H, np.full(len(P_), -COS), np.full(len(P_), .30), np.full(len(P_), 5.), np.full(len(P_), .125)], Ng[gm])
                nn, _ = cKDTree(Xg[gm]).query(P_, workers=24)
                to = dict(dist=np.abs(a[:, 0]).astype(np.float32), nn=nn.astype(np.float32), front=(a[:, 2] > 0) & (pc['kind'][owner] == 2), obs=observed(G, P_), piece=np.flatnonzero(pm)[owner].astype(np.int64))
                for k in ['tau', 'judg', 'case', 'place', 'kind', 'branch']: to[k] = pc[k][owner]
                to['site'] = np.full(len(P_), site); TO[site] = to
                b = G['bpt']; Xb = Xg[b]; Nb = Ng[b]; Hb = np.where(Nb[:, 2] > .5, 10., 5.)
                cp = jr('comp', pc['c'], np.c_[Xb, Nb, np.full(len(Xb), EV['completeness']['radius_m'][0]), Hb, np.full(len(Xb), -COS), np.full(len(Xb), .125)], np.c_[pc['n'], pc['t1']])
                tt = cKDTree(P_); nnb, _ = tt.query(Xb, workers=24); bd = np.ones(len(Xb), bool)
                for br in (0, 1):
                    mb = pc['branch'][owner] == br
                    if mb.any(): d_, _ = cKDTree(P_[mb]).query(Xb, workers=24, distance_upper_bound=.25); bd &= np.isfinite(d_)
                    else: bd[:] = False
                own = G[f'own_{prior}'][b]; case = np.where(own >= 0, amap[np.maximum(own, 0)], -2); place = np.where(own >= 0, Pp['place'][np.maximum(own, 0)], -1)
                GO[site] = dict(dist=np.abs(cp[:, 0]).astype(np.float32), nn=nnb.astype(np.float32), case=case.astype(np.int16), place=place.astype(np.int8), kind=np.where(Nb[:, 2] > .5, 1, 2).astype(np.int8), boundary=bd, site=np.full(len(Xb), site))
                rec[f'{prior}|{plan}|{site}'] = dict(r_g=rg, spacing_median=G['spacing_median'], pieces=int(pm.sum()), target_points=len(P_), truth_building_points=int(len(Xb)))
                print('EV', prior, plan, site, rec[f'{prior}|{plan}|{site}'], round(T.s() - t0), flush=True)
            cat = lambda D_: {k: np.concatenate([d[k] for d in D_.values()]) for k in next(iter(D_.values()))}
            savez(f, **{f't_{k}': v for k, v in cat(TO).items()}, **{f'g_{k}': v for k, v in cat(GO).items()})
            jprogress(f'3절 평가 {PN[prior]} {plan}: {T.s() - t0:.0f} s')
    old = json.loads((ED/'records.json').read_text()) if (ED/'records.json').exists() else {}; old.update(rec); dump(ED/'records.json', old)
if __name__ == '__main__': main(sys.argv[1:] or None)
