"""덧붙임 1 4.1: 조건마다 깊이 목표 조각(묶음 나 d6b 와 같은 꼴·중복 빼기). 값은 CloudCompare 출력(1단계 M3C2, SOR 뒤 M3C2)과 2·3단계(CSF·SOR) 결과에서 옮김. 기준 자료 읽지 않음.
국소 표면(핵심점 차례 = 묶음 나 detect 차례):
  사전 정보 값 = mean1(CloudCompare 구름 1 원통 평균, 구름 1 점 없으면 0 = 핵심점), MVS 값 = mean2 = mean1 + M3C2 거리.
  두 자료 = 정밀도로 가중해 합친 값: w = σ_사전²/(σ_사전² + σ_MVS²), 목표 = mean1 + w·(mean2 − mean1)(σ = CloudCompare SigmaN_cloud1·2).
  1단계·1~2단계: 유의한 변화 있음 → mean2; 1~3단계·고정 기준 판단: → SOR 뒤 mean2(값 없으면 목표 없음). MVS 점이 없음 → 사전 정보 값.
  MVS 점군 단독 = 값이 있는 곳 mean2 + 사전 정보가 없음 표본 전부. 사전 정보 단독 = 핵심점(묶음 나와 같음).
사전 정보가 없음 표본점(e2_coverage): 1단계 = 전부, 1~2단계 = CSF 지면 뺌, 1~3단계·고정 = 지면·SOR 제거 뺌, 목표 거리는 SOR 남은 점으로 다시 셈(직접 코드, 묶음 나와 같은 작은 원통).
-> /out/jdcc/pieces/<prior>__<조건>.npz, /out/jdcc/verdicts_<prior>.npz, /out/jdcc/new_<prior>.npz. 사용: run.sh e6_pieces.py"""
from jd_common import *
import d3_stage1 as D3
JC = OUT/'jdcc'; PD = JC/'pieces'; PD.mkdir(parents=True, exist_ok=True)
CONDS = ['MVS 점군 단독', '사전 정보 단독', '1단계', '1~2단계', '1~3단계', '고정 기준 판단']
def tkey(t, l): return t.astype(np.int64)*(1 << 32) + l.astype(np.int64)
def dedupe(c):
    g = np.floor(c/0.25).astype(np.int64); _, first = np.unique(g, axis=0, return_index=True); k = np.zeros(len(c), bool); k[first] = True; return k
def new_samples(prior):
    """e2_coverage 표본점을 묶음 나 detect 의 건물 범위(10동)로 모음 + 2·3단계 표시 + SOR 뒤 목표 거리."""
    B, site = scope_buildings(); parts = []
    for g in D3.groups(B, site):
        z = loadz(JC/'stage1'/f'{prior}__{g}.npz')
        if 'new_xyz' not in z: continue
        m = np.isin(z['new_building'], list(B)); parts.append({k[4:]: z[k][m] for k in z.keys() if k.startswith('new_')} | {'group': np.full(m.sum(), g)})
    S = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}; K = tkey(S['tile'], S['local'])
    gnd = np.zeros(len(K), bool)
    for f in (JC/'csf').glob('*_ground.npz'):
        z = loadz(f); gnd |= np.isin(K, tkey(z['tile'], z['local']))
    rm = np.zeros(len(K), bool); off_sor = np.full(len(K), np.nan); n_sor = np.full(len(K), np.nan)
    for b in np.unique(S['building']):
        z = loadz(JC/'sor'/f'{b}.npz'); kb = tkey(z['tile'], z['local']); j = np.flatnonzero(S['building'] == b); bad = kb[z['removed'] | z['stage2_removed']]
        rm[j] = np.isin(K[j], kb[z['removed']]); keep = ~np.isin(kb, bad)
        X = np.empty((keep.sum(), 3)); tt = z['tile'][keep]; ll = z['local'][keep]
        for ti in np.unique(tt):
            mm = np.flatnonzero(tt == ti); o = np.argsort(ll[mm]); Xm = np.load(WI/'points'/D3.TILES[ti]/'mvs_a_xyz.npy', mmap_mode='r'); X[mm[o]] = np.asarray(Xm[ll[mm][o]], np.float64)
        rad = np.where(S['kind'][j] == 1, .075, .125); o_ = jd('cyl', X, np.c_[S['xyz'][j], S['normal'][j], rad, np.full(len(j), .15)]); off_sor[j] = o_[:, 1]; n_sor[j] = o_[:, 0]
    S.update(ground=gnd, sor_removed=rm, off_sor=off_sor, n_sor=n_sor); savez(JC/f'new_{prior}.npz', **S); return S
