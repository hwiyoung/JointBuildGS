"""덧붙임 2 4절·5.2: 조건마다 깊이 목표 조각(덧붙임 1 e6_pieces·묶음 나 d6b 와 같은 꼴·0.25 m 중복 빼기). 값은 CloudCompare 출력(g3 collect)과 정제된 덮임(g2)에서 옮김. 기준 자료 읽지 않음(상한만 'upper' 에서 채점 거리로 고름).
국소 표면: 사전 정보 값 m1 = mean1(구름 1 점 없으면 0 = 핵심점), MVS 값 m2 = mean2(정제된 MVS 점군). σ_사전 = 사양, s_MVS = 표준 방식 STD_cloud2(점 4개 미만 없음), σ_MVS(정밀도 지도) = SigmaN_cloud2.
  유의한 변화 없음: m1 + w(m2 − m1), w = σ_사전²/(σ_사전² + s²)  (s = s_MVS; '정밀도 지도로 가중' 은 s = σ_MVS); s 없음 → m1
  유의한 변화 있음: m2 / MVS 점이 없음: m1 / 사전 정보가 없음: 표본점 + 정제된 점 작은 원통 평균(묶음 나 원통)
조건(10동): MVS 점군 단독 + 이상치 제거, 새 판단, 새 판단 정밀도 지도로 가중, 고정 기준 판단(|거리| > 0.30), 사전 정보 값(내부: 상한·f7·f8 용, 표본 없음). MVS 점군 단독·사전 정보 단독은 덧붙임 1 파일.
151동은 MVS 점군 단독(정제 전 'r' 실행 + 정제 전 덮임 stage1_raw)·사전 정보 단독(핵심점)도 여기서 만듦.
-> /out/jdcc2/pieces/<prior>__<조건>.npz, verdicts_<prior>.npz, new_<prior>.npz. 사용: run2.sh g4_pieces.py [build | upper]"""
from g_common import *
import d3_stage1 as D3
PD = JC2/'pieces'; PD.mkdir(parents=True, exist_ok=True)
C = cfg(); SIGP = {p: C['detection_limit']['sigma_prior_m'][p][0] for p in PRIORS}
CONDS = ['MVS 점군 단독 + 이상치 제거', '새 판단', '새 판단, 정밀도 지도로 가중', '고정 기준 판단', '사전 정보 값'] + (['MVS 점군 단독', '사전 정보 단독'] if JS != 'ga3' else [])
def dedupe(c):
    g = np.floor(c/0.25).astype(np.int64); _, first = np.unique(g, axis=0, return_index=True); k = np.zeros(len(c), bool); k[first] = True; return k
def new_samples(prior, sd):
    B, site = scope_buildings(); parts = []
    for g in D3.groups(B, site):
        z = loadz(sd/f'{prior}__{g}.npz')
        if 'new_xyz' not in z: continue
        m = np.isin(z['new_building'], list(B)); parts.append({k[4:]: z[k][m] for k in z.keys() if k.startswith('new_')})
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
def case_of(prior, patch):
    Zc = loadz(JRP.parent/'jr'/f'judgeC_{prior}.npz', ['patch_index', 'answer']) if JS == 'ga3' else loadz(Path('/jr/jr_full')/f'judgeC_{prior}.npz', ['patch_index', 'answer'])
    amap = np.full(int(max(Zc['patch_index'].max(), patch.max())) + 1, -3, np.int16); amap[Zc['patch_index']] = Zc['answer']; return amap[patch]
def targets(prior, det, s):
    """탐지 결과(0·1·2)와 가중에 쓸 MVS 정밀도 s -> 판정(0 두 자료, 1 MVS, 2 사전 정보), 거리, 목표 있음, MVS 무게(1 − w)."""
    Dc = loadz(JC2/f'detect_{prior}.npz', ['mean1', 'mean2']); m1 = np.nan_to_num(Dc['mean1']); m2 = Dc['mean2']; sP = SIGP[prior]
    w = sP**2/(sP**2 + s**2); both = m1 + w*(m2 - m1); okb = np.isfinite(s) & np.isfinite(m2)
    v = np.where(det == 2, 2, np.where(det == 1, 1, np.where(okb, 0, 2))).astype(np.int8); off = np.where(v == 2, m1, np.where(v == 1, m2, both))
    return v, off, np.isfinite(off), np.where(v == 0, w, np.nan)
