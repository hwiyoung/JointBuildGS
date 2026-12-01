"""덧붙임 1 묶음 마 4절 평가 표 e1~e6, 3.4 대조 m0, 국소 표면 표. 채점 셈은 앞 발주문 6.2(묶음 나 d7·d8b 그대로), 읽는 폴더만 /out/jdcc.
'참값 분류'는 쓰지 않음. 판정이 맞았는지 채점하지 않음(탐지 결과는 묶기에만).
사용: run.sh e8_tables.py upper | tables"""
import jd_common as _J
_J.JD = _J.OUT/'jdcc'
from jd_common import *
import pandas as pd
from scipy.spatial import cKDTree
import d7_score as D7
import d8b_tables as D8B
import d8a_surfaces as D8A
import d13_ra as R
import d3_stage1 as D3
assert D7.ED == OUT/'jdcc'/'eval', D7.ED
SUB = '마'; TDm = TD/SUB; FDm = FG/SUB; TDm.mkdir(parents=True, exist_ok=True); FDm.mkdir(parents=True, exist_ok=True)
CONDS = ['MVS 점군 단독', '사전 정보 단독', '1단계', '1~2단계', '1~3단계', '고정 기준 판단']; DATA = D8B.DATA; DETS = R.DETS
C = cfg(); SIGP = {p: C['detection_limit']['sigma_prior_m'][p][0] for p in PRIORS}
def surf_frame(prior):
    """국소 표면(사전 정보 N + 사전 정보가 없음 표본) 한 줄씩: 탐지 결과·판정·불확실도·조건별 조각 거리."""
    Dz = loadz(OUT/'jd'/f'detect_{prior}.npz', ['patch', 'building', 'kind', 'area']); Dc = loadz(JD/f'detect_{prior}.npz'); V = loadz(JD/f'verdicts_{prior}.npz'); S = loadz(JD/f'new_{prior}.npz'); N = len(Dz['patch']); nw = len(S['xyz'])
    det = np.r_[np.array([DET[int(x)] for x in Dc['detect']]), np.full(nw, DET[3])]; detf = np.r_[np.array([DET[int(x)] for x in Dc['detect_fixed']]), np.full(nw, DET[3])]
    sMn = np.full(nw, np.nan)
    for ti in np.unique(S['tile']):
        m = np.flatnonzero(S['tile'] == ti); Sg = np.load(PMD/'points'/f'{D3.TILES[ti]}.npy', mmap_mode='r'); o = np.argsort(S['local'][m]); sMn[m[o]] = np.linalg.norm(S['normal'][m[o]]*np.asarray(Sg[S['local'][m][o]], np.float64), axis=1)
    sM = np.r_[V['sigma_mvs'], sMn]; sP = SIGP[prior]; v13 = np.r_[V['verdict|1~3단계'], np.full(nw, 1)]
    sig = np.where(det == DET[3], sM, np.where(v13 == 0, 1/np.sqrt(1/sM**2 + 1/sP**2), np.where(v13 == 1, sM, sP)))
    df = pd.DataFrame(dict(surface=np.r_[Dz['patch'], -1 - np.arange(nw)], building=np.r_[Dz['building'], S['building']], data=PN[prior], surface_kind=np.r_[[KN[int(k)] for k in Dz['kind']], [KN[int(k)] for k in S['kind']]],
                           source=np.r_[np.full(N, '사전 정보 국소 표면'), np.full(nw, '사전 정보가 없음')], area_m2=np.r_[Dz['area'], np.full(nw, 0.0625)], detection=det, detection_fixed=detf,
                           distance_m=np.r_[Dc['dist'], np.full(nw, np.nan)], L_m=np.r_[Dc['lod'], np.full(nw, np.nan)], sigma_mvs_m=sM, **{'target_sigma_m|1~3단계': sig}))
    for c in CONDS + (['상한'] if (JD/'pieces'/f'{prior}__상한.npz').exists() else []):
        ds, dn = D8A.piece_dist(prior, c, N, nw); has, _ = R.piece_flags(prior, c, N, nw); df[f'target_dist_m|{c}'] = np.r_[ds, dn]; df[f'target_present|{c}'] = has
        if f'verdict|{c}' in V: df[f'verdict|{c}'] = np.r_[[VERD.get(int(x), '') if x >= 0 else '' for x in V[f'verdict|{c}']], np.where(V[f'new_in|{c}'], 'MVS 점군', '')]
    df['mvs_dist_m'] = df['target_dist_m|MVS 점군 단독']; df['prior_dist_m'] = df['target_dist_m|사전 정보 단독']
    df['upper_dist_m'] = np.where(df.source == '사전 정보가 없음', df['target_dist_m|1~3단계'], np.fmin(df.mvs_dist_m, df.prior_dist_m)); return df
