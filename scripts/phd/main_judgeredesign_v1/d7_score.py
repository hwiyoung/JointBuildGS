"""6.2절 채점: 앞 작업(PHD-MAIN-JUDGEREV-v1) 카 정의를 복사해 그대로 씀. 참값은 여기서만.
복사한 것(정의 바꾸지 않음, 경로만 바꿈):
  j5_eval.gt_site·expand·sites_of_scope, j5f_eval.v2_site·key3·rowkey(면별 r_g, 3차원 관측 칸), j10_obs.gt_xyz·관측 0.5 m, j33_score 의 거리 셈 차례(고유 조각 한 번),
  jrtool.cpp(acc·comp, 파일 그대로 복사), j32_tables_v6 셈(규칙 B-점 정확성 = 관측 0.5 m 안·정답 없음(5) 아님·잴 수 있는 점, 완전성 = 5 cm 솎은 참값 건물 점).
입력 조각: /out/jd/pieces/<prior>__<조건>.npz (c, n, t1, kind, case, branch, building, surf(국소 표면 번호)).
-> /out/jd/eval/<prior>__<조건>.npz (t_dist, t_obs05, t_case, t_kind, t_piece, t_site; g_dist, g_kind, g_site), 기록 records.json. 사용: run.sh d7_score.py [조건 ...]"""
from jd_common import *
from scipy.spatial import cKDTree
JRC = json.loads(Path('/jrcfg/judgerev_v1.json').read_text()); EVC = JRC['evaluation']; COS = np.cos(np.deg2rad(EVC['accuracy']['normal_max_deg'][0]))
R3 = json.loads(Path('/jrcfg/judgerev_v1_rescore_v3.json').read_text()); RAD05 = R3['observed']['radius_m'][0]
PREV = JRP if JS == 'ga3' else Path('/jr/jr_full'); GTD = JRP/'gt'   # 참값 구역 파일은 10동·151동 모두 jr/gt(23구역)
ED = JD/'eval'; ED.mkdir(parents=True, exist_ok=True)
# ---- jrtool (앞 작업 jr_common.jr 와 같음)
JTB = OUT/'bin/jrtool'
def build_jr():
    src = HERE/'jrtool.cpp'; j = JTB.parent/'jrtool.build.json'
    if JTB.exists() and j.exists() and json.loads(j.read_text())['source_sha256'] == sha(src): return
    tmp = JTB.with_name(f'jrtool.new{os.getpid()}'); subprocess.run(['g++', '-O3', '-fopenmp', '-std=c++17', '-Wall', str(src), '-o', str(tmp)], check=True); os.replace(tmp, JTB)
    dump(j, dict(at=now(), source_sha256=sha(src), binary_sha256=sha(JTB)))
_C = [0]
def jr(mode, pts, cores, attr=None):
    build_jr(); tmp = OUT/'tmp'; _C[0] += 1; tag = f'jr_{os.uname().nodename}_{os.getpid()}_{_C[0]}'; pf, af, cf, of = (tmp/f'{tag}.{x}' for x in ['p', 'a', 'c', 'o'])
    pts = np.ascontiguousarray(pts, '<f8'); np.ascontiguousarray(cores, '<f8').tofile(cf); pts.tofile(pf)
    if attr is not None: np.ascontiguousarray(attr, '<f8').tofile(af)
    subprocess.run([str(JTB), mode, str(pf), str(len(pts)), str(af) if attr is not None else '-', str(cf), str(len(cores)), str(of)], check=True, env=dict(os.environ, OMP_NUM_THREADS=os.environ.get('GT_THREADS', '24')))
    ow = {'own': 2, 'acc': 3, 'comp': 2, 'cyl': 5}[mode]; n = len(pts) if mode == 'own' else len(cores); out = np.fromfile(of, '<f8').reshape(n, ow)
    for f in (pf, af, cf, of):
        if f.exists(): f.unlink()
    return out
# ---- 복사(j5_eval)
def sites_of_scope():
    B = buildings(JS); out = {}
    for b, r in B.items(): out.setdefault((SITES.get((r.get('experiment_sites') or ['-'])[0], (r.get('experiment_sites') or ['-'])[0])) if JS == 'ga3' else sorted(r['tiles'])[0], []).append(b)
    nogt = {s_: bl for s_, bl in out.items() if not any((GTD/f'{t}.npz').exists() for b in bl for t in B[b]['tiles'])}
    if nogt: print('NO-GT SITES (확인 불가: 참값 점 없음)', nogt, flush=True)
    return {s_: bl for s_, bl in out.items() if s_ not in nogt}, B