def build():
    T = Timer(); rec = {}
    for prior in PRIORS:
        Dz = loadz(JD/f'detect_{prior}.npz', ['patch', 'core', 'patch_normal', 'tangent1', 'normal', 'kind', 'building', 'area']); Dc = loadz(JC2/f'detect_{prior}.npz'); N = len(Dz['patch']); case = case_of(prior, Dz['patch'])
        m1 = np.nan_to_num(Dc['mean1']); m2 = Dc['mean2']; has = np.isfinite(m2)
        S = new_samples(prior, JC2/'stage1'); savez(JC2/f'new_{prior}.npz', **S); nw = len(S['xyz'])
        VER = {'MVS 점군 단독 + 이상치 제거': (np.where(has, 1, -1).astype(np.int8), m2, has, np.full(N, np.nan)), '새 판단': targets(prior, Dc['detect'], Dc['s_mvs']),
               '새 판단, 정밀도 지도로 가중': targets(prior, Dc['detect'], Dc['s2']), '고정 기준 판단': targets(prior, Dc['detect_fixed'], Dc['s_mvs']), '사전 정보 값': (np.full(N, 2, np.int8), m1, np.ones(N, bool), np.full(N, np.nan))}
        NEW = {c: S for c in CONDS}; NEW['사전 정보 값'] = None
        if JS != 'ga3':
            Sr = new_samples(prior, JC2/'stage1_raw'); savez(JC2/f'new_raw_{prior}.npz', **Sr); m2r = Dc['mean2_raw']; hr = np.isfinite(m2r)
            VER['MVS 점군 단독'] = (np.where(hr, 1, -1).astype(np.int8), m2r, hr, np.full(N, np.nan)); VER['사전 정보 단독'] = (np.full(N, 2, np.int8), np.zeros(N), np.ones(N, bool), np.full(N, np.nan)); NEW['MVS 점군 단독'] = Sr; NEW['사전 정보 단독'] = None
        save_v = {}
        for cnd in CONDS:
            v, off, ok, wmv = VER[cnd]; c = Dz['core'] + np.nan_to_num(off)[:, None]*Dz['normal']
            pcs = dict(c=c[ok], n=Dz['patch_normal'][ok], t1=Dz['tangent1'][ok], kind=Dz['kind'][ok], case=case[ok], branch=np.zeros(ok.sum(), np.int8), building=Dz['building'][ok], verdict=v[ok], surf=np.flatnonzero(ok).astype(np.int64))
            Sn = NEW[cnd]
            if Sn is not None:
                cc = Sn['xyz'] + np.nan_to_num(Sn['target_off'])[:, None]*Sn['normal']; k_ = len(cc)
                pcs = {k: np.concatenate([pcs[k], x]) for k, x in [('c', cc), ('n', Sn['normal']), ('t1', perp_t1(Sn['normal'])), ('kind', Sn['kind']), ('case', np.full(k_, 10, np.int16)), ('branch', np.ones(k_, np.int8)),
                                                                  ('building', Sn['building']), ('verdict', np.ones(k_, np.int8)), ('surf', -1 - np.arange(k_, dtype=np.int64))]}
            k = dedupe(pcs['c']); pcs = {kk: x[k] for kk, x in pcs.items()}; savez(PD/f'{prior}__{cnd}.npz', **pcs)
            save_v[f'verdict|{cnd}'] = v; save_v[f'offset|{cnd}'] = np.where(ok, off, np.nan); save_v[f'mvs_weight|{cnd}'] = 1 - wmv if np.isfinite(wmv).any() else wmv
            rec[f'{prior}|{cnd}'] = dict(pieces=int(len(pcs['c'])), prior_pieces=int((pcs['branch'] == 0).sum()), new_pieces=int((pcs['branch'] == 1).sum()), **{f'area_{VERD[j]}': float(Dz['area'][ok & (v == j)].sum()) for j in range(3)},
                                         target_missing_area=float(Dz['area'][~ok & (v >= 0)].sum()))
            print('PC', prior, cnd, rec[f'{prior}|{cnd}'], flush=True)
        savez(JC2/f'verdicts_{prior}.npz', **save_v); rec[f'{prior}|new'] = dict(samples=int(nw))
    old = json.loads((PD/'records.json').read_text()) if (PD/'records.json').exists() else {}; old.update(jsafe(rec)); dump(PD/'records.json', old); progress(f'덧붙임 2 4절 조건 조각 끝: {T.s():.0f} s')
def upper():
    """상한(참고): 국소 표면마다 사전 정보 값(m1)·MVS 값(정제 m2) 조각 가운데 기준 자료에 더 가까운 쪽(한쪽만 있으면 그쪽), 사전 정보가 없음은 새 판단 표본."""
    import d8a_surfaces as D8A, g5_score as G5
    for prior in PRIORS:
        Dz = loadz(JD/f'detect_{prior}.npz', ['patch']); N = len(Dz['patch']); nw = len(loadz(JC2/f'new_{prior}.npz', ['xyz'])['xyz'])
        dm, _ = D8A.piece_dist(prior, 'MVS 점군 단독 + 이상치 제거', N, nw); dp, _ = D8A.piece_dist(prior, '사전 정보 값', N, nw)
        PM = loadz(PD/f'{prior}__MVS 점군 단독 + 이상치 제거.npz'); PP = loadz(PD/f'{prior}__사전 정보 값.npz'); P3 = loadz(PD/f'{prior}__새 판단.npz')
        useM = np.isfinite(dm) & ~(dp <= dm); useP = ~useM; sm = PM['surf']; sp = PP['surf']; km = (sm >= 0) & useM[np.maximum(sm, 0)]; kp = (sp >= 0) & useP[np.maximum(sp, 0)]; kn = P3['surf'] < 0
        out = {k: np.concatenate([PM[k][km], PP[k][kp], P3[k][kn]]) for k in PM}; savez(PD/f'{prior}__상한.npz', **out); print('UPPER', prior, int(km.sum()), int(kp.sum()), int(kn.sum()), flush=True)
if __name__ == '__main__': {'build': build, 'upper': upper}[(sys.argv[1:] or ['build'])[0]]()