def upper():
    """상한(참고): 국소 표면마다 MVS 값·사전 정보 값 가운데 기준 자료에 더 가까운 쪽 조각(한쪽만 있으면 그쪽), 사전 정보가 없음은 1~3단계 조각."""
    for prior in PRIORS:
        Dz = loadz(OUT/'jd'/f'detect_{prior}.npz', ['patch']); S = loadz(JD/f'new_{prior}.npz', ['xyz']); N = len(Dz['patch']); nw = len(S['xyz'])
        dm, _ = D8A.piece_dist(prior, 'MVS 점군 단독', N, nw); dp, _ = D8A.piece_dist(prior, '사전 정보 단독', N, nw)
        PM = loadz(JD/'pieces'/f'{prior}__MVS 점군 단독.npz'); PP = loadz(JD/'pieces'/f'{prior}__사전 정보 단독.npz'); P3 = loadz(JD/'pieces'/f'{prior}__1~3단계.npz')
        useM = np.isfinite(dm) & ~(dp <= dm); useP = ~useM
        sm = PM['surf']; sp = PP['surf']; km = (sm >= 0) & useM[np.maximum(sm, 0)]; kp = (sp >= 0) & useP[np.maximum(sp, 0)]; kn = P3['surf'] < 0
        out = {k: np.concatenate([PM[k][km], PP[k][kp], P3[k][kn]]) for k in PM}; savez(JD/'pieces'/f'{prior}__상한.npz', **out); print('UPPER', prior, int(km.sum()), int(kp.sum()), int(kn.sum()), flush=True)
def acc_comp(z, taus):
    th = loadz(D7.PREV/'eval_v6'/'thin_10.npz', ['kind', 'keep_0050']); mA = z['t_obs05'] & (z['t_case'] != 5); d = np.nan_to_num(z['t_dist'].astype(np.float64), nan=np.inf); gd = np.nan_to_num(z['g_dist'].astype(np.float64), nan=np.inf); out = {}
    for k in (1, 2):
        mk = mA & np.isfinite(d) & (z['t_kind'] == k); gk = th['keep_0050'] & (z['g_kind'] == k); dd = d[mk]
        for tau in taus:
            P = 100*(dd <= tau).mean() if mk.any() else np.nan; Rr = 100*(gd[gk] <= tau).mean() if gk.any() else np.nan
            out[(k, round(tau, 2))] = dict(accuracy_pct=P, completeness_pct=Rr, F_pct=2*P*Rr/(P + Rr) if np.isfinite(P) and np.isfinite(Rr) and P + Rr > 0 else np.nan, scored_target_area_m2=mk.sum()/400)
        out[(k, 'd')] = dict(area_m2=mk.sum()/400, d_mean_m=dd.mean() if len(dd) else np.nan, d_median_m=np.median(dd) if len(dd) else np.nan, d_sd_m=dd.std() if len(dd) else np.nan, d_max_m=dd.max() if len(dd) else np.nan)
    return out