def main():
    T = Timer(); rec = {}
    for prior in PRIORS:
        Dz = loadz(JD/f'detect_{prior}.npz', ['patch', 'core', 'normal', 'patch_normal', 'tangent1', 'kind', 'building', 'area']); Dc = loadz(JC/f'detect_{prior}.npz'); A = loadz(JC/f'aftersor_{prior}.npz'); N = len(Dz['patch'])
        Zc = loadz(JRP.parent/'jr'/f'judgeC_{prior}.npz', ['patch_index', 'answer']); amap = np.full(int(max(Zc['patch_index'].max(), Dz['patch'].max())) + 1, -3, np.int16); amap[Zc['patch_index']] = Zc['answer']; case = amap[Dz['patch']]
        m1 = np.nan_to_num(Dc['mean1']); m2 = Dc['mean2']; sP = Dc['s1']; sM = Dc['s2']; w = sP**2/(sP**2 + sM**2); both = m1 + w*(m2 - m1); m2s = A['mean2_sor']
        def plan(det, sor):
            v = np.where(det == 2, 2, np.where(det == 0, 0, 1)).astype(np.int8); off = np.where(v == 2, m1, np.where(v == 0, both, m2s if sor else m2)); return v, off, np.isfinite(off)
        has = np.isfinite(m2); VER = {'MVS 점군 단독': (np.where(has, 1, -1).astype(np.int8), np.where(has, m2, np.nan), has), '사전 정보 단독': (np.full(N, 2, np.int8), np.zeros(N), np.ones(N, bool)),
                                     '1단계': plan(Dc['detect'], False), '1~2단계': plan(Dc['detect'], False), '1~3단계': plan(Dc['detect'], True), '고정 기준 판단': plan(Dc['detect_fixed'], True)}
        S = new_samples(prior); nw = len(S['xyz'])
        newsel = {'MVS 점군 단독': (np.ones(nw, bool), False), '사전 정보 단독': (np.zeros(nw, bool), False), '1단계': (np.ones(nw, bool), False), '1~2단계': (~S['ground'], False),
                  '1~3단계': (~S['ground'] & ~S['sor_removed'] & np.isfinite(S['off_sor']), True), '고정 기준 판단': (~S['ground'] & ~S['sor_removed'] & np.isfinite(S['off_sor']), True)}
        save_v = {}
        for cnd in CONDS:
            v, off, ok = VER[cnd]; c = Dz['core'] + np.nan_to_num(off)[:, None]*Dz['normal']
            pcs = dict(c=c[ok], n=Dz['patch_normal'][ok], t1=Dz['tangent1'][ok], kind=Dz['kind'][ok], case=case[ok], branch=np.zeros(ok.sum(), np.int8), building=Dz['building'][ok], verdict=v[ok], surf=np.flatnonzero(ok).astype(np.int64))
            ns, sorf = newsel[cnd]; offn = S['off_sor'] if sorf else S['target_off']; cc = S['xyz'][ns] + np.nan_to_num(offn[ns])[:, None]*S['normal'][ns]
            pcs = {k: np.concatenate([pcs[k], x]) for k, x in [('c', cc), ('n', S['normal'][ns]), ('t1', perp_t1(S['normal'][ns])), ('kind', S['kind'][ns]), ('case', np.full(ns.sum(), 10, np.int16)), ('branch', np.ones(ns.sum(), np.int8)),
                                                                  ('building', S['building'][ns]), ('verdict', np.ones(ns.sum(), np.int8)), ('surf', -1 - np.flatnonzero(ns).astype(np.int64))]}
            k = dedupe(pcs['c']); pcs = {kk: x[k] for kk, x in pcs.items()}; savez(PD/f'{prior}__{cnd}.npz', **pcs); save_v[f'verdict|{cnd}'] = v; save_v[f'offset|{cnd}'] = np.where(ok, off, np.nan); save_v[f'new_in|{cnd}'] = ns
            rec[f'{prior}|{cnd}'] = dict(pieces=int(len(pcs['c'])), prior_pieces=int((pcs['branch'] == 0).sum()), new_pieces=int((pcs['branch'] == 1).sum()), **{f'area_{VERD[j]}': float(Dz['area'][ok & (v == j)].sum()) for j in range(3)},
                                         target_missing_area=float(Dz['area'][~ok & (v >= 0)].sum()))
            print('PC', prior, cnd, rec[f'{prior}|{cnd}'], flush=True)
        save_v.update(prior_value=m1, mvs_value=m2, mvs_value_sor=m2s, both_value=both, sigma_prior=sP, sigma_mvs=sM); savez(JC/f'verdicts_{prior}.npz', **save_v)
        rec[f'{prior}|new'] = dict(samples=int(nw), ground=int(S['ground'].sum()), sor_removed=int(S['sor_removed'].sum()), no_target_after_sor=int((~np.isfinite(S['off_sor'])).sum()))
    dump(PD/'records.json', dict(at=now(), **jsafe(rec))); progress(f'덧붙임 1 4.1 조건 조각 끝: {T.s():.0f} s')
if __name__ == '__main__': main()
