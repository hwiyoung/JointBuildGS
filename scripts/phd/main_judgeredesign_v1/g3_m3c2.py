"""덧붙임 2 2절·3.1: 2단계 변화 탐지 = CloudCompare M3C2 정밀도 지도 방식, 구름 2 = 정제된 MVS 점군. 덧붙임 1 e1_cc_m3c2 와 같은 구름 1·핵심점·법선·지름·길이·두 번째 계산.
같은 입력으로 세 번 실행(폴더 뒤붙이): ''(정밀도 지도, ProjDestIndex=1: 거리·검출 한계·유의·mean2·SigmaN), 'p'(정밀도 지도, ProjDestIndex=0: mean1), 's'(표준 방식 UsePrecisionMaps=false, ProjDestIndex=1: STD_cloud2·Npoints_cloud2).
151동은 정제 전 구름 2 로 'r'(정밀도 지도, 1) 도 돌려 MVS 점군 단독을 만듦(두 번째 계산은 'r' 출력으로 따로 고름, 폴더 _2r).
입력 PLY 는 /shm(호스트 /dev/shm)에 쓰고 store 에서 작은 파일만 /out/cc2/m3c2 로 옮김(asc 는 gzip). 기준 자료 읽지 않음.
사용: run2.sh g3_m3c2.py prep1|prep2|store <prior> [건물 ...] / collect [prior ...]"""
from g_common import *
import e1_cc_m3c2 as E1, e5_after_sor as E5, hashlib, shutil, gzip
import pandas as pd
RAW = JS != 'ga3'
def var_params(v, depth):
    p = E1.params(depth, 0 if v == 'p' else 1)
    return p.replace('UsePrecisionMaps=true', 'UsePrecisionMaps=false') if v == 's' else p
ARGS = '-SILENT -AUTO_SAVE ON -C_EXPORT_FMT ASC -ADD_HEADER -O cloud1.ply -O cloud2.ply -O core.ply -M3C2 params.txt'
def write_set(base, P1, X2, S2, core, nr, sh, depth, meta, variants):
    """base 폴더('' 실행)에 PLY 를 쓰고 다른 실행 폴더는 하드링크. 'r' 은 X2/S2 가 (정제 전) 다른 구름이라 따로 씀."""
    base.mkdir(parents=True, exist_ok=True); sig = SIGP[meta['prior']]
    E1.ply(base/'cloud1.ply', P1 - sh, S=np.full((len(P1), 3), sig)); E1.ply(base/'cloud2.ply', X2 - sh, S=S2); E1.ply(base/'core.ply', core - sh, N=nr)
    h = {f: hashlib.sha256((base/f).read_bytes()).hexdigest() for f in ('cloud1.ply', 'cloud2.ply', 'core.ply')}
    for v in variants:
        d = base.parent/(base.name + v); d.mkdir(exist_ok=True)
        for f in ('cloud1.ply', 'cloud2.ply', 'core.ply'):
            if d != base and not (d/f).exists(): os.link(base/f, d/f)
        (d/'params.txt').write_text(var_params(v, depth)); (d/'cc_args.txt').write_text(ARGS); dump(d/'prep.json', dict(meta, variant=v, ply_sha256=h, ply_bytes={f: (base/f).stat().st_size for f in h}))