def tables():
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
    fm.fontManager.addfont('/fonts/NotoSansCJK-Regular.ttc'); plt.rcParams['font.family'] = fm.FontProperties(fname='/fonts/NotoSansCJK-Regular.ttc').get_name(); plt.rcParams['font.size'] = 7
    TAU2 = [round(0.05*i, 2) for i in range(1, 21)]; allc = CONDS + ['예전 판단', '상한']; M = {}
    for prior in PRIORS:
        for c in CONDS + ['상한']: M[(prior, c)] = acc_comp(loadz(D7.ED/f'{prior}__{c}.npz'), TAU2)
        M[(prior, '예전 판단')] = acc_comp(D8B.prev_eval(prior, '설정 1 판단'), TAU2)
    e1, e2, e3 = [], [], []
    for prior, k, dn in DATA:
        for c in allc:
            o = M[(prior, c)]
            for tau in (0.15, 0.30): e1.append(dict(data=dn, condition=c, tau_m=tau, **o[(k, tau)]))
            for tau in TAU2: e2.append(dict(data=dn, condition=c, tau_m=tau, accuracy_pct=o[(k, tau)]['accuracy_pct'], completeness_pct=o[(k, tau)]['completeness_pct']))
            e3.append(dict(data=dn, condition=c, **o[(k, 'd')]))
    nb = "예전 판단 = 앞 작업 저장 채점(설정 1 판단, 다시 계산 없음). 상한 = 기준 자료로 고른 참고 줄(판단 방법 아님)"
    write('e1_accuracy', pd.DataFrame(e1), f'e1: 조건 x 자료, 정확성(규칙 B-점)·완전성(5 cm 솎은 기준 자료 건물 점)·F (%). {nb}', sub=SUB)
    E2 = pd.DataFrame(e2); write('e2_tolerance_curve', E2, f'e2: 허용 오차 0.05~1.00 m 정확성·완전성 (%). {nb}', sub=SUB)
    write('e3_distance', pd.DataFrame(e3), f'e3: 깊이 목표의 거리(채점 정확성 거리, 잴 수 있는 목표 점, 한 점 1/400 m²), 큰 값 빼지 않음. {nb}', sub=SUB)
    for dn, g in E2.groupby('data', sort=False):
        fig, axs = plt.subplots(1, 2, figsize=(9, 3.2)); meta = {}
        for ax, q in zip(axs, ['accuracy_pct', 'completeness_pct']):
            for c, gg in g.groupby('condition', sort=False):
                ax.plot(gg.tau_m, gg[q], '-', lw=1.6 if c == '1~3단계' else .9, alpha=.45 if c == '상한' else 1, label=c)
            for t in (0.15, 0.30): ax.axvline(t, ls=':', c='k', lw=.6)
            ax.set_xlabel('허용 오차 (m)'); ax.set_ylabel({'accuracy_pct': '정확성 (%)', 'completeness_pct': '완전성 (%)'}[q]); ax.set_ylim(0, 100)
        axs[1].legend(fontsize=5); fig.suptitle(dn); fig.tight_layout(); fn = f'e2_{dn.replace(" ", "_")}'; fig.savefig(FDm/f'{fn}.png', dpi=200); plt.close(fig); dump(FDm/f'{fn}.json', dict(at=now(), source='tables/마/e2_tolerance_curve.csv', data=dn))
    # 국소 표면 표·e4~e6
    SO = OUT/'surfaces'/SUB; SO.mkdir(parents=True, exist_ok=True); FR = {}
    for prior in PRIORS:
        df = surf_frame(prior); FR[prior] = df; df.to_csv(SO/f'surfaces_{prior}.csv.gz', index=False, float_format='%.6g')
        light = df[['surface', 'building', 'data', 'surface_kind', 'detection', 'verdict|1~3단계', 'distance_m', 'L_m', 'sigma_mvs_m', 'target_sigma_m|1~3단계', 'target_dist_m|1~3단계', 'mvs_dist_m', 'prior_dist_m', 'area_m2']]
        light.to_csv(SO/f'surfaces_{prior}_light.csv.gz', index=False, float_format='%.5g')
    loader = lambda prior: (lambda df: pd.DataFrame(dict(data=[f'{df.data.iloc[0]} {k}' for k in df.surface_kind], building=df.building, det=df.detection, A=df.area_m2, sig=df['target_sigma_m|1~3단계'], d=df['target_dist_m|1~3단계'], up=df.upper_dist_m, has=df['target_present|1~3단계'])))(FR[prior])
    R.r7(tag='e5', loader=loader, sub=SUB, title='묶음 마 1~3단계'); R.r6(tag='e6', loader=loader, sub=SUB, title='묶음 마 1~3단계')
    # e4: 2·3단계가 지운 넓이(사전 정보가 없음 표본, 한 점 0.0625 m²)와 그 가운데 기준 자료 0.15 m 안
    SB, B = D7.sites_of_scope(); e4 = []
    for prior in PRIORS:
        S = loadz(JD/f'new_{prior}.npz'); near = np.zeros(len(S['xyz']), bool)
        for s, blds in SB.items():
            j = np.flatnonzero(np.isin(S['building'], blds))
            if not len(j): continue
            tiles = sorted({t for b in blds for t in B[b]['tiles']}); G = np.concatenate([np.load(WI/'points'/t/'gt_xyz.npy') for t in tiles]).astype(np.float64); d, _ = cKDTree(G).query(S['xyz'][j], distance_upper_bound=.15, workers=24); near[j] = np.isfinite(d); del G
        Dc = loadz(JD/f'detect_{prior}.npz'); A = loadz(JD/f'aftersor_{prior}.npz'); Dz = loadz(OUT/'jd'/f'detect_{prior}.npz', ['area', 'kind']); miss = (Dc['detect'] == 1) & ~np.isfinite(A['mean2_sor'])
        for kv, kn in [(1, '지붕'), (2, '벽')]:
            km = S['kind'] == kv; g2 = km & S['ground']; g3 = km & ~S['ground'] & S['sor_removed']
            e4.append(dict(data=f'{PN[prior]} {kn}', stage='2단계(CSF 지면, 사전 정보가 없음 점)', removed_area_m2=0.0625*g2.sum(), within_015_area_m2=0.0625*(g2 & near).sum()))
            e4.append(dict(data=f'{PN[prior]} {kn}', stage='3단계(SOR, 사전 정보가 없음 점)', removed_area_m2=0.0625*g3.sum(), within_015_area_m2=0.0625*(g3 & near).sum()))
            e4.append(dict(data=f'{PN[prior]} {kn}', stage='3단계 뒤 MVS 값 없음(유의한 변화 있음 국소 표면)', removed_area_m2=float(Dz['area'][miss & (Dz['kind'] == kv)].sum()), within_015_area_m2=np.nan))
    write('e4_removed', pd.DataFrame(e4), 'e4: 2·3단계가 지운 넓이(사전 정보가 없음 표본점, 한 점 0.0625 m²)와 그 가운데 3차원 0.15 m 안에 기준 자료 점이 있던 넓이. 마지막 줄 = SOR 뒤 원통에 MVS 점이 없어 목표가 없어진 국소 표면 넓이', sub=SUB)
    progress('덧붙임 1 묶음 마 표 e1~e6 끝')
