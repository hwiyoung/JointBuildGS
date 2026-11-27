"""3절 점군 평가 — j5_eval.py 와 같은 정의·같은 결과 파일, 빠른 차례.
바꾼 것(값은 같게):
 - 지역 바깥 고리: 참값(지역 구역 파일)을 지역마다 한 번만 읽는다(j5 는 판마다 세 지역을 다시 읽음).
 - 정확성 쪽(목표 점 -> 참값: dist·front·nn·obs)은 조각의 (c, n, t1, kind) 에만 달렸으므로, 모든 판의 같은 조각을 한 번만 채점하고 판마다 찾아 붙인다.
 - 완전성 쪽(참값 -> 판의 조각)은 판마다 셈(판의 조각 모음에 달림).
 - jrtool 임시 파일은 JR_TMP(NVMe) 에 둔다(run.sh FAST_DIR).
지역 결과는 /fast/parts 에 두고, 한 판의 세 지역이 모이면 /out/jr/eval/<prior>__<판>.npz 로 j5 와 같은 꼴로 쓴다.
사용: FAST_DIR=<nvme 폴더> run.sh j5f_eval.py [판 ...]   (EVAL_OUT=<폴더> 면 그 폴더에 씀: 대조 시험용)
나눠 돌리기(151동): JR_SITES=i/k 면 지역 차례 번호 % k == i 인 지역만 셈해 부분 파일만 남기고, JR_CONCAT=1 이면 셈 없이 모든 지역 부분 파일을 이어 씀(값 같음)."""
from jr_common import *
from scipy.spatial import cKDTree
import j4_targets as J4T
import j5_eval as J5
J = jcfg(); EV = J['evaluation']; COS = J5.COS
ADDS = os.environ.get('JR_SCOPE') == 'add'
V2 = os.environ.get('EVAL_V') == '2'
ED = Path(os.environ.get("EVAL_OUT") or (JR/(("eval_add" if ADDS else "eval") + ("_v2" if V2 else "")))); ED.mkdir(parents=True, exist_ok=True)
PD = Path(os.environ.get('JR_TMP') or '/out/tmp')/'parts'; PD.mkdir(parents=True, exist_ok=True)
GEO = ['c', 'n', 't1']
SPLIT = os.environ.get('JR_SITES'); CONCAT = os.environ.get('JR_CONCAT') == '1'
PRI = [p for p in PRIORS if p in (os.environ.get('JR_PRIORS') or ' '.join(PRIORS)).split()]
def rowkey(pc):
    K = np.ascontiguousarray(np.c_[pc['c'].astype('<f8'), pc['n'].astype('<f8'), pc['t1'].astype('<f8'), pc['kind'].astype('<f8')])
    return K.view(np.dtype((np.void, K.dtype.itemsize*K.shape[1]))).ravel()
def key3(X): k = np.floor(X).astype(np.int64) + (1 << 20); return (k[:, 0] << 42) | (k[:, 1] << 21) | k[:, 2]
def v2_site(G):
    """v2: 면별 r_g 와 3차원 관측 칸(지역마다 한 번)."""
    if 'v2' in G: return G['v2']
    X = G['xyz'].astype(np.float64); roof = G['normal'][:, 2] > .5; rng = np.random.default_rng(J['seed']); out = {}
    for k, m in ((1, roof), (2, ~roof)):
        Xs = X[m]; s = rng.choice(len(Xs), min(300000, len(Xs)), replace=False); d, _ = cKDTree(Xs).query(Xs[s], k=2, workers=24); out[k] = float(np.median(d[:, 1]))
    G['v2'] = dict(spacing=out, rg={k: max(.05, 2*v) for k, v in out.items()}, cells=np.unique(key3(X))); return G['v2']
