"""덧붙임 1 3.1: 1단계 변화 탐지를 CloudCompare M3C2 플러그인(정밀도 지도 방식)으로 계산. 이 스크립트는 입력을 자르고 형식을 바꾸고(prep), CloudCompare 출력을 읽어 옮김(collect).
CloudCompare 실행은 e1_cc_run.sh(별도 이미지, 이름 붙인 컨테이너·제한 시간). 기준 자료 읽지 않음.
건물마다(묶음 나와 같은 10동, 같은 핵심점·법선):
  구름 1 = 사전 정보. LoD2: 건물 상자 ±2 m 안 모든 LoD2 국소 표면 핵심점(묶음 나 핵심점과 같은 규칙), 항공 LiDAR: 상자 안 항공 LiDAR 점 + 그 건물 정합 이동(als_shift_m).
           정밀도 스칼라 필드 sx·sy·sz = σ_사전(LoD2 0.30, 항공 LiDAR 0.15).
  구름 2 = MVS 점군(WIDEN0, 솎지 않음) 상자 안 점, sx·sy·sz = 묶음 가 정밀도 지도.
  핵심점 = 그 건물 국소 표면 핵심점, 법선 = 앞 발주문 3.2절 법선(핵심점 법선 방식 NormalMode=5).
  첫 계산: 지름 0.36 m, 앞뒤 1 m. 두 번째 계산: 첫 계산에서 값이 없는(CloudCompare 가 MVS 점을 못 찾은) 지붕 핵심점만, 앞뒤 = 가장 높은 건물 높이 37.22 m, 구름 2 = 그 핵심점 XY 상자 ±1 m 의 모든 높이.
  좌표는 건물 핵심점 평균(반올림)을 빼서 넣음(CloudCompare 는 좌표를 float 로 저장).
출력 위치: 매개변수 이름은 ProjDestIndex(0 구름 1, 1 구름 2, 2 핵심점). 처음 실행은 'ExportOption=0'(읽히지 않는 이름)이라 기본값 1(구름 2)로 나옴 → 출력 점 − 핵심점 = mean2 × 법선. mean1 은 같은 입력을 ProjDestIndex=0 으로 다시 돌린 <건물>_<calc>p 에서 읽음(2026-12-01 22시 고침).
-> /out/cc/m3c2/<prior>/<건물>_<calc>/{cloud1,cloud2,core}.ply, params.txt, cmd.txt, 출력 asc; /out/jdcc/detect_<prior>.npz. 사용: run.sh e1_cc_m3c2.py prep|collect [prior ...]"""
from jd_common import *
import d3_stage1 as D3
C = cfg(); M = C['m3c2']; DI = M['diameter_m'][0]; H1 = M['half_length_first_m'][0]; SIGP = {p: C['detection_limit']['sigma_prior_m'][p][0] for p in PRIORS}
CC = OUT/'cc'/'m3c2'; JC = OUT/'jdcc'; JC.mkdir(parents=True, exist_ok=True)
def ply(path, X, N=None, S=None):
    """이진 PLY: x y z(double), nx ny nz(float), scalar_sx·sy·sz(float). scalar_ 이름이어야 화면 없는 모드에서 스칼라 필드로 읽힘(2026-12-01 확인)."""
    n = len(X); dt = [('x', '<f8'), ('y', '<f8'), ('z', '<f8')] + ([('nx', '<f4'), ('ny', '<f4'), ('nz', '<f4')] if N is not None else []) + ([('scalar_sx', '<f4'), ('scalar_sy', '<f4'), ('scalar_sz', '<f4')] if S is not None else [])
    a = np.empty(n, dt); a['x'], a['y'], a['z'] = X[:, 0], X[:, 1], X[:, 2]
    if N is not None: a['nx'], a['ny'], a['nz'] = N[:, 0], N[:, 1], N[:, 2]
    if S is not None: a['scalar_sx'], a['scalar_sy'], a['scalar_sz'] = S[:, 0], S[:, 1], S[:, 2]
    h = 'ply\nformat binary_little_endian 1.0\nelement vertex %d\n' % n + ''.join(f"property {'double' if t == '<f8' else 'float'} {k}\n" for k, t in dt) + 'end_header\n'
    with open(path, 'wb') as f: f.write(h.encode()); f.write(a.tobytes())
