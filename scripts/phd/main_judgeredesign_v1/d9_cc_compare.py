"""2.2 공개 구현 대조: CloudCompare 2.13.2 M3C2 플러그인(정밀도 지도 방식) 대 이 작업 구현, 건물 한 동(LoD2, 첫 계산 원통). 참값 읽지 않음.
cloud1 = 그 건물 LoD2 핵심점(sx=sy=sz=0.30 m), cloud2 = 건물 상자 ±2 m 안 MVS 점(sx·sy·sz = 정밀도 지도), 핵심점 = LoD2 핵심점과 법선. 명령줄에서는 핵심점 구름이 매개변수 읽기 뒤에 붙어 '핵심점 법선'(5)이 복원되지 않으므로, 같은 점인 구름 1에 법선을 넣고 '구름 1 법선'(1)을 쓴다.
이 스크립트는 입력 파일과 매개변수 파일만 쓴다(CloudCompare 는 별도 이미지에서 실행). 사용: run.sh d9_cc_compare.py prep <건물> | compare <건물>"""
from jd_common import *
import pandas as pd
import d3_stage1 as D3
C = cfg(); M = C['m3c2']; CD = OUT/'cc_compare'; CD.mkdir(parents=True, exist_ok=True)
def ply(path, X, N=None, S=None):
    """머리줄 있는 ASC 로 쓴다(이름은 옛 그대로). PLY 의 sx·sy·sz 는 화면 없는 모드에서 스칼라 칸으로 읽히지 않는다(2026-12-01 확인)."""
    cols = ['X', 'Y', 'Z'] + (['Nx', 'Ny', 'Nz'] if N is not None else []) + (['sx', 'sy', 'sz'] if S is not None else []); A = np.c_[tuple(a for a in (X, N, S) if a is not None)].astype(np.float64)
    np.savetxt(Path(str(path).replace('.ply', '.asc')), A, fmt='%.6f', header='//' + ' '.join(cols), comments='')
def prep(b):
    Dz = loadz(JD/'detect_LoD2.npz'); m = (Dz['building'] == b) & (Dz['calc'] == 1); core = Dz['core'][m]; nr = Dz['normal'][m]; lo = core.min(0) - 2; hi = core.max(0) + 2
    tiles = [t for t in D3.TILES if (lambda c: c[0] <= hi[0] and c[1] >= lo[0] and c[2] <= hi[1] and c[3] >= lo[1])(tile_core(t))]; Xs, Ss = [], []
    for t in tiles:
        X = np.load(WI/'points'/t/'mvs_a_xyz.npy', mmap_mode='r'); S = np.load(PMD/'points'/f'{t}.npy', mmap_mode='r')
        for s in range(0, len(X), 20_000_000):
            q = np.asarray(X[s:s+20_000_000], np.float64); k = ((q >= lo) & (q <= hi)).all(1)
            if k.any(): Xs.append(q[k]); Ss.append(np.asarray(S[s:s+20_000_000][k], np.float64))
    X = np.concatenate(Xs); S = np.concatenate(Ss); sh = np.round(core.mean(0))
    ply(CD/f'{b}_cloud1.ply', core - sh, N=nr, S=np.full((len(core), 3), C['detection_limit']['sigma_prior_m']['LoD2'][0])); ply(CD/f'{b}_cloud2.ply', X - sh, S=S); ply(CD/f'{b}_core.ply', core - sh, N=nr)
    (CD/f'{b}_params.txt').write_text('\n'.join(['[General]', 'M3C2VER=1', f"SearchScale={M['diameter_m'][0]}", f"SearchDepth={M['half_length_first_m'][0]}", 'NormalMode=1', 'NormalScale=1', 'UseMedian=false', 'UseSinglePass4Depth=true', 'PositiveSearchOnly=false',
                                                   'RegistrationErrorEnabled=false', 'RegistrationError=0', 'UseMinPoints4Stat=false', 'MinPoints4Stat=4', 'ExportStdDevInfo=true', 'ExportDensityAtProjScale=true', 'ExportOption=0', 'UseOriginalCloud=false',
                                                   'SubsampleEnabled=false', 'UsePrecisionMaps=true', 'PM1Scale=1', 'PM2Scale=1', 'MaxThreadCount=16']) + '\n')
    dump(CD/f'{b}_prep.json', dict(at=now(), building=b, cores=int(len(core)), mvs_points=int(len(X)), shift=sh.tolist(), patch=Dz['patch'][m].tolist()))
    print('PREP', b, len(core), len(X), flush=True)