C = cfg(); SIGP = {p: C['detection_limit']['sigma_prior_m'][p][0] for p in PRIORS}; H1 = E1.H1
def shm(prior): return SHM/'m3c2'/prior
def prep1(prior, bl):
    Dz = loadz(JD/f'detect_{prior}.npz', ['building', 'core', 'normal']); Bf = buildings('full'); T = Timer()
    for b in bl:
        m = np.flatnonzero(Dz['building'] == b)
        if not len(m): continue
        core = Dz['core'][m]; nr = Dz['normal'][m]; sh = np.round(core.mean(0)); lo = core.min(0) - 2; hi = core.max(0) + 2
        als = np.array(Bf[b]['als_shift_m'] if (prior == 'ALS' and b in Bf) else [0., 0., 0.], float)
        P1 = E1.prior_cloud(prior, b, lo, hi, None, als); X2, S2, K2 = E5.mvs_box_keys(lo, hi); keep = ~is_removed(K2)
        meta = dict(at=now(), prior=prior, building=b, calc=1, cores=int(len(m)), cloud1=int(len(P1)), cloud2=int(keep.sum()), cloud2_removed_by_sor=int((~keep).sum()), shift=sh.tolist(), rows=m.tolist(), als_shift=als.tolist(), half_length=H1)
        write_set(shm(prior)/f'{b}_1', P1, X2[keep], S2[keep], core, nr, sh, H1, meta, ['', 'p', 's'])
        if RAW: write_set(shm(prior)/f'{b}_1r', P1, X2, S2, core, nr, sh, H1, dict(meta, cloud2=int(len(X2)), raw=True), [''])
        print('PREP1', prior, b, len(m), len(P1), int(keep.sum()), round(T.s()), flush=True)
def read_asc(d):
    f = sorted(d.glob('cloud1_M3C2*.asc*'))
    if not f: return None
    A = pd.read_csv(f[-1], sep=' '); A.columns = [c.strip().lstrip('/') for c in A.columns]; pj = json.loads((d/'prep.json').read_text())
    assert len(A) == pj['cores'], ('출력 줄 수 다름', d)
    col = lambda pat: A.filter(regex=pat).iloc[:, 0].to_numpy(np.float64) if len(A.filter(regex=pat).columns) else np.full(len(A), np.nan)
    return dict(xyz=A[['X', 'Y', 'Z']].to_numpy(np.float64) + np.array(pj['shift']), dist=col('(?i)M3C2[ _]distance'), lod=col('(?i)uncertainty'), sig=col('(?i)significant'), n1=col('(?i)Npoints_cloud1'), n2=col('(?i)Npoints_cloud2'),
                s1=col('(?i)(SigmaN|STD)_cloud1'), s2=col('(?i)(SigmaN|STD)_cloud2'), pm=any(c.startswith('SigmaN') for c in A.columns), cols=list(A.columns), pj=pj)
def prep2(prior, bl):
    HMAX = json.loads((OUT/'hmax.json').read_text())['hmax_m']; Dz = loadz(JD/f'detect_{prior}.npz', ['core', 'normal', 'kind'])
    for b in bl:
        for suf, variants, raw in [('', ['', 'p', 's'], False)] + ([('r', [''], True)] if RAW else []):
            d1 = shm(prior)/f'{b}_1{suf}'
            if not d1.exists(): continue
            out = read_asc(d1); assert out is not None, d1; pj = out['pj']; rows = np.array(pj['rows']); sel = rows[(~np.isfinite(out['dist'])) & (Dz['kind'][rows] == 1)]
            if not len(sel): continue
            core = Dz['core'][sel]; nr = Dz['normal'][sel]; sh = np.array(pj['shift']); lo = core.min(0) - 1; hi = core.max(0) + 1
            X2, S2, K2 = E5.mvs_box_keys(lo, hi, zlim=False); keep = np.ones(len(K2), bool) if raw else ~is_removed(K2)
            P1 = E1.prior_cloud(prior, b, np.r_[lo[:2] - 1, core[:, 2].min() - HMAX - 1], np.r_[hi[:2] + 1, core[:, 2].max() + HMAX + 1], None, np.array(pj['als_shift']))
            meta = dict(at=now(), prior=prior, building=b, calc=2, cores=int(len(sel)), cloud1=int(len(P1)), cloud2=int(keep.sum()), cloud2_removed_by_sor=int((~keep).sum()), shift=sh.tolist(), rows=sel.tolist(), als_shift=pj['als_shift'], half_length=HMAX, raw=raw)
            write_set(shm(prior)/f'{b}_2{suf}', P1, X2[keep], S2[keep], core, nr, sh, HMAX, meta, variants); print('PREP2', prior, b, suf, len(sel), flush=True)
