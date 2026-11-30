"""2.2 공개 구현 대조: CloudCompare 2.13.2 M3C2 플러그인(정밀도 지도 방식) 대 이 작업 구현, 건물 한 동(LoD2, 첫 계산 원통). 참값 읽지 않음.
cloud1 = 그 건물 LoD2 핵심점(sx=sy=sz=0.30 m), cloud2 = 건물 상자 ±2 m 안 MVS 점(sx·sy·sz = 정밀도 지도), 핵심점 = LoD2 핵심점과 법선(핵심점 법선 사용).
이 스크립트는 입력 파일과 매개변수 파일만 쓴다(CloudCompare 는 별도 이미지에서 실행). 사용: run.sh d9_cc_compare.py prep <건물> | compare <건물>"""
from jd_common import *
import pandas as pd
import d3_stage1 as D3
C = cfg(); M = C['m3c2']; CD = OUT/'cc_compare'; CD.mkdir(parents=True, exist_ok=True)
def ply(path, X, N=None, S=None):
    cols = ['x', 'y', 'z'] + (['nx', 'ny', 'nz'] if N is not None else []) + (['sx', 'sy', 'sz'] if S is not None else []); A = np.c_[tuple(a for a in (X, N, S) if a is not None)].astype(np.float64)
    with open(path, 'wb') as f:
        f.write(('ply\nformat binary_little_endian 1.0\nelement vertex %d\n' % len(A) + ''.join(f'property double {c}\n' for c in cols) + 'end_header\n').encode()); f.write(np.ascontiguousarray(A, '<f8').tobytes())
def prep(b):
    Dz = loadz(JD/'detect_LoD2.npz'); m = (Dz['building'] == b) & (Dz['calc'] == 1); core = Dz['core'][m]; nr = Dz['normal'][m]; lo = core.min(0) - 2; hi = core.max(0) + 2
    tiles = [t for t in D3.TILES if (lambda c: c[0] <= hi[0] and c[1] >= lo[0] and c[2] <= hi[1] and c[3] >= lo[1])(tile_core(t))]; Xs, Ss = [], []
    for t in tiles:
        X = np.load(WI/'points'/t/'mvs_a_xyz.npy', mmap_mode='r'); S = np.load(PMD/'points'/f'{t}.npy', mmap_mode='r')
        for s in range(0, len(X), 20_000_000):
            q = np.asarray(X[s:s+20_000_000], np.float64); k = ((q >= lo) & (q <= hi)).all(1)
            if k.any(): Xs.append(q[k]); Ss.append(np.asarray(S[s:s+20_000_000][k], np.float64))
    X = np.concatenate(Xs); S = np.concatenate(Ss); sh = np.round(core.mean(0))
    ply(CD/f'{b}_cloud1.ply', core - sh, S=np.full((len(core), 3), C['detection_limit']['sigma_prior_m']['LoD2'][0])); ply(CD/f'{b}_cloud2.ply', X - sh, S=S); ply(CD/f'{b}_core.ply', core - sh, N=nr)
    (CD/f'{b}_params.txt').write_text('\n'.join(['[General]', f"SearchScale={M['diameter_m'][0]}", f"SearchDepth={M['half_length_first_m'][0]}", 'NormalMode=5', 'NormalScale=1', 'UseMedian=false', 'UseSinglePass4Depth=true', 'PositiveSearchOnly=false',
                                                   'RegistrationErrorEnabled=false', 'RegistrationError=0', 'UseMinPoints4Stat=false', 'MinPoints4Stat=4', 'ExportStdDevInfo=true', 'ExportDensityAtProjScale=true', 'ExportOption=0', 'UseOriginalCloud=false',
                                                   'SubsampleEnabled=false', 'UsePrecisionMaps=true', 'PM1Scale=1', 'PM2Scale=1', 'MaxThreadCount=16']) + '\n')
    dump(CD/f'{b}_prep.json', dict(at=now(), building=b, cores=int(len(core)), mvs_points=int(len(X)), shift=sh.tolist(), patch=Dz['patch'][m].tolist()))
    print('PREP', b, len(core), len(X), flush=True)
def compare(b):
    Dz = loadz(JD/'detect_LoD2.npz'); m = (Dz['building'] == b) & (Dz['calc'] == 1); f = sorted(CD.glob(f'{b}_cloud1_M3C2*.asc')) or sorted(CD.glob(f'{b}_cloud1_M3C2*'))
    A = pd.read_csv(f[-1], sep=None, engine='python'); A.columns = [c.strip().lstrip('/') for c in A.columns]; dc = A.filter(regex='(?i)M3C2 distance').iloc[:, 0].to_numpy(); Lc = A.filter(regex='(?i)uncertainty').iloc[:, 0].to_numpy()
    sg = A.filter(regex='(?i)significant').iloc[:, 0].to_numpy(); n2 = A.filter(regex='(?i)Npoints_cloud2').iloc[:, 0].to_numpy() if len(A.filter(regex='(?i)Npoints_cloud2').columns) else np.full(len(A), np.nan)
    d = Dz['dist'][m]; L = Dz['L'][m]; n = Dz['n'][m]; ok = np.isfinite(d) & np.isfinite(dc); okL = ok & np.isfinite(Lc)
    q = lambda x: np.percentile(np.abs(x), [50, 95, 100]) if len(x) else [np.nan]*3
    rows = [dict(item='거리 |이 작업 − CloudCompare| (m)', n=int(ok.sum()), p50=q(d[ok] - dc[ok])[0], p95=q(d[ok] - dc[ok])[1], max=q(d[ok] - dc[ok])[2]),
            dict(item='검출 한계 |이 작업 − CloudCompare| (m)', n=int(okL.sum()), p50=q(L[okL] - Lc[okL])[0], p95=q(L[okL] - Lc[okL])[1], max=q(L[okL] - Lc[okL])[2]),
            dict(item='유의성 판정 같음 (%)', n=int(okL.sum()), p50=100*np.mean((np.abs(d[okL]) > L[okL]) == (sg[okL] > .5)), p95=np.nan, max=np.nan),
            dict(item='원통 안 MVS 점 수 같음 (%)', n=int(np.isfinite(n2).sum()), p50=100*np.mean(n[np.isfinite(n2)] == n2[np.isfinite(n2)]) if np.isfinite(n2).any() else np.nan, p95=np.nan, max=np.nan),
            dict(item='이 작업만 값 있음 / CloudCompare 만 값 있음', n=int(len(d)), p50=int((np.isfinite(d) & ~np.isfinite(dc)).sum()), p95=int((~np.isfinite(d) & np.isfinite(dc)).sum()), max=np.nan)]
    write('t0_cloudcompare_compare', pd.DataFrame(rows), f'2.2 공개 구현 대조({b}, LoD2 핵심점 {len(d):,}, 첫 계산). CloudCompare 2.13.2 qM3C2, 정밀도 지도 방식, 핵심점 법선. CloudCompare 는 최소 점 수 없이 셈(점 1개 이상) → 이 작업은 4개 미만이면 값 없음', sub='가')
    print(rows, flush=True)
if __name__ == '__main__': {'prep': prep, 'compare': compare}[sys.argv[1]](sys.argv[2])