def compare(b):
    Dz = loadz(JD/'detect_LoD2.npz'); m = (Dz['building'] == b) & (Dz['calc'] == 1); f = sorted(CD.glob(f'{b}_cloud1_M3C2*.asc')) or sorted(CD.glob(f'{b}_cloud1_M3C2*'))
    A = pd.read_csv(f[-1], sep=None, engine='python'); A.columns = [c.strip().lstrip('/') for c in A.columns]; dc = A.filter(regex='(?i)M3C2[ _]distance').iloc[:, 0].to_numpy(); Lc = A.filter(regex='(?i)uncertainty').iloc[:, 0].to_numpy()
    sg = A.filter(regex='(?i)significant').iloc[:, 0].to_numpy(); n2 = A['Npoints_cloud2'].to_numpy(); n1c = A['Npoints_cloud1'].to_numpy()
    d = Dz['dist'][m]; L = Dz['L'][m]; n = Dz['n'][m]; ok = np.isfinite(d) & np.isfinite(dc); okL = ok & np.isfinite(Lc)
    q = lambda x: np.percentile(np.abs(x), [50, 95, 100]) if len(x) else [np.nan]*3
    rows = []
    for lab, sel in [('모두', np.ones(len(d), bool)), ('구름 1 원통 안 점 1개', n1c == 1)]:
      okS, okLS = ok & sel, okL & sel
      rows += [dict(subset=lab, item='거리 절대 차, 이 작업 − CloudCompare (m)', n=int(okS.sum()), p50=q(d[okS] - dc[okS])[0], p95=q(d[okS] - dc[okS])[1], max=q(d[okS] - dc[okS])[2]),
            dict(subset=lab, item='검출 한계 절대 차, 이 작업 − CloudCompare (m)', n=int(okLS.sum()), p50=q(L[okLS] - Lc[okLS])[0], p95=q(L[okLS] - Lc[okLS])[1], max=q(L[okLS] - Lc[okLS])[2]),
            dict(subset=lab, item='유의성 판정 같음 (%)', n=int(okLS.sum()), p50=100*np.mean((np.abs(d[okLS]) > L[okLS]) == (sg[okLS] > .5)), p95=np.nan, max=np.nan),
            dict(subset=lab, item='원통 안 MVS 점 수 같음 (%)', n=int(sel.sum()), p50=100*np.mean(n[sel] == n2[sel]), p95=np.nan, max=np.nan),
            dict(subset=lab, item='이 작업만 값 있음 / CloudCompare 만 값 있음', n=int(sel.sum()), p50=int((np.isfinite(d) & ~np.isfinite(dc) & sel).sum()), p95=int((~np.isfinite(d) & np.isfinite(dc) & sel).sum()), max=np.nan)]
    pm = any(c.startswith('SigmaN') for c in A.columns)
    write('t0_cloudcompare_compare', pd.DataFrame(rows), f'CloudCompare 정밀도 지도 방식 켜짐 = {pm}(출력 열 {" ".join(A.columns)}). ' + ('' if pm else '명령줄에서 UsePrecisionMaps=true 를 주어도 켜지지 않아 표준 방식(거칠기·최소 점 수)으로 셈 → 검출 한계·유의성 줄은 비교 불가. 정밀도 지도 σ 식(무게중심에 가장 가까운 점의 σ 를 법선 방향으로 투영한 크기)과 검출 한계 식 1.96(√(σ1²+σ2²)+정합) 은 qM3C2Process.cpp 81~137·366~380 줄과 이 작업이 같음(코드 읽기). ') + f'2.2 공개 구현 대조({b}, LoD2 핵심점 {len(d):,}, 첫 계산). CloudCompare 2.13.2 qM3C2, 정밀도 지도 방식, 구름 1(= 핵심점) 법선. CloudCompare 는 최소 점 수 없이 셈(점 1개 이상) → 이 작업은 4개 미만이면 값 없음. CloudCompare 는 구름 1(LoD2 핵심점) 원통 안 이웃 핵심점까지 평균해 사전 정보 위치를 정함 → 이 작업의 정의(축과 면의 교점)와 같은 경우는 \'구름 1 원통 안 점 1개\' 줄', sub='가')
    print(rows, flush=True)
if __name__ == '__main__': {'prep': prep, 'compare': compare}[sys.argv[1]](sys.argv[2])
