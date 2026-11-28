"""묶음 타 t37(참값 읽지 않음): 판단에 쓴 값만으로 낸 분포.
 신규 후보 = 설정 1 ⓐ 통과(그 사전 정보의 cand) 표본점 가운데 고리 성립(상태 0): 고리 흩어짐 s, 같은 표본점 u_M(설정 1, 고리), s ÷ u_M.
 비교 = 설정 1 ① 일치 사전 정보 패치(10동) 무작위 2만 개(사전 정보·면마다): 사전 정보 면 가운데에서 갈래 나와 같은 고리 방법(R 1.5 m, mvs_a)으로 s·u 다시 셈.
 골짜기 = 0.005 m 칸 막대(0~0.6 m, 3칸 이동 평균)에서 두 봉우리(이웃보다 높고 최대의 10 % 넘음) 사이 가장 낮은 칸.
-> /out/jr/sens/scatter.npz(그림용 값), 표 타/t37_scatter_dist, 타/t37_valley. 사용: RING_FAST=1 run.sh j41_scatter.py"""
from jr_common import *
import multiprocessing as mp
import pandas as pd
from scipy.spatial import cKDTree
import judge_lib as JL
sys.path.insert(0, str(Path(__file__).resolve().parent/'inherited'))
SV = json.loads((CJ/'judgerev_v1_sens_v1.json').read_text()); assert sha(CJ/'judgerev_v1_sens_v1.json') == json.loads((CJ/'judgerev_v1_sens_v1.lock.json').read_text())['config_sha256'], 'sens v1 config changed after lock'
OD = JR/'sens'; OD.mkdir(parents=True, exist_ok=True); SUB = '타'; RAD = {1: .075, 2: .125}
K = None
def ring_chunk(ids): return [(int(i), K.one_patch(int(i))[1.5]) for i in ids]
def ring_at(t, C, Nn, kind):
    """구역 t 의 mvs_a 점에서 자리 C·법선 Nn 의 고리(j3_branchb 와 같은 준비). -> status, s, u"""
    fx = WI/'points'/t/'mvs_a_xyz.npy'; X = np.load(fx).astype(np.float64); V = np.load(WI/'points'/t/'mvs_a_view.npy'); Kk = np.load(WI/'points'/t/'mvs_a_key.npy'); N = len(C)
    K.G.clear(); K.G.update(X=X, V=V, data='mvs_a', site=t, gt=None, radii=[1.5], pset='LoD2', c=C, n=Nn, roof=kind == 1, original_index=np.arange(N))
    K.G['tree'] = cKDTree(X, leafsize=32, balanced_tree=False, compact_nodes=False); K.G['levels'] = {}
    for k in range(1, 6):
        nk = int(np.searchsorted(Kk, 4.0 ** -k))
        if nk < 1000: break
        K.G['levels'][k] = (nk, cKDTree(X[:nk], leafsize=32, balanced_tree=False, compact_nodes=False))
    del V, Kk; st = np.full(N, -1, np.int8); s = np.full(N, np.nan); u = np.full(N, np.nan); ids = np.arange(N)
    with mp.get_context('fork').Pool(int(os.environ.get('JR_WORKERS', '24'))) as pool:
        for res in pool.imap_unordered(ring_chunk, [ids[i:i+200] for i in range(0, N, 200)]):
            for i, r in res:
                st[i] = r['status']
                if r['status'] == 0: s[i] = r['s']; u[i] = r['u']
    K.G.clear(); return st, s, u
def valley(x):
    b = np.arange(0, .6 + 1e-9, .005); h, _ = np.histogram(x[np.isfinite(x)], b); hs = np.convolve(h, np.ones(3)/3, 'same'); c = (b[:-1] + b[1:])/2
    pk = [i for i in range(1, len(hs) - 1) if hs[i] > hs[i - 1] and hs[i] >= hs[i + 1] and hs[i] > .1*hs.max()]
    if len(pk) < 2: return dict(peaks_m=[round(float(c[i]), 4) for i in pk], valley_m=np.nan, valley_over_lower_peak=np.nan)
    a, z = pk[0], pk[1]; v = a + int(np.argmin(hs[a:z + 1])); return dict(peaks_m=[round(float(c[i]), 4) for i in pk], valley_m=float(c[v]), valley_over_lower_peak=float(hs[v]/min(hs[a], hs[z])))