def store(prior, bl):
    for b in bl:
        for d in sorted(shm(prior).glob(f'{b}_*')):
            od = CC2/'m3c2'/prior/d.name; od.mkdir(parents=True, exist_ok=True)
            for x in ('params.txt', 'cc_args.txt', 'cmd.txt', 'cc.log', 'prep.json'):
                if (d/x).exists(): shutil.copy(d/x, od/x)
            for f in d.glob('cloud1_M3C2*.asc'):
                with open(f, 'rb') as i, gzip.open(od/(f.name + '.gz'), 'wb', compresslevel=6) as o: shutil.copyfileobj(i, o)
            shutil.rmtree(d)   # 임시 자리(/dev/shm)의 입력 PLY·출력: 작은 파일·출력은 위에서 옮김
def proj(r, core, nrm):
    v = r['xyz'] - core; t = np.einsum('ij,ij->i', v, nrm); return t, np.linalg.norm(v - t[:, None]*nrm, axis=1)
def collect(priors):
    rec = {}
    for prior in priors:
        Dz = loadz(JD/f'detect_{prior}.npz'); N = len(Dz['patch']); K = ['dist', 'lod', 'sig', 'n1', 'n2', 's1', 's2', 'mean1', 'mean2', 'std2', 'n2_std', 'dist_std', 'mean2_std', 'n1_c1', 'n2_c1']
        o = {k: np.full(N, np.nan) for k in K}; calc = np.zeros(N, np.int8); chk = dict(pm_on=True, std_off=True, perp_max=0., d21=[], dstd=[], n2eq=True)
        for d in sorted((CC2/'m3c2'/prior).glob('*_1')) + sorted((CC2/'m3c2'/prior).glob('*_2')):
            r = read_asc(d); rp = read_asc(d.parent/(d.name + 'p')); rs = read_asc(d.parent/(d.name + 's')); pj = r['pj']; rows = np.array(pj['rows']); core = Dz['core'][rows]; nrm = Dz['normal'][rows]
            chk['pm_on'] &= r['pm'] and rp['pm']; chk['std_off'] &= not rs['pm']
            m2, pe = proj(r, core, nrm); m1, pe1 = proj(rp, core, nrm); m2s, pe2 = proj(rs, core, nrm); chk['perp_max'] = max(chk['perp_max'], float(np.nanmax(np.r_[pe, pe1, pe2, 0])))
            assert np.allclose(np.nan_to_num(r['dist'], nan=-9), np.nan_to_num(rp['dist'], nan=-9), atol=1e-6), ('두 정밀도 지도 실행의 거리 다름', d)
            chk['n2eq'] &= bool(np.array_equal(np.nan_to_num(r['n2']), np.nan_to_num(rs['n2'])))
            mean2 = np.where(r['n2'] > 0, m2, np.nan); mean1 = np.where(rp['n1'] > 0, m1, np.nan); ok = np.isfinite(r['dist']) & np.isfinite(mean1) & np.isfinite(mean2)
            if ok.any(): chk['d21'].append(np.abs(mean2[ok] - mean1[ok] - r['dist'][ok]))
            okS = np.isfinite(r['dist']) & np.isfinite(rs['dist'])
            if okS.any(): chk['dstd'].append(np.abs(r['dist'][okS] - rs['dist'][okS]))
            if pj['calc'] == 1: o['n1_c1'][rows] = r['n1']; o['n2_c1'][rows] = r['n2']
            put_m = np.isfinite(r['dist']) if pj['calc'] == 2 else np.ones(len(rows), bool); put = rows[put_m]
            for k in ['dist', 'lod', 'sig', 'n1', 'n2', 's1', 's2']: o[k][put] = r[k][put_m]
            o['mean1'][put] = mean1[put_m]; o['mean2'][put] = mean2[put_m]; o['std2'][put] = rs['s2'][put_m]; o['n2_std'][put] = rs['n2'][put_m]; o['dist_std'][put] = rs['dist'][put_m]; o['mean2_std'][put] = np.where(rs['n2'] > 0, m2s, np.nan)[put_m]
            calc[put] = np.where(np.isfinite(r['dist'][put_m]), pj['calc'], 0)
            if pj['calc'] == 2:   # 두 번째 계산에서도 값이 없는 핵심점: 까닭은 두 번째 계산 원통의 점 수
                nv = ~np.isfinite(r['dist']); o['n1'][rows[nv]] = r['n1'][nv]; o['n2'][rows[nv]] = r['n2'][nv]
        noval = ~np.isfinite(o['dist']); n1 = np.nan_to_num(o['n1']); n2 = np.nan_to_num(o['n2'])
        reason = np.where(~noval, '', np.where((n1 == 0) & (n2 == 0), 'MVS 점 0개·사전 정보의 점 0개', np.where(n2 == 0, 'MVS 점 0개', np.where(n1 == 0, '사전 정보의 점 0개', '그 밖'))))
        det = np.where(noval, 2, np.where(o['sig'] > .5, 1, 0)).astype(np.int8); detf = np.where(noval, 2, np.where(np.abs(o['dist']) > 0.30, 1, 0)).astype(np.int8)
        sM = np.where(np.nan_to_num(o['n2_std']) >= 4, o['std2'], np.nan)   # 패치 정밀도 s_MVS: 4개 미만 없음
        savez(JC2/f'detect_{prior}.npz', **o, calc=calc, detect=det, detect_fixed=detf, noval_reason=reason, s_mvs=sM, patch=Dz['patch'], building=Dz['building'], kind=Dz['kind'], area=Dz['area'], core=Dz['core'], normal=Dz['normal'])
        lodf = 1.96*np.sqrt(o['s1']**2 + o['s2']**2); ok = np.isfinite(lodf) & np.isfinite(o['lod']); A = Dz['area']; cat = lambda x: np.concatenate(x) if x else np.zeros(1)
        rec[prior] = dict(precision_maps_on=chk['pm_on'], standard_run_pm_off=chk['std_off'], n2_same_pm_vs_standard=chk['n2eq'], projection_off_normal_max_m=chk['perp_max'], mean2_minus_mean1_minus_dist_abs_max=float(cat(chk['d21']).max()),
                          dist_pm_vs_standard_abs_max=float(cat(chk['dstd']).max()), lod_vs_formula_abs_max=float(np.max(np.abs(o['lod'][ok] - lodf[ok]))) if ok.any() else None, area={DET[j]: float(A[det == j].sum()) for j in range(3)},
                          area_fixed={DET[j]: float(A[detf == j].sum()) for j in range(3)}, no_value_reason_area={k: float(A[reason == k].sum()) for k in np.unique(reason) if k}, second_calc_values=int((calc == 2).sum()),
                          s_mvs_none_area_by_det={DET[j]: float(A[(det == j) & ~np.isfinite(sM)].sum()) for j in range(3)}, n2_std_lt4_area=float(A[(det < 2) & (np.nan_to_num(o['n2_std']) < 4)].sum()))
        print('COLLECT', prior, json.dumps(jsafe(rec[prior]), ensure_ascii=False), flush=True)
    old = json.loads((JC2/'detect_records.json').read_text()) if (JC2/'detect_records.json').exists() else {}; old.update(jsafe(rec)); dump(JC2/'detect_records.json', old)
    progress(f'덧붙임 2 2단계 CloudCompare M3C2 옮김: {json.dumps(jsafe(rec), ensure_ascii=False)[:700]}')
if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'collect': collect(sys.argv[2:] or PRIORS)
    else:
        B, _ = scope_buildings(); {'prep1': prep1, 'prep2': prep2, 'store': store}[a](sys.argv[2], sys.argv[3:] or sorted(B))