def params(depth, proj=1):
    return '\n'.join(['[General]', 'M3C2VER=1', f'SearchScale={DI}', f'SearchDepth={depth}', 'NormalMode=5', 'NormalScale=1', 'UseMedian=false', 'UseSinglePass4Depth=true', 'PositiveSearchOnly=false',
                      'RegistrationErrorEnabled=false', 'RegistrationError=0', 'UseMinPoints4Stat=false', 'MinPoints4Stat=4', 'ExportStdDevInfo=true', 'ExportDensityAtProjScale=true', f'ProjDestIndex={proj}', 'UseOriginalCloud=false',
                      'SubsampleEnabled=false', 'UsePrecisionMaps=true', 'PM1Scale=1', 'PM2Scale=1', 'MaxThreadCount=16']) + '\n'
def mvs_box(lo, hi, zlim=True):
    tiles = [t for t in D3.TILES if (lambda c: c[0] <= hi[0] and c[1] >= lo[0] and c[2] <= hi[1] and c[3] >= lo[1])(tile_core(t))]; Xs, Ss = [], []
    for t in tiles:
        X = np.load(WI/'points'/t/'mvs_a_xyz.npy', mmap_mode='r'); S = np.load(PMD/'points'/f'{t}.npy', mmap_mode='r')
        for s in range(0, len(X), 20_000_000):
            q = np.asarray(X[s:s+20_000_000], np.float64); k = ((q[:, :2] >= lo[:2]) & (q[:, :2] <= hi[:2])).all(1)
            if zlim: k &= (q[:, 2] >= lo[2]) & (q[:, 2] <= hi[2])
            if k.any(): Xs.append(q[k]); Ss.append(np.asarray(S[s:s+20_000_000][k], np.float64))
    return (np.concatenate(Xs), np.concatenate(Ss)) if Xs else (np.zeros((0, 3)), np.zeros((0, 3)))
def prior_cloud(prior, b, lo, hi, Dz, shift):
    if prior == 'LoD2':
        P = loadz(inp('patches', prior='LoD2'), ['centre', 'normal', 'prior_height_m']); ok = np.isfinite(P['prior_height_m']) & np.isfinite(P['normal']).all(1)
        c = P['centre'] + np.nan_to_num(P['prior_height_m'])[:, None]*np.nan_to_num(P['normal']); m = ok & ((c >= lo) & (c <= hi)).all(1); return c[m]
    tiles = [t for t in D3.TILES if (lambda q: q[0] <= hi[0] and q[1] >= lo[0] and q[2] <= hi[1] and q[3] >= lo[1])(tile_core(t))]; Xs = []
    for t in tiles:
        A = np.load(WI/'points'/t/'als_xyz.npy').astype(np.float64) + shift; Xs.append(A[((A >= lo) & (A <= hi)).all(1)])
    return np.concatenate(Xs)
def prep(priors):
    B, site = scope_buildings(); HMAX = json.loads((OUT/'hmax.json').read_text())['hmax_m']; T = Timer(); rec = {}
    for prior in priors:
        Dz = loadz(JD/f'detect_{prior}.npz', ['patch', 'building', 'core', 'normal', 'kind']); sh_b = {}
        if prior == 'ALS':
            Bf = buildings('full')
            for b in B: sh_b[b] = np.array(Bf[b]['als_shift_m'] if b in Bf else [0., 0., 0.], float)   # 묶음 나 d3 와 같음: 패치 자리 = 원래 자리 + 이동
        for b in sorted(B):
            m = np.flatnonzero(Dz['building'] == b)
            if not len(m): continue
            core = Dz['core'][m]; nr = Dz['normal'][m]; sh = np.round(core.mean(0)); lo = core.min(0) - 2; hi = core.max(0) + 2
            d = CC/prior/f'{b}_1'; d.mkdir(parents=True, exist_ok=True)
            P1 = prior_cloud(prior, b, lo, hi, Dz, sh_b.get(b, 0)); X2, S2 = mvs_box(lo, hi)
            ply(d/'cloud1.ply', P1 - sh, S=np.full((len(P1), 3), SIGP[prior])); ply(d/'cloud2.ply', X2 - sh, S=S2); ply(d/'core.ply', core - sh, N=nr); (d/'params.txt').write_text(params(H1))
            dump(d/'prep.json', dict(at=now(), prior=prior, building=b, calc=1, cores=int(len(m)), cloud1=int(len(P1)), cloud2=int(len(X2)), shift=sh.tolist(), rows=m.tolist(), als_shift=np.asarray(sh_b.get(b, [0., 0., 0.]), float).tolist() if prior == 'ALS' else None))
            rec[f'{prior}|{b}|1'] = dict(cores=int(len(m)), cloud1=int(len(P1)), cloud2=int(len(X2))); print('PREP', prior, b, rec[f'{prior}|{b}|1'], round(T.s()), flush=True)
    dump(CC/'prep_records.json', dict(at=now(), **rec))