def gt_site(blds, B):
    Bf = buildings('full'); bl = sorted(Bf); tiles = sorted({t for b in blds for t in B[b]['tiles']}); parts = [loadz(GTD/f'{t}.npz') for t in tiles if (GTD/f'{t}.npz').exists()]
    G = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}; G['bname'] = np.where(G['bidx'] >= 0, np.array(bl)[np.maximum(G['bidx'], 0)], '')
    G['bpt'] = (G['hag'] >= 2.5) & (G['resid'] <= .10) & np.isin(G['bname'], blds); return G
def expand(pc):
    n = pc['n']; u = pc['t1'] - np.einsum('ij,ij->i', pc['t1'], n)[:, None]*n; un = np.linalg.norm(u, axis=1); bad = un < 1e-9; u[bad] = perp_t1(n[bad]); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(n, u)
    off = np.arange(-2, 3)*0.05; ou, ov = np.meshgrid(off, off); ou = ou.ravel(); ov = ov.ravel()
    P_ = (pc['c'][:, None, :] + ou[None, :, None]*u[:, None, :] + ov[None, :, None]*v[:, None, :]).reshape(-1, 3); return P_, np.repeat(np.arange(len(n)), 25)
# ---- 복사(j5f_eval)
def rowkey(pc):
    K = np.ascontiguousarray(np.c_[pc['c'].astype('<f8'), pc['n'].astype('<f8'), pc['t1'].astype('<f8'), pc['kind'].astype('<f8')]); return K.view(np.dtype((np.void, K.dtype.itemsize*K.shape[1]))).ravel()
def key3(X): k = np.floor(X).astype(np.int64) + (1 << 20); return (k[:, 0] << 42) | (k[:, 1] << 21) | k[:, 2]
def v2_site(G):
    X = G['xyz'].astype(np.float64); roof = G['normal'][:, 2] > .5; rng = np.random.default_rng(JRC['seed']); out = {}
    for k, m in ((1, roof), (2, ~roof)):
        Xs = X[m]; s = rng.choice(len(Xs), min(300000, len(Xs)), replace=False); d, _ = cKDTree(Xs).query(Xs[s], k=2, workers=24); out[k] = float(np.median(d[:, 1]))
    return dict(spacing=out, rg={k: max(.05, 2*v) for k, v in out.items()}, cells=np.unique(key3(X)))