def main():
    global K
    T = Timer(); import ring_kernel as RK; K = RK; K.U.R_ID.update({1.5: 1})
    if os.environ.get('RING_FAST') == '1': import j3r_fast as RF; RF.patch()
    B10 = set(buildings(JS)); rows = []; vrows = []; save = {}; rng = np.random.default_rng(SV['seed'][0]); NS = SV['t37_prior_ring_sample'][0]
    files = [(f, '10동') for f in sorted((JR/'column'/'newface').glob('*.npz')) if not f.stem.endswith('_add')] + [(f, '더한 두 동') for f in sorted((JR/'column'/'newface').glob('*_add.npz'))]
    NF = {p: {k: [] for k in ['s', 'u', 'kind', 'scope']} for p in PRIORS}
    for f, scope in files:
        z = np.load(f); bn = np.array([str(x) for x in z['buildings']])[z['bidx']]; ok0 = z['ring_status'] == 0
        for p in PRIORS:
            m = z[f'설정 1|{p}_cand'] & ok0
            NF[p]['s'].append(z['ring_s'][m]); NF[p]['u'].append(z['설정 1|uM'][m]); NF[p]['kind'].append(z['kind'][m]); NF[p]['scope'].append(np.full(m.sum(), scope))
    PRI_ = {}
    for p in PRIORS:
        G = np.load(JR/'column'/f'judge_{p}.npz'); idx = G['patch_index']; P = loadz(inp('patches', prior=p), ['centre', 'normal', 'prior_height_m', 'kind', 'tile', 'tiles', 'building']); tiles = list(P['tiles'])
        same = (G['설정 1|r1'] == JL.SAME) & np.isin(P['building'][idx], list(B10)) & np.isfinite(P['prior_height_m'][idx]); kind = P['kind'][idx]; pick = []
        for kk in (1, 2):
            c = np.flatnonzero(same & (kind == kk)); pick.append(rng.choice(c, min(NS, len(c)), replace=False) if len(c) else c)
        pick = np.sort(np.concatenate(pick)); pi = idx[pick]; C = P['centre'][pi] + P['prior_height_m'][pi][:, None]*P['normal'][pi]; Nn = P['normal'][pi]; tt = P['tile'][pi]
        st = np.full(len(pi), -1, np.int8); s = np.full(len(pi), np.nan); u = np.full(len(pi), np.nan)
        for ti in np.unique(tt):
            m = np.flatnonzero(tt == ti); a, b, c_ = ring_at(tiles[ti], C[m], Nn[m], kind[pick][m]); st[m] = a; s[m] = b; u[m] = c_; print('RING', p, tiles[ti], len(m), round(T.s()), flush=True)
        PRI_[p] = dict(s=s, u=u, st=st, kind=kind[pick], uM_patch=G['설정 1|uM'][pick])
    q = lambda a: np.percentile(a, [5, 25, 50, 75, 95]) if len(a) else [np.nan]*5
    for p in PRIORS:
        S = {k: np.concatenate(v) for k, v in NF[p].items()}
        for kk, sn in [(1, '지붕'), (2, '벽')]:
            for scope in ['10동', '더한 두 동']:
                m = (S['kind'] == kk) & (S['scope'] == scope); s_, u_ = S['s'][m], S['u'][m]; r_ = s_/u_
                for qn, a in [('흩어짐 s (m)', s_), ('u_M (m)', u_), ('s ÷ u_M', r_[np.isfinite(r_)])]:
                    v = q(a); rows.append(dict(group='신규 후보(ⓐ 통과, 고리 성립)', prior=PN[p], surface=sn, scope=scope, quantity=qn, n=int(len(a)), p05=v[0], p25=v[1], p50=v[2], p75=v[3], p95=v[4]))
                vv = valley(s_); vrows.append(dict(group='신규 후보', prior=PN[p], surface=sn, scope=scope, n=int(len(s_)), **vv, share_le_010=100*float((s_ <= .10).mean()) if len(s_) else np.nan,
                                                   share_le_015=100*float((s_ <= .15).mean()) if len(s_) else np.nan, share_le_020=100*float((s_ <= .20).mean()) if len(s_) else np.nan, share_le_030=100*float((s_ <= .30).mean()) if len(s_) else np.nan))
                save[f'new|{p}|{kk}|{scope}|s'] = s_; save[f'new|{p}|{kk}|{scope}|u'] = u_
            R_ = PRI_[p]; m = (R_['kind'] == kk) & (R_['st'] == 0); s_, u_ = R_['s'][m], R_['u'][m]; r_ = s_/u_
            for qn, a in [('흩어짐 s (m)', s_), ('u (m, 고리 다시 셈)', u_), ('s ÷ u', r_[np.isfinite(r_)])]:
                v = q(a); rows.append(dict(group='사전 정보 패치(① 일치, 표본)', prior=PN[p], surface=sn, scope='10동', quantity=qn, n=int(len(a)), p05=v[0], p25=v[1], p50=v[2], p75=v[3], p95=v[4],
                                           ring_ok_pct=100*float(m.sum())/max(int((R_['kind'] == kk).sum()), 1)))
            vv = valley(s_); vrows.append(dict(group='사전 정보 패치(① 일치)', prior=PN[p], surface=sn, scope='10동', n=int(len(s_)), **vv, share_le_010=100*float((s_ <= .10).mean()) if len(s_) else np.nan,
                                               share_le_015=100*float((s_ <= .15).mean()) if len(s_) else np.nan, share_le_020=100*float((s_ <= .20).mean()) if len(s_) else np.nan, share_le_030=100*float((s_ <= .30).mean()) if len(s_) else np.nan))
            save[f'prior|{p}|{kk}|s'] = s_; save[f'prior|{p}|{kk}|u'] = u_
    savez(OD/'scatter.npz', **save)
    for r in vrows: r['peaks_m'] = ' '.join(map(str, r['peaks_m']))
    write(SUB, 't37_scatter_dist', pd.DataFrame(rows), 't37 판단에 쓴 값만(참값 없음): 신규 후보(설정 1 ⓐ 통과, 고리 성립) 고리 흩어짐 s·u_M·s÷u_M 와, 비교용 사전 정보 패치(설정 1 ① 일치, 10동 표본, 같은 고리 방법 다시 셈) s·u·s÷u 의 5·25·50·75·95 백분위. ring_ok_pct = 표본 가운데 고리 성립 %')
    write(SUB, 't37_valley', pd.DataFrame(vrows), 't37 흩어짐 막대(0.005 m 칸, 3칸 이동 평균)의 봉우리와 골짜기(두 봉우리 사이 가장 낮은 칸), valley_over_lower_peak = 골짜기 높이 ÷ 낮은 봉우리 높이. share_le = 그 값 이하 비율 %')
    jprogress(f'묶음 타 t37 흩어짐 분포 끝, {T.s():.0f} s'); print('DONE', round(T.s()), flush=True)
if __name__ == '__main__': main()