def prep2(priors):
    """두 번째 계산: 첫 계산 출력에서 값이 없는 지붕 핵심점."""
    HMAX = json.loads((OUT/'hmax.json').read_text())['hmax_m']; rec = {}
    for prior in priors:
        for d1 in sorted((CC/prior).glob('*_1')):
            pj = json.loads((d1/'prep.json').read_text()); b = pj['building']; out = read_out(d1)
            if out is None: continue
            Dz = loadz(JD/f'detect_{prior}.npz', ['core', 'normal', 'kind']); rows = np.array(pj['rows']); sel = rows[(~np.isfinite(out['dist'])) & (Dz['kind'][rows] == 1)]
            if not len(sel): continue
            core = Dz['core'][sel]; nr = Dz['normal'][sel]; sh = np.array(pj['shift']); lo = core.min(0) - 1; hi = core.max(0) + 1
            d = CC/prior/f'{b}_2'; d.mkdir(parents=True, exist_ok=True); X2, S2 = mvs_box(lo, hi, zlim=False)
            lo1 = np.r_[lo[:2], -1e9]; hi1 = np.r_[hi[:2], 1e9]; P1 = prior_cloud(prior, b, np.r_[lo[:2] - 1, core[:, 2].min() - HMAX - 1], np.r_[hi[:2] + 1, core[:, 2].max() + HMAX + 1], None, np.array(pj['als_shift'] or [0, 0, 0]))
            ply(d/'cloud1.ply', P1 - sh, S=np.full((len(P1), 3), SIGP[prior])); ply(d/'cloud2.ply', X2 - sh, S=S2); ply(d/'core.ply', core - sh, N=nr); (d/'params.txt').write_text(params(HMAX))
            dump(d/'prep.json', dict(at=now(), prior=prior, building=b, calc=2, cores=int(len(sel)), cloud1=int(len(P1)), cloud2=int(len(X2)), shift=sh.tolist(), rows=sel.tolist(), half_length=HMAX))
            rec[f'{prior}|{b}|2'] = dict(cores=int(len(sel)), cloud1=int(len(P1)), cloud2=int(len(X2))); print('PREP2', prior, b, rec[f'{prior}|{b}|2'], flush=True)
    dump(CC/'prep2_records.json', dict(at=now(), **rec))
def read_out(d):
    f = sorted(d.glob('cloud1_M3C2*.asc'))
    if not f: return None
    import pandas as pd
    A = pd.read_csv(f[-1], sep=' '); A.columns = [c.strip().lstrip('/') for c in A.columns]; pj = json.loads((d/'prep.json').read_text())
    assert len(A) == pj['cores'], ('출력 줄 수 다름', d)
    col = lambda pat: A.filter(regex=pat).iloc[:, 0].to_numpy(np.float64)
    return dict(xyz=A[['X', 'Y', 'Z']].to_numpy(np.float64) + np.array(pj['shift']), dist=col('(?i)M3C2[ _]distance'), lod=col('(?i)uncertainty'), sig=col('(?i)significant'), n1=col('(?i)Npoints_cloud1'), n2=col('(?i)Npoints_cloud2'),
                s1=col('(?i)(SigmaN|STD)_cloud1'), s2=col('(?i)(SigmaN|STD)_cloud2'), pm=any(c.startswith('SigmaN') for c in A.columns), cols=list(A.columns))
def proj(d, Dz, rows):
    r = read_out(d); v = r['xyz'] - Dz['core'][rows]; return r, np.einsum('ij,ij->i', v, Dz['normal'][rows]), np.linalg.norm(v - np.einsum('ij,ij->i', v, Dz['normal'][rows])[:, None]*Dz['normal'][rows], axis=1)
def prep_p(priors):
    """mean1 을 얻으려고 같은 입력(하드링크)을 ProjDestIndex=0(구름 1 에 투영)으로 다시 돌릴 폴더."""
    for prior in priors:
        for d in sorted((CC/prior).glob('*_[12]')):
            dp = d.parent/(d.name + 'p'); dp.mkdir(exist_ok=True)
            for f in ('cloud1.ply', 'cloud2.ply', 'core.ply', 'prep.json'):
                if not (dp/f).exists(): os.link(d/f, dp/f)
            (dp/'params.txt').write_text((d/'params.txt').read_text().replace('ExportOption=0', 'ProjDestIndex=0').replace('ProjDestIndex=1', 'ProjDestIndex=0'))
            (dp/'cc_args.txt').write_text((d/'cc_args.txt').read_text())
