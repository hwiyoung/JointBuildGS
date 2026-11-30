"""6.1절 조건마다 깊이 목표 조각. 참값 읽지 않음(정답 코드 case 는 앞 작업 판단 정답 열을 채점의 '정답 없음' 빼기에만 옮겨 씀).
조각 = 국소 표면마다 한 변 0.25 m, 목표 위치 중심, 패치 법선·tangent1(앞 작업 j4 ga() 와 같은 꼴); '사전 정보가 없음' 조각 = 표본점 + 목표 거리 × 표본 법선.
앞 작업 j4 dedupe 와 같은 0.25 m 칸 중복 빼기(차례: 사전 정보 국소 표면 먼저, 다음 사전 정보가 없음).
-> /out/jd/pieces/<prior>__<조건>.npz (c n t1 kind case branch building verdict surf), /out/jd/verdicts_<prior>.npz (조건마다 국소 표면 판정·목표 거리). 사용: run.sh d6b_pieces.py"""
from jd_common import *
C = cfg(); MINP = C['m3c2']['min_points'][0]; PD = JD/'pieces'; PD.mkdir(parents=True, exist_ok=True)
CONDS = ['MVS 점군 단독', '사전 정보 단독', '1단계', '1~2단계', '1~3단계', '고정 기준 판단']
def dedupe(c):
    g = np.floor(c/0.25).astype(np.int64); _, first = np.unique(g, axis=0, return_index=True); k = np.zeros(len(c), bool); k[first] = True; return k
def main():
    T = Timer(); rec = {}
    for prior in PRIORS:
        Dz = loadz(JD/f'detect_{prior}.npz'); S2 = loadz(JD/f'stage2_{prior}.npz'); S3 = loadz(JD/f'stage3_{prior}.npz'); N = len(Dz['patch'])
        Zc = loadz(JRP.parent/('jr' if JS == 'ga3' else 'jr_full')/f'judgeC_{prior}.npz', ['patch_index', 'answer']); amap = np.full(int(max(Zc['patch_index'].max(), Dz['patch'].max())) + 1, -3, np.int16); amap[Zc['patch_index']] = Zc['answer']
        case = amap[Dz['patch']]; nrm = Dz['normal']; core = Dz['core']; has = Dz['n'] >= MINP
        sP = Dz['sigma_prior']; sM = Dz['sigma_mvs']; w = sP**2/(sP**2 + sM**2)       # 두 자료: 분산 역수 가중(사전 정보 자리 0, MVS 자리 m)
        off_prior = np.zeros(N); off_mvs = Dz['m_mvs']; off_mvs_sor = np.where(S3['n_sor'] >= 1, S3['m_sor'], np.nan)
        nw = len(Dz['new_xyz']) if 'new_xyz' in Dz else 0
        new = dict(c=Dz['new_xyz'] + np.nan_to_num(Dz['new_target_off'])[:, None]*Dz['new_normal'], n=Dz['new_normal'], t1=perp_t1(Dz['new_normal']), kind=Dz['new_kind'], building=Dz['new_building']) if nw else None
        new_sor_c = Dz['new_xyz'] + np.nan_to_num(S3['new_off_sor'])[:, None]*Dz['new_normal'] if nw else None
        bld = S2['cls'] == 1 if nw else None; keep3 = ~S3['new_removed'] & np.isfinite(S3['new_off_sor']) if nw else None
        VER = {}; OFF = {}
        def plan(det, use_sor):
            v = np.where(det == 2, 2, np.where(det == 0, 0, 1)).astype(np.int8); mm = off_mvs_sor if use_sor else off_mvs
            off = np.where(v == 2, off_prior, np.where(v == 0, w*off_mvs, mm)); ok = np.isfinite(off); return v, off, ok
        VER['MVS 점군 단독'] = (np.where(has, 1, -1).astype(np.int8), np.where(has, off_mvs, np.nan), has)
        VER['사전 정보 단독'] = (np.full(N, 2, np.int8), off_prior, np.ones(N, bool))
        VER['1단계'] = plan(Dz['detect'], False); VER['1~2단계'] = plan(Dz['detect'], False); VER['1~3단계'] = plan(Dz['detect'], True); VER['고정 기준 판단'] = plan(Dz['detect_fixed'], True)
        newsel = {'MVS 점군 단독': (np.ones(nw, bool), False), '사전 정보 단독': (np.zeros(nw, bool), False), '1단계': (np.ones(nw, bool), False), '1~2단계': (bld, False), '1~3단계': (bld & keep3 if nw else None, True), '고정 기준 판단': (bld & keep3 if nw else None, True)}
        save_v = {}
        for cnd in CONDS:
            v, off, ok = VER[cnd]; off_c = core + np.nan_to_num(off)[:, None]*nrm
            # 사전 정보 판정 = 앞 작업 '사전 정보 단독' 자리(패치 법선 방향 prior_height, 핵심점과 같음)
            pcs = dict(c=off_c[ok], n=Dz['patch_normal'][ok], t1=Dz['tangent1'][ok], kind=Dz['kind'][ok], case=case[ok], branch=np.zeros(ok.sum(), np.int8), building=Dz['building'][ok], verdict=v[ok], surf=np.flatnonzero(ok).astype(np.int64))
            if nw:
                ns, sorf = newsel[cnd]; cc = (new_sor_c if sorf else new['c'])[ns]
                pcs = {k: np.concatenate([pcs[k], x]) for k, x in [('c', cc), ('n', new['n'][ns]), ('t1', new['t1'][ns]), ('kind', new['kind'][ns]), ('case', np.full(ns.sum(), 10, np.int16)), ('branch', np.ones(ns.sum(), np.int8)),
                                                                      ('building', new['building'][ns]), ('verdict', np.ones(ns.sum(), np.int8)), ('surf', -1 - np.flatnonzero(ns).astype(np.int64))]}
            k = dedupe(pcs['c']); pcs = {kk: x[k] for kk, x in pcs.items()}; savez(PD/f'{prior}__{cnd}.npz', **pcs); save_v[f'verdict|{cnd}'] = v; save_v[f'offset|{cnd}'] = np.where(ok, off, np.nan)
            if nw: save_v[f'new_in|{cnd}'] = newsel[cnd][0]
            rec[f'{prior}|{cnd}'] = dict(pieces=int(len(pcs['c'])), dedupe_dropped=int((~k).sum()), prior_pieces=int((pcs['branch'] == 0).sum()), new_pieces=int((pcs['branch'] == 1).sum()), **{f'area_{VERD[j]}': float(Dz['area'][ok & (v == j)].sum()) for j in range(3)})
            print('PC', prior, cnd, rec[f'{prior}|{cnd}'], flush=True)
        savez(JD/f'verdicts_{prior}.npz', **save_v)
    dump(PD/'records.json', dict(at=now(), **jsafe(rec))); progress(f'6.1 조건 조각 끝: {T.s():.0f} s')
if __name__ == '__main__': main()