def m0():
    rows = []
    for prior in PRIORS:
        Dn = loadz(OUT/'jd'/f'detect_{prior}.npz', ['dist', 'L', 'detect', 'area', 'kind']); Dc = loadz(JD/f'detect_{prior}.npz'); A = Dn['area']
        ok = np.isfinite(Dn['dist']) & np.isfinite(Dc['dist']); okL = np.isfinite(Dn['L']) & np.isfinite(Dc['lod']); q = lambda x: np.percentile(np.abs(x), [50, 95, 100]) if len(x) else [np.nan]*3
        a, b_, c_ = q(Dc['dist'][ok] - Dn['dist'][ok]); rows.append(dict(data=PN[prior], item='거리 절대 차, CloudCompare − 직접 구현 (m)', n=int(ok.sum()), p50=a, p95=b_, max=c_))
        a, b_, c_ = q(Dc['lod'][okL] - Dn['L'][okL]); rows.append(dict(data=PN[prior], item='검출 한계 절대 차 (m)', n=int(okL.sum()), p50=a, p95=b_, max=c_))
        rows.append(dict(data=PN[prior], item='탐지 결과 같은 넓이 (%)', n=int(len(A)), p50=100*A[Dn['detect'] == Dc['detect']].sum()/A.sum()))
        for j in range(3): rows.append(dict(data=PN[prior], item=f'넓이 m²: {DET[j]} (직접 구현 / CloudCompare)', n=int(len(A)), p50=float(A[Dn['detect'] == j].sum()), p95=float(A[Dc['detect'] == j].sum())))
    def tk(t, l): return t.astype(np.int64)*(1 << 32) + l.astype(np.int64)
    same = [];
    for f in sorted((JD/'sor').glob('DEBY*.npz')):
        if f.name.endswith('_input.npz'): continue
        b = f.stem; zc = loadz(f); zn = loadz(OUT/'jd'/'stage3_points'/f'{b}.npz', ['tile', 'local', 'removed']); kc = tk(zc['tile'], zc['local']); kn = tk(zn['tile'], zn['local'])
        com, ic, in_ = np.intersect1d(kc, kn, return_indices=True); rc = zc['removed'][ic]; rn = zn['removed'][in_]; inter = (rc & rn).sum(); uni = (rc | rn).sum()
        same.append(dict(data='건물 ' + b, item='3단계 제거: 같은 표시 비율 % / 제거 점 자카드 %', n=int(len(com)), p50=100*(rc == rn).mean(), p95=100*inter/max(uni, 1), max=np.nan, removed_cc=int(rc.sum()), removed_own=int(rn.sum())))
    write('m0_cc_vs_own', pd.DataFrame(rows + same), 'm0: 묶음 나(직접 구현) 대 묶음 마(CloudCompare), 같은 10동. 1단계는 첫·두 번째 계산을 합친 값. 3단계는 건물마다 두 작업 모두에 있는 점에서 비교(마는 2단계 제거 점이 입력에서 빠짐)', sub=SUB)
if __name__ == '__main__':
    for a in sys.argv[1:]: {'upper': upper, 'tables': tables, 'm0': m0}[a]()