def main(plans=None):
    T = Timer(); SB, B = J5.sites_of_scope()
    if ADDS: Bf = buildings('full'); add = json.loads((JR/'cases_added.json').read_text())['added']; B = {b: Bf[b] for b in add}; SB = {b.replace('DEBY_LOD2_', ''): [b] for b in add}
    plans = plans or (J4T.PLANS + [s[0] for s in J4T.SENS]); rec = {}
    todo = {p: [pl for pl in plans if not (ED/f'{p}__{pl}.npz').exists()] for p in PRI}
    # 나눠 돌리기면 내 지역 건물의 조각만 들고 있음(원래 줄 번호 KEEP 로 piece 값은 같게). 이어 쓰기만이면 조각을 읽지 않음.
    mine = None
    if SPLIT: k_, n_ = int(SPLIT.split('/')[0]), int(SPLIT.split('/')[1]); mine = [b for si, (s_, bl_) in enumerate(SB.items()) if si % n_ == k_ for b in bl_]
    PCS = {p: {} for p in PRI}; KEEP = {p: {} for p in PRI}
    for p in PRI:
        for pl in ([] if CONCAT else todo[p]):
            z = loadz(JR/'pieces'/f'{p}__{pl}.npz'); kp = np.flatnonzero(np.isin(z['building'], mine)) if mine is not None else np.arange(len(z['building']))
            PCS[p][pl] = {k: v[kp] for k, v in z.items()} if mine is not None else z; KEEP[p][pl] = kp; del z
    AM = {}; PP = {}
    for p in PRI:
        PP[p] = loadz(inp('patches', prior=p), ['place'])['place']; Zc = loadz(JR/f'judgeC_{p}.npz'); am = -3*np.ones(len(PP[p]), np.int16); am[Zc['patch_index']] = Zc['answer']; AM[p] = am
    jprogress(f'3절 빠른 평가 시작: 남은 판 {jsafe({PN[p]: todo[p] for p in PRI})}')
    for si, (site, blds) in enumerate(SB.items()):
        if CONCAT: break
        if SPLIT and si % int(SPLIT.split('/')[1]) != int(SPLIT.split('/')[0]): continue
        if all((PD/f'{p}__{pl}__{site}.npz').exists() for p in PRI for pl in todo[p]): continue  # 이미 낸 지역(다시 시작할 때)
        G = J5.gt_site(blds, B); rg = max(.05, 2*G['spacing_median']); Xg = G['xyz'].astype(np.float64); Ng = G['normal'].astype(np.float64); ts = T.s()
        b = G['bpt']; Xb = Xg[b]; Nb = Ng[b]; Hb = np.where(Nb[:, 2] > .5, 10., 5.); kindb = np.where(Nb[:, 2] > .5, 1, 2).astype(np.int8)
        for p in PRI:
            if not todo[p]: continue
            own = G[f'own_{p}'][b]; caseb = np.where(own >= 0, AM[p][np.maximum(own, 0)], -2).astype(np.int16); placeb = np.where(own >= 0, PP[p][np.maximum(own, 0)], -1).astype(np.int8)
            # 판마다 이 지역 조각 -> 모든 판 합친 고유 조각
            sel = {pl: np.flatnonzero(np.isin(PCS[p][pl]['building'], blds)) for pl in todo[p]}
            keys = [rowkey({k: PCS[p][pl][k][sel[pl]] for k in GEO + ['kind']}) for pl in todo[p]]
            U, first, inv = np.unique(np.concatenate(keys), return_index=True, return_inverse=True)
            uc = {k: np.concatenate([PCS[p][pl][k][sel[pl]] for pl in todo[p]])[first] for k in GEO + ['kind']}
            P_, owner = J5.expand(uc); H = np.where(uc['kind'][owner] == 2, 5., 10.)
            if V2: vv = v2_site(G); RG = np.where(uc['kind'][owner] == 2, vv['rg'][2], vv['rg'][1])
            else: RG = np.full(len(P_), rg)
            lo, hi = P_.min(0) - 12, P_.max(0) + 12; gm = ((Xg >= lo) & (Xg <= hi)).all(1); t0 = T.s()
            a = jr('acc', Xg[gm], np.c_[P_, uc['n'][owner], RG, H, np.full(len(P_), -COS), np.full(len(P_), .30), np.full(len(P_), 5.), np.full(len(P_), .125)], Ng[gm])
            nn, _ = cKDTree(Xg[gm]).query(P_, workers=24)
            UA = dict(dist=np.abs(a[:, 0]).astype(np.float32), nn=nn.astype(np.float32), front=(a[:, 2] > 0) & (uc['kind'][owner] == 2), obs=(np.isin(key3(P_), v2_site(G)['cells']) if V2 else J5.observed(G, P_))); ta = T.s() - t0
            off = 0
            for i, pl in enumerate(todo[p]):
                t1 = T.s(); pc = {k: v[sel[pl]] for k, v in PCS[p][pl].items()}; ui = inv[off:off + len(sel[pl])]; off += len(sel[pl])
                pidx = (ui[:, None]*25 + np.arange(25)[None, :]).ravel(); own_ = np.repeat(np.arange(len(ui)), 25)
                to = {k: v[pidx] for k, v in UA.items()}; to['piece'] = KEEP[p][pl][sel[pl][own_]].astype(np.int64)
                for k in ['tau', 'judg', 'case', 'place', 'kind', 'branch']: to[k] = pc[k][own_]
                to['site'] = np.full(len(pidx), site); Pp_ = P_[pidx]
                cp = jr('comp', pc['c'], np.c_[Xb, Nb, np.full(len(Xb), EV['completeness']['radius_m'][0]), Hb, np.full(len(Xb), -COS), np.full(len(Xb), .125)], np.c_[pc['n'], pc['t1']])
                nnb, _ = cKDTree(Pp_).query(Xb, workers=24); bd = np.ones(len(Xb), bool)
                for br in (0, 1):
                    mb = pc['branch'][own_] == br
                    if mb.any(): d_, _ = cKDTree(Pp_[mb]).query(Xb, workers=24, distance_upper_bound=.25); bd &= np.isfinite(d_)
                    else: bd[:] = False
                go = dict(dist=np.abs(cp[:, 0]).astype(np.float32), nn=nnb.astype(np.float32), case=caseb, place=placeb, kind=kindb, boundary=bd, site=np.full(len(Xb), site))
                np.savez(PD/f'{p}__{pl}__{site}.npz', **{f't_{k}': v for k, v in to.items()}, **{f'g_{k}': v for k, v in go.items()})
                rec[f'{p}|{pl}|{site}'] = dict(eval_v=2 if V2 else 1, r_g=(v2_site(G)['rg'] if V2 else rg), spacing_v2=(v2_site(G)['spacing'] if V2 else None), spacing_median=G['spacing_median'], pieces=len(sel[pl]), target_points=len(pidx), truth_building_points=int(len(Xb)))
                print('EVF', p, pl, site, rec[f'{p}|{pl}|{site}'], f'판 {T.s() - t1:.0f} s', flush=True)
            jprogress(f'3절 빠른 평가 {site} {PN[p]}: 고유 조각 {len(U)} (판 합 {sum(len(s) for s in sel.values())}), 정확성 한 번 {ta:.0f} s, 지역 누계 {T.s() - ts:.0f} s')
            print('EVF-SITE', p, site, 'unique', len(U), 'sum', sum(len(s) for s in sel.values()), 'acc_s', round(ta), flush=True)
        del G
    if SPLIT:  # 나눠 돌리기: 부분 파일과 기록만 남김
        dump(ED/f"records_part_{SPLIT.replace('/', 'of')}_{'_'.join(PRI)}.json", rec); print('EVF-PART-DONE', SPLIT, round(T.s()), flush=True); return
    if CONCAT:
        for f in sorted(ED.glob('records_part_*.json')): rec.update(json.loads(f.read_text()))
    # 판마다 세 지역을 j5 와 같은 차례(SB 차례)로 이어 씀
    for p in PRI:
        for pl in todo[p]:
            parts = [loadz(PD/f'{p}__{pl}__{site}.npz') for site in SB]
            savez(ED/f'{p}__{pl}.npz', **{k: np.concatenate([d[k] for d in parts]) for k in parts[0]})
            for site in SB: (PD/f'{p}__{pl}__{site}.npz').unlink()
            jprogress(f'3절 빠른 평가 저장 {PN[p]} {pl}')
    rf = ED/'records.json'; old = json.loads(rf.read_text()) if rf.exists() else {}; old.update(rec); dump(rf, old); print('EVF-DONE', round(T.s()), flush=True)
if __name__ == '__main__': main(sys.argv[1:] or None)