def collect(priors):
    rec = {}
    for prior in priors:
        Dz = loadz(JD/f'detect_{prior}.npz'); N = len(Dz['patch']); o = {k: np.full(N, np.nan) for k in ['dist', 'lod', 'sig', 'n1', 'n2', 's1', 's2', 'mean1', 'mean2']}; calc = np.zeros(N, np.int8); pmall = True; perp_max = 0.; chk = []
        for d in sorted((CC/prior).glob('*_1')) + sorted((CC/prior).glob('*_2')):
            pj = json.loads((d/'prep.json').read_text()); rows = np.array(pj['rows'])
            r, m2p, pe = proj(d, Dz, rows); r1, m1p, pe1 = proj(d.parent/(d.name + 'p'), Dz, rows); pmall &= r['pm'] & r1['pm']; perp_max = max(perp_max, float(pe.max()), float(pe1.max()))
            assert np.allclose(np.nan_to_num(r['dist'], nan=-9), np.nan_to_num(r1['dist'], nan=-9), atol=1e-6), ('두 실행의 거리 다름', d)
            mean2 = np.where(r['n2'] > 0, m2p, np.nan); mean1 = np.where(r1['n1'] > 0, m1p, np.nan); ok = np.isfinite(r['dist']) & np.isfinite(mean1) & np.isfinite(mean2)
            if ok.any(): chk.append(np.abs(mean2[ok] - mean1[ok] - r['dist'][ok]))
            rr = np.isfinite(r['dist']) if pj['calc'] == 2 else np.ones(len(rows), bool); put = rows[rr]
            for k in ['dist', 'lod', 'sig', 'n1', 'n2', 's1', 's2']: o[k][put] = r[k][rr]
            o['mean1'][put] = mean1[rr]; o['mean2'][put] = mean2[rr]; calc[put] = np.where(np.isfinite(r['dist'][rr]), pj['calc'], 0)
        det = np.where(~np.isfinite(o['dist']), 2, np.where(o['sig'] > .5, 1, 0)).astype(np.int8); detf = np.where(~np.isfinite(o['dist']), 2, np.where(np.abs(o['dist']) > 0.30, 1, 0)).astype(np.int8)   # 고정 기준 판단: CloudCompare 거리 대 0.30 m
        savez(JC/f'detect_{prior}.npz', **{k: v for k, v in o.items()}, calc=calc, detect=det, detect_fixed=detf, patch=Dz['patch'], building=Dz['building'], kind=Dz['kind'], area=Dz['area'], core=Dz['core'], normal=Dz['normal'])
        lodf = 1.96*np.sqrt(o['s1']**2 + o['s2']**2); ok = np.isfinite(lodf) & np.isfinite(o['lod']); cc = np.concatenate(chk) if chk else np.zeros(1)
        rec[prior] = dict(precision_maps_on=bool(pmall), projection_off_normal_max_m=perp_max, mean2_minus_mean1_minus_dist_abs_max=float(cc.max()), area={DET[j]: float(Dz['area'][det == j].sum()) for j in range(3)}, area_fixed={DET[j]: float(Dz['area'][detf == j].sum()) for j in range(3)},
                          lod_vs_formula_abs_diff_median=float(np.median(np.abs(o['lod'][ok] - lodf[ok]))) if ok.any() else None, lod_vs_formula_abs_diff_max=float(np.max(np.abs(o['lod'][ok] - lodf[ok]))) if ok.any() else None,
                          second_calc_values=int((calc == 2).sum()), no_value=int((det == 2).sum()), no_value_cloud1_empty_area=float(Dz['area'][(det == 2) & (np.nan_to_num(o['n1']) == 0) & (np.nan_to_num(o['n2']) > 0)].sum()))
        print('COLLECT', prior, rec[prior], flush=True)
    dump(JC/'detect_records.json', dict(at=now(), **jsafe(rec))); progress(f'덧붙임 1 3.1 CloudCompare M3C2 옮김(투영 고침): {json.dumps(jsafe(rec), ensure_ascii=False)[:600]}')
if __name__ == '__main__':
    a = sys.argv[1]; pr = sys.argv[2:] or PRIORS; {'prep': prep, 'prep2': prep2, 'prep_p': prep_p, 'collect': collect}[a](pr)
