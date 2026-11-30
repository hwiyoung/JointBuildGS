"""3.5·3.6절: 국소 표면마다 σ_MVS·σ_사전·L, 거리, 탐지 결과(L 과 고정 0.30 m), '사전 정보가 없음' 표본점 모음. 참값 읽지 않음.
입력 /out/jd/stage1/<prior>__<묶음>.npz, 정밀도 /out/precision/tie_sigma.npz.
-> /out/jd/detect_<prior>.npz (범위 국소 표면: patch, 건물, 지붕·벽, 넓이, 거리, 점 수, 계산, σ, L, 탐지, 고정 탐지 ...; new_*: 사전 정보가 없음 표본점). 사용: run.sh d6a_detect.py"""
from jd_common import *
from scipy.spatial import cKDTree
C = cfg(); M = C['m3c2']; DL = C['detection_limit']; MINP = M['min_points'][0]; Z = DL['z'][0]; REG = DL['reg_m'][0]; FIX = C['fixed_limit_m'][0]
def main():
    T = Timer(); B, site = scope_buildings(); tz = loadz(PMD/'tie_sigma.npz'); tr = cKDTree(tz['xyz']); rec = {}
    for prior in PRIORS:
        P = loadz(inp('patches', prior=prior), ['building', 'kind', 'area', 'centre', 'normal', 'tangent1', 'prior_height_m'])
        fs = sorted((JD/'stage1').glob(f'{prior}__*.npz')); parts = []; news = []
        for f in fs:
            z = loadz(f); s = z['scope']; parts.append({k: v[s] for k, v in z.items() if not k.startswith('new_') and len(v) == len(s)} | {'group': np.full(int(s.sum()), f.stem.split('__')[1])})
            if 'new_xyz' in z: news.append({k[4:]: v for k, v in z.items() if k.startswith('new_')} | {'group': np.full(len(z['new_xyz']), f.stem.split('__')[1])})
        S = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}; pid = S['patch']; assert len(np.unique(pid)) == len(pid), '국소 표면이 두 묶음에 듦'
        want = np.flatnonzero(np.isin(P['building'], list(B))); missing = np.setdiff1d(want, pid); rec[f'{prior}|missing_patches'] = int(len(missing))
        o = np.argsort(pid); S = {k: v[o] for k, v in S.items()}; pid = S['patch']
        N = S['normal']; has = S['n'] >= MINP; sig = np.full((len(pid), 3), np.nan); g = np.isfinite(S['nearest_xyz']).all(1)
        if g.any(): _, j = tr.query(S['nearest_xyz'][g], workers=24); sig[g] = tz['sigma'][j]
        sM = np.sqrt(((N*sig)**2).sum(1)); sP = np.full(len(pid), DL['sigma_prior_m']['ALS' if prior == 'ALS' else 'LoD2'][0]); L = Z*(np.sqrt(sM**2 + sP**2) + REG)
        d = np.where(has, S['m_mvs'] - S['m_prior'], np.nan)
        det = np.where(~has, 2, np.where(np.abs(d) <= L, 0, 1)).astype(np.int8); detF = np.where(~has, 2, np.where(np.abs(d) <= FIX, 0, 1)).astype(np.int8)
        out = dict(patch=pid, building=P['building'][pid], site=np.array([site[b] for b in P['building'][pid]]), kind=P['kind'][pid], area=P['area'][pid], core=S['core'], normal=N, patch_normal=P['normal'][pid], tangent1=P['tangent1'][pid],
                   n=S['n'], n1=S['n1'], n2=S['n2'], calc=S['calc'], m_mvs=S['m_mvs'], sd=S['sd'], m_prior=S['m_prior'], m_prior_src=S['m_prior_src'], als_n=S['als_n'], als_normal_points=S['als_normal_points'],
                   dist=d, sigma_xyz=sig, sigma_mvs=sM, sigma_prior=sP, L=L, detect=det, detect_fixed=detF, nearest_xyz=S['nearest_xyz'], group=S['group'])
        if news:
            NW = {k: np.concatenate([p[k] for p in news]) for k in news[0]}; inb = np.isin(NW['building'], list(B)); NW = {k: v[inb] for k, v in NW.items()}
            out.update({f'new_{k}': v for k, v in NW.items()}); out['new_site'] = np.array([site[b] for b in NW['building']])
        savez(JD/f'detect_{prior}.npz', **out)
        a = lambda m: float(out['area'][m].sum()); rec[prior] = dict(surfaces=len(pid), area=a(np.ones(len(pid), bool)), **{f'area_{DET[k]}': a(det == k) for k in range(3)}, **{f'area_fixed_{DET[k]}': a(detF == k) for k in range(3)},
                                                     new_samples=int(len(out.get('new_xyz', []))), new_area=0.0625*len(out.get('new_xyz', [])), L_median=float(np.nanmedian(L)), sigma_mvs_median=float(np.nanmedian(sM)))
        print('DET', prior, json.dumps(jsafe(rec[prior]), ensure_ascii=False), flush=True)
    dump(JD/'detect_records.json', dict(at=now(), **jsafe(rec))); progress(f'3.5·3.6 탐지 끝: {json.dumps(jsafe(rec), ensure_ascii=False)[:600]}')
if __name__ == '__main__': main()