def gt_xyz(tiles): return np.concatenate([np.load(GTD/f'{t}.npz')['xyz'] for t in tiles if (GTD/f'{t}.npz').exists()]).astype(np.float64)
def main(conds):
    T = Timer(); SB, B = sites_of_scope(); rec = {}
    for p in PRIORS:
        todo = [c for c in conds if (JD/'pieces'/f'{p}__{c}.npz').exists() and not (ED/f'{p}__{c}.npz').exists()]
        if not todo: continue
        PCS = {c: loadz(JD/'pieces'/f'{p}__{c}.npz') for c in todo}; res = {c: dict(t={}, g={}) for c in todo}
        for site, blds in SB.items():
            t0 = T.s(); G = gt_site(blds, B); vv = v2_site(G); Xg = G['xyz'].astype(np.float64); Ng = G['normal'].astype(np.float64); b = G['bpt']; Xb = Xg[b]; Nb = Ng[b]; Hb = np.where(Nb[:, 2] > .5, 10., 5.)
            tiles = sorted({t for bb in blds for t in B[bb]['tiles']}); tr05 = cKDTree(gt_xyz(tiles))
            sel = {c: np.flatnonzero(np.isin(PCS[c]['building'], blds)) for c in todo}
            keys = [rowkey({k: PCS[c][k][sel[c]] for k in ['c', 'n', 't1', 'kind']}) for c in todo]; U, first, inv = np.unique(np.concatenate(keys), return_index=True, return_inverse=True)
            uc = {k: np.concatenate([PCS[c][k][sel[c]] for c in todo])[first] for k in ['c', 'n', 't1', 'kind']}; P_, owner = expand(uc); H = np.where(uc['kind'][owner] == 2, 5., 10.)
            RG = np.where(uc['kind'][owner] == 2, vv['rg'][2], vv['rg'][1]); lo, hi = P_.min(0) - 12, P_.max(0) + 12; gm = ((Xg >= lo) & (Xg <= hi)).all(1)
            a = jr('acc', Xg[gm], np.c_[P_, uc['n'][owner], RG, H, np.full(len(P_), -COS), np.full(len(P_), .30), np.full(len(P_), 5.), np.full(len(P_), .125)], Ng[gm])
            d5, _ = tr05.query(P_, k=1, distance_upper_bound=RAD05, workers=24); UA = dict(dist=np.abs(a[:, 0]).astype(np.float32), obs05=np.isfinite(d5), obs=np.isin(key3(P_), vv['cells']))
            off = 0
            for c in todo:
                pc = {k: v[sel[c]] for k, v in PCS[c].items()}; ui = inv[off:off + len(sel[c])]; off += len(sel[c])
                pidx = (ui[:, None]*25 + np.arange(25)[None, :]).ravel(); own_ = np.repeat(np.arange(len(ui)), 25); to = {k: v[pidx] for k, v in UA.items()}
                to['piece'] = sel[c][own_].astype(np.int64); to['case'] = pc['case'][own_]; to['kind'] = pc['kind'][own_]; to['site'] = np.full(len(pidx), site)
                cp = jr('comp', pc['c'], np.c_[Xb, Nb, np.full(len(Xb), EVC['completeness']['radius_m'][0]), Hb, np.full(len(Xb), -COS), np.full(len(Xb), .125)], np.c_[pc['n'], pc['t1']])
                go = dict(dist=np.abs(cp[:, 0]).astype(np.float32), kind=np.where(Nb[:, 2] > .5, 1, 2).astype(np.int8), site=np.full(len(Xb), site))
                for k, v in to.items(): res[c]['t'].setdefault(k, []).append(v)
                for k, v in go.items(): res[c]['g'].setdefault(k, []).append(v)
                rec[f'{p}|{c}|{site}'] = dict(r_g=vv['rg'], pieces=int(len(sel[c])), target_points=int(len(pidx)), truth_building_points=int(len(Xb)))
            print('SC', p, site, len(U), round(T.s() - t0), flush=True)
            del G, tr05
        for c in todo:
            savez(ED/f'{p}__{c}.npz', **{f't_{k}': np.concatenate(v) for k, v in res[c]['t'].items()}, **{f'g_{k}': np.concatenate(v) for k, v in res[c]['g'].items()})
        progress(f'6.2 채점 {PN[p]} {todo}: {T.s():.0f} s')
    old = json.loads((ED/'records.json').read_text()) if (ED/'records.json').exists() else {}; old.update(jsafe(rec)); dump(ED/'records.json', old)
def metrics(prior, cond, taus=(0.15, 0.30)):
    """j32_tables_v6 규칙 B-점 정확성·솎은 완전성(5 cm)·F, 지붕·벽마다. 반환 {(kind, tau): dict}"""
    z = loadz(ED/f'{prior}__{cond}.npz'); th = loadz(PREV/'eval_v6'/'thin_10.npz', ['kind', 'site', 'keep_0050'])
    assert len(th['kind']) == len(z['g_kind']) and np.array_equal(th['kind'], z['g_kind']) and np.array_equal(th['site'].astype(str), z['g_site'].astype(str)), '솎기 차례 다름'
    mA = z['t_obs05'] & (z['t_case'] != 5); d = np.nan_to_num(z['t_dist'], nan=np.inf); fin = np.isfinite(d); gd = np.nan_to_num(z['g_dist'], nan=np.inf); keep = th['keep_0050']; out = {}
    for k in (1, 2):
        mk = mA & fin & (z['t_kind'] == k); gk = keep & (z['g_kind'] == k)
        for tau in taus:
            P = 100*(d[mk] <= tau).mean() if mk.any() else np.nan; R_ = 100*(gd[gk] <= tau).mean() if gk.any() else np.nan; F = 2*P*R_/(P + R_) if (P + R_) > 0 else np.nan
            out[(k, tau)] = dict(accuracy=P, completeness=R_, F=F, accuracy_points=int(mk.sum()), accuracy_area_m2=mk.sum()/400, completeness_points=int(gk.sum()))
    return out
if __name__ == '__main__': main(sys.argv[1:])
