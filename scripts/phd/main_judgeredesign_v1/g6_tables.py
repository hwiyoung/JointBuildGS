"""덧붙임 2 5절 표 f0~f9, 5.4 둘째 확인, 국소 표면 표. 채점 셈은 앞 발주문 6.2(묶음 나·마와 같은 d7 코드). '참값 분류' 쓰지 않음. 해석 없음.
기준 자료는 채점 거리·상한·f4 의 '0.15 m 안' 에만. 사용: run2.sh g6_tables.py [f0 f1 f4 f6 f78 surf]"""
from g_common import *
import pandas as pd
from scipy.spatial import cKDTree
import g5_score as G5
D7 = G5.D7; D8A = G5.D8A
import d8b_tables as D8B
import d13_ra as R
import d3_stage1 as D3
TDs = TD/SUB2; FDs = FG/SUB2; TDs.mkdir(parents=True, exist_ok=True); FDs.mkdir(parents=True, exist_ok=True)
C = cfg(); SIGP = {p: C['detection_limit']['sigma_prior_m'][p][0] for p in PRIORS}; DATA = D8B.DATA; DETS = R.DETS
OLD = OUT/'jdcc'   # 묶음 마(덧붙임 1) 결과(읽기만)
CONDS = ['MVS 점군 단독', 'MVS 점군 단독 + 이상치 제거', '사전 정보 단독', '새 판단', '새 판단, 정밀도 지도로 가중', '고정 기준 판단', '예전 판단', '상한']
def ev(prior, c):
    if c == '예전 판단': return D8B.prev_eval(prior, '설정 1 판단')
    f = (OLD if (JS == 'ga3' and c in ('MVS 점군 단독', '사전 정보 단독')) else JC2)/'eval'/f'{prior}__{c}.npz'; return loadz(f)
def thin(): return loadz(D7.PREV/'eval_v6'/'thin_10.npz', ['kind', 'keep_0050', 'site'])
def acc_comp(z, taus, tmask=None, gmask=None):
    th = thin(); mA = z['t_obs05'] & (z['t_case'] != 5); d = np.nan_to_num(z['t_dist'].astype(np.float64), nan=np.inf); gd = np.nan_to_num(z['g_dist'].astype(np.float64), nan=np.inf); keep = th['keep_0050'].copy(); out = {}
    if tmask is not None: mA = mA & tmask; keep = keep & gmask
    for k in (1, 2):
        mk = mA & np.isfinite(d) & (z['t_kind'] == k); gk = keep & (z['g_kind'] == k); dd = d[mk]
        for tau in taus:
            P = 100*(dd <= tau).mean() if mk.any() else np.nan; Rr = 100*(gd[gk] <= tau).mean() if gk.any() else np.nan
            out[(k, round(tau, 2))] = dict(accuracy_pct=P, completeness_pct=Rr, F_pct=2*P*Rr/(P + Rr) if np.isfinite(P) and np.isfinite(Rr) and P + Rr > 0 else np.nan, scored_target_area_m2=mk.sum()/400)
        out[(k, 'd')] = dict(area_m2=mk.sum()/400, d_mean_m=dd.mean() if len(dd) else np.nan, d_median_m=np.median(dd) if len(dd) else np.nan, d_sd_m=dd.std() if len(dd) else np.nan, d_max_m=dd.max() if len(dd) else np.nan)
    return out
TAU2 = [round(0.05*i, 2) for i in range(1, 21)]
def f1():
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
    fm.fontManager.addfont('/fonts/NotoSansCJK-Regular.ttc'); plt.rcParams['font.family'] = fm.FontProperties(fname='/fonts/NotoSansCJK-Regular.ttc').get_name(); plt.rcParams['font.size'] = 7
    scopes = [('전체', None)]
    if JS != 'ga3':
        B10 = set(buildings('ga3')); scopes += [('10동', B10), ('나머지', 'rest')]
    f1r, f2r, f3r = [], [], []
    for prior in PRIORS:
        for c in CONDS:
            z = ev(prior, c)
            for sn, sb in scopes:
                tm = gm = None
                if sb is not None:
                    pcs = loadz((OLD if (JS == 'ga3' and c in ('MVS 점군 단독', '사전 정보 단독')) else JC2)/'pieces'/f'{prior}__{c}.npz', ['building']) if c != '예전 판단' else None
                    B10 = scopes[1][1]; site10 = {s for s in np.unique(thin()['site']) if s in set(D7.sites_of_scope()[0]) and any(b in B10 for b in D7.sites_of_scope()[0][s])}
                    in10 = np.isin(z['t_site'].astype(str), list(site10)); g10 = np.isin(z['g_site'].astype(str), list(site10)); tm, gm = (in10, g10) if sb != 'rest' else (~in10, ~g10)
                o = acc_comp(z, TAU2, tm, gm)
                for k, kn in [(1, '지붕'), (2, '벽')]:
                    dn = f'{PN[prior]} {kn}'
                    for tau in (0.15, 0.30): f1r.append(dict(scope=sn, data=dn, condition=c, tau_m=tau, **o[(k, tau)]))
                    if sn == '전체':
                        for tau in TAU2: f2r.append(dict(data=dn, condition=c, tau_m=tau, accuracy_pct=o[(k, tau)]['accuracy_pct'], completeness_pct=o[(k, tau)]['completeness_pct']))
                        f3r.append(dict(data=dn, condition=c, **o[(k, 'd')]))
            print('F1', prior, c, flush=True)
    nb = "MVS 점군 단독·사전 정보 단독 = 덧붙임 1(묶음 마) 채점 파일. 예전 판단 = 앞 작업 저장 채점(설정 1 판단). 상한 = 기준 자료로 고른 참고 줄(판단 방법 아님)"
    F1 = pd.DataFrame(f1r)
    if JS == 'ga3': F1 = F1.drop(columns='scope')
    write('f1_accuracy', F1, f'f1: 조건 x 자료, 정확성(규칙 B-점)·완전성(5 cm 솎은 기준 자료 건물 점)·F (%). {nb}', sub=SUB2)
    E2 = pd.DataFrame(f2r); write('f2_tolerance_curve', E2, f'f2: 허용 오차 0.05~1.00 m 정확성·완전성 (%). {nb}', sub=SUB2)
    write('f3_distance', pd.DataFrame(f3r), f'f3: 깊이 목표의 거리(채점 정확성 거리, 잴 수 있는 목표 점, 한 점 1/400 m²), 큰 값 빼지 않음. {nb}', sub=SUB2)
    for dn, g in E2.groupby('data', sort=False):
        fig, axs = plt.subplots(1, 2, figsize=(9, 3.2))
        for ax, q in zip(axs, ['accuracy_pct', 'completeness_pct']):
            for c, gg in g.groupby('condition', sort=False): ax.plot(gg.tau_m, gg[q], '-', lw=1.6 if c == '새 판단' else .9, alpha=.45 if c == '상한' else 1, label=c)
            for t in (0.15, 0.30): ax.axvline(t, ls=':', c='k', lw=.6)
            ax.set_xlabel('허용 오차 (m)'); ax.set_ylabel({'accuracy_pct': '정확성 (%)', 'completeness_pct': '완전성 (%)'}[q]); ax.set_ylim(0, 100)
        axs[1].legend(fontsize=5); fig.suptitle(dn); fig.tight_layout(); fn = f'f2_{dn.replace(" ", "_")}'; fig.savefig(FDs/f'{fn}.png', dpi=200); plt.close(fig); dump(FDs/f'{fn}.json', dict(at=now(), source=f'tables/{SUB2}/f2_tolerance_curve.csv', data=dn))
    progress(f'덧붙임 2 묶음 {SUB2} f1~f3 끝')
# ---------------- 국소 표면 표
def surf_frame(prior):
    Dz = loadz(JD/f'detect_{prior}.npz', ['patch', 'building', 'kind', 'area', 'normal']); Dc = loadz(JC2/f'detect_{prior}.npz'); V = loadz(JC2/f'verdicts_{prior}.npz'); S = loadz(JC2/f'new_{prior}.npz', ['xyz', 'normal', 'tile', 'local', 'kind', 'building'])
    N = len(Dz['patch']); nw = len(S['xyz']); sP = SIGP[prior]
    sMn = np.full(nw, np.nan)
    for ti in np.unique(S['tile']):
        m = np.flatnonzero(S['tile'] == ti); Sg = np.load(PMD/'points'/f'{D3.TILES[ti]}.npy', mmap_mode='r'); o = np.argsort(S['local'][m]); sMn[m[o]] = np.linalg.norm(S['normal'][m[o]]*np.asarray(Sg[S['local'][m][o]], np.float64), axis=1)
    det = np.array([DET[int(x)] for x in Dc['detect']]); s = Dc['s_mvs']
    sig = np.where(Dc['detect'] == 0, np.where(np.isfinite(s), 1/np.sqrt(1/s**2 + 1/sP**2), sP), np.where(Dc['detect'] == 1, s, sP))
    uM = loadz(inp('patches', prior=prior), ['u_M'])['u_M'][Dz['patch']] if 'u_M' in np.load(inp('patches', prior=prior)).files else np.full(N, np.nan)
    nanw = np.full(nw, np.nan); emp = np.full(nw, '')
    df = pd.DataFrame(dict(surface=np.r_[Dz['patch'], -1 - np.arange(nw)], building=np.r_[Dz['building'], S['building']], data=PN[prior], surface_kind=np.r_[[KN[int(k)] for k in Dz['kind']], [KN[int(k)] for k in S['kind']]],
                           source=np.r_[np.full(N, '사전 정보 국소 표면'), np.full(nw, '사전 정보가 없음')], area_m2=np.r_[Dz['area'], np.full(nw, 0.0625)],
                           detection=np.r_[det, np.full(nw, DET[3])], detection_fixed=np.r_[[DET[int(x)] for x in Dc['detect_fixed']], np.full(nw, DET[3])], no_value_reason=np.r_[Dc['noval_reason'], emp],
                           distance_m=np.r_[Dc['dist'], nanw], L_m=np.r_[Dc['lod'], nanw], prior_value_m=np.r_[np.nan_to_num(Dc['mean1']), nanw], mvs_value_m=np.r_[Dc['mean2'], nanw],
                           **{'sigma_prior_m': np.r_[np.full(N, sP), nanw], 's_mvs_m': np.r_[s, nanw], 'sigma_pm_mvs_m': np.r_[Dc['s2'], nanw], 'sigma_pm_new_m': np.r_[np.full(N, np.nan), sMn],
                              'mvs_points_in_cylinder': np.r_[Dc['n2_std'], nanw], 'prior_points_in_cylinder': np.r_[Dc['n1'], nanw], 'u_M_m': np.r_[uM, nanw], 'mvs_weight|새 판단': np.r_[V['mvs_weight|새 판단'], nanw],
                              'target_value_m|새 판단': np.r_[V['offset|새 판단'], nanw], 'target_sigma_m|새 판단': np.r_[sig, sMn]}))
    for c in ['MVS 점군 단독 + 이상치 제거', '새 판단', '새 판단, 정밀도 지도로 가중', '고정 기준 판단', '사전 정보 값', '상한']:
        ds, dn = D8A.piece_dist(prior, c, N, nw); df[f'target_dist_m|{c}'] = np.r_[ds, dn]; df[f'target_present|{c}'] = flags(prior, c, N, nw)
    for c in ['MVS 점군 단독', '사전 정보 단독']:   # 10동: 덧붙임 1 파일(사전 정보가 없음 표본 차례가 달라 사전 정보 국소 표면 줄만)
        if JS == 'ga3':
            z = loadz(OLD/'eval'/f'{prior}__{c}.npz', ['t_dist', 't_piece']); pc = loadz(OLD/'pieces'/f'{prior}__{c}.npz', ['surf']); ds = surf_med(z, pc['surf'], N); df[f'target_dist_m|{c}'] = np.r_[ds, nanw]
        else: ds, dn = D8A.piece_dist(prior, c, N, nw); df[f'target_dist_m|{c}'] = np.r_[ds, dn]
    df['prior_value_dist_m'] = df['target_dist_m|사전 정보 값']; df['mvs_value_dist_m'] = df['target_dist_m|MVS 점군 단독 + 이상치 제거']
    df['upper_dist_m'] = np.where(df.source == '사전 정보가 없음', df['target_dist_m|새 판단'], np.fmin(df.mvs_value_dist_m, df.prior_value_dist_m)); return df
def surf_med(z, surf, N):
    d = z['t_dist'].astype(np.float64); pi = z['t_piece']; o = np.argsort(pi, kind='stable'); pi = pi[o]; d = d[o]; u, st = np.unique(pi, return_index=True); med = np.full(len(surf), np.nan)
    for a, b, p in zip(st, np.r_[st[1:], len(pi)], u):
        x = d[a:b]; x = x[np.isfinite(x)]
        if len(x): med[p] = np.median(x)
    ds = np.full(N, np.nan); m0 = surf >= 0; ds[surf[m0]] = med[m0]; return ds
def flags(prior, c, N, nw):
    pc = loadz(JC2/'pieces'/f'{prior}__{c}.npz', ['surf']); has = np.zeros(N + nw, bool); s = pc['surf']; has[np.where(s >= 0, s, N + (-1 - s))] = True; return has
LIGHT = ['surface', 'building', 'data', 'surface_kind', 'source', 'area_m2', 'detection', 'no_value_reason', 'distance_m', 'L_m', 'prior_value_m', 'mvs_value_m', 'sigma_prior_m', 's_mvs_m', 'sigma_pm_mvs_m', 'sigma_pm_new_m',
         'mvs_points_in_cylinder', 'mvs_weight|새 판단', 'target_value_m|새 판단', 'target_sigma_m|새 판단', 'target_dist_m|새 판단', 'prior_value_dist_m', 'mvs_value_dist_m']
def surf():
    SO = OUT/'surfaces'/SUB2; SO.mkdir(parents=True, exist_ok=True)
    for prior in PRIORS:
        df = surf_frame(prior); df.to_csv(SO/f'surfaces_{prior}.csv.gz', index=False, float_format='%.6g'); df[LIGHT].to_csv(SO/f'surfaces_{prior}_light.csv.gz', index=False, float_format='%.5g'); print('SURF', prior, len(df), flush=True)
def FR(prior): return pd.read_csv(OUT/'surfaces'/SUB2/f'surfaces_{prior}.csv.gz', low_memory=False)
# ---------------- f5·f6 새 판단 목표
def loader(prior, F={}):
    if prior not in F: F[prior] = FR(prior)
    df = F[prior]; return pd.DataFrame(dict(data=[f'{df.data.iloc[0]} {k}' for k in df.surface_kind], building=df.building, det=df.detection, A=df.area_m2, sig=df['target_sigma_m|새 판단'], d=df['target_dist_m|새 판단'], up=df.upper_dist_m, has=df['target_present|새 판단']))
def calib5(T):
    T = T[np.isfinite(T.d) & np.isfinite(T.sig)].sort_values('sig', kind='stable'); a = T.A.to_numpy(); out = []
    if not len(T): return out
    if a.sum() < 100: bins = [np.arange(len(T))]
    else: c = np.cumsum(a)/a.sum(); b = np.minimum((c*5 - 1e-12).astype(int), 4); bins = [np.flatnonzero(b == i) for i in range(5)]
    for i, ix in enumerate(bins):
        t = T.iloc[ix]; w = t.A.to_numpy(); s = t.sig.to_numpy(); d = t.d.to_numpy()
        if not len(t): continue
        out.append(dict(bin=i + 1, area_m2=w.sum(), value_min=s.min(), value_max=s.max(), RMV=np.sqrt((w*s**2).sum()/w.sum()), RMSE=np.sqrt((w*d**2).sum()/w.sum()), d_mean_m=(w*d).sum()/w.sum(), d_median_m=R.wq(d, w, .5), over_015_pct=100*w[d > .15].sum()/w.sum()))
    return out
def f56():
    R.r7(tag='f5', loader=loader, sub=SUB2, title=f'묶음 {SUB2} 새 판단'); R.r6(tag='f6_target', loader=loader, sub=SUB2, title=f'묶음 {SUB2} 새 판단 깊이 목표와 4절 불확실도')
    rows = []
    for prior in PRIORS:
        df = FR(prior); p = (df.source == '사전 정보 국소 표면') & df.detection.isin(DETS[:2])
        for cn, col in [('정밀도 지도 σ_MVS', 'sigma_pm_mvs_m'), ('원통 안 표준편차 s_MVS', 's_mvs_m'), ('예전 작업 고리 불확실도 u_M', 'u_M_m')]:
            for kn in ['지붕', '벽']:
                for grp, gm in [('두 결과 합', p), (DETS[0], p & (df.detection == DETS[0])), (DETS[1], p & (df.detection == DETS[1]))]:
                    m = gm & (df.surface_kind == kn); T = pd.DataFrame(dict(sig=df[col][m], d=df.mvs_value_dist_m[m], A=df.area_m2[m])); out = calib5(T); nv = T.A[~np.isfinite(T.sig)].sum()
                    for r in out: rows.append(dict(candidate=cn, data=f'{PN[prior]} {kn}', group=grp, **r))
                    rows.append(dict(candidate=cn, data=f'{PN[prior]} {kn}', group=grp, bin='ENCE', area_m2=sum(r['area_m2'] for r in out), ENCE=np.mean([abs(r['RMV'] - r['RMSE'])/r['RMV'] for r in out if r['RMV'] > 0]) if out else np.nan, no_value_area_m2=nv))
    write('f6_candidates', pd.DataFrame(rows), "f6: MVS 쪽 정밀도 후보 셋(정밀도 지도 σ_MVS = SigmaN_cloud2, 원통 안 표준편차 s_MVS = 표준 방식 STD_cloud2·점 4개 미만 없음, 예전 고리 불확실도 u_M = 입력 패치 파일 열)마다 '유의한 변화 없음'·'있음' 국소 표면의 MVS 값(정제된 MVS 점군 mean2) 거리를 후보 값 오름차순 넓이 같은 다섯 구간으로. RMV = √(넓이 가중 평균 값²), RMSE = √(넓이 가중 평균 거리²), ENCE = 구간 |RMV − RMSE|/RMV 평균. no_value_area = 후보 값 없음 넓이", sub=SUB2)
    progress(f'덧붙임 2 묶음 {SUB2} f5·f6 끝')
# ---------------- f7·f8·f9·5.4(나)
def f789():
    r7_, r8_, r9_, r54 = [], [], [], []; bins = [0, .05, .1, .2, .3, .6, 1.0, np.inf]; lab = ['0~0.05', '0.05~0.1', '0.1~0.2', '0.2~0.3', '0.3~0.6', '0.6~1.0', '1.0 초과']
    for prior in PRIORS:
        df = FR(prior); p = (df.source == '사전 정보 국소 표면'); sP = SIGP[prior]
        for kn in ['지붕', '벽']:
            dn = f'{PN[prior]} {kn}'; k = p & (df.surface_kind == kn); A = df.area_m2; dp = df.prior_value_dist_m; dm = df.mvs_value_dist_m
            gap = (df.mvs_value_m - df.prior_value_m).abs(); both = k & np.isfinite(dp) & np.isfinite(dm) & np.isfinite(gap)
            for i in range(7):
                m = both & (gap > bins[i]) & (gap <= bins[i + 1]) if i else both & (gap >= 0) & (gap <= bins[1]); a = A[m].sum()
                r7_.append(dict(data=dn, gap_bin_m=lab[i], area_m2=a, prior_out_015_pct=100*A[m & (dp > .15)].sum()/a if a else np.nan, mvs_out_015_pct=100*A[m & (dm > .15)].sum()/a if a else np.nan, prior_closer_pct=100*A[m & (dp < dm)].sum()/a if a else np.nan))
            r7_.append(dict(data=dn, gap_bin_m='두 거리를 잴 수 없음(넓이)', area_m2=A[k & ~both].sum()))
            ok = k & np.isfinite(df.distance_m); limA = df.L_m; limB = 1.96*np.sqrt(df.s_mvs_m**2 + sP**2)
            for ln, lim in [('한계 A = 1.96√(σ_MVS² + σ_사전²) (지금)', limA), ('한계 B = 1.96√(s_MVS² + σ_사전²)', limB)]:
                v = ok & np.isfinite(lim); ch = v & (df.distance_m.abs() > lim); a = A[ch].sum(); meas = ch & np.isfinite(dp) & np.isfinite(dm)
                pin_mout = v & (dp <= .15) & (dm > .15); pout_min = v & (dp > .15) & (dm <= .15)
                r8_.append(dict(data=dn, limit=ln, limit_computable_area_m2=A[v].sum(), limit_not_computable_area_m2=A[ok & ~np.isfinite(lim)].sum(), change_area_m2=a,
                                change_prior_out_015_pct=100*A[meas & (dp > .15)].sum()/A[meas].sum() if A[meas].sum() else np.nan, change_mvs_out_015_pct=100*A[meas & (dm > .15)].sum()/A[meas].sum() if A[meas].sum() else np.nan,
                                prior_in_mvs_out_area_m2=A[pin_mout].sum(), prior_in_mvs_out_flagged_change_pct=100*A[pin_mout & ch].sum()/A[pin_mout].sum() if A[pin_mout].sum() else np.nan,
                                prior_out_mvs_in_area_m2=A[pout_min].sum(), prior_out_mvs_in_flagged_change_pct=100*A[pout_min & ch].sum()/A[pout_min].sum() if A[pout_min].sum() else np.nan))
            wm = df['mvs_weight|새 판단']; m = k & (df.detection == DETS[0]) & (gap > .15) & (wm >= .2) & (wm <= .8); dt = df['target_dist_m|새 판단']
            wmean = lambda x, mm: float((A[mm & np.isfinite(x)]*x[mm & np.isfinite(x)]).sum()/A[mm & np.isfinite(x)].sum()) if A[mm & np.isfinite(x)].sum() else np.nan
            wmed = lambda x, mm: R.wq(x[mm & np.isfinite(x)].to_numpy(), A[mm & np.isfinite(x)].to_numpy(), .5) if (mm & np.isfinite(x)).any() else np.nan
            r9_.append(dict(data=dn, area_m2=A[m].sum(), no_change_area_m2=A[k & (df.detection == DETS[0])].sum(), target_d_mean_m=wmean(dt, m), target_d_median_m=wmed(dt, m), prior_d_mean_m=wmean(dp, m), prior_d_median_m=wmed(dp, m), mvs_d_mean_m=wmean(dm, m), mvs_d_median_m=wmed(dm, m)))
            for dt_ in DETS[:3]:
                mm = k & (df.detection == dt_); r54.append(dict(data=dn, detection=dt_, area_m2=A[mm].sum(), sigma_pm_over_1m_area_m2=A[mm & (df.sigma_pm_mvs_m > 1)].sum()))
    write('f7_gap_bins', pd.DataFrame(r7_), "f7: 사전 정보 국소 표면, 두 값의 차이 |MVS 값 − 사전 정보 값|(m) 구간마다 넓이와, 사전 정보 값·MVS 값(정제된 MVS 점군) 조각의 채점 거리가 0.15 m 밖인 넓이 비율, 사전 정보 값이 더 가까운 넓이 비율(%). 두 값과 두 거리가 모두 있는 국소 표면", sub=SUB2)
    write('f8_limit_ab', pd.DataFrame(r8_), "f8: 검출 한계의 MVS 쪽 값을 바꾼 계산(판단에 쓰지 않음, 표만). 거리 = CloudCompare M3C2 거리(정제된 MVS 점군), |거리| > 한계 = 유의한 변화 있음. 한계 B 는 s_MVS 가 있는 곳만(없는 넓이 따로). 비율은 넓이 %, '밖' = 채점 거리 > 0.15 m", sub=SUB2)
    write('f9_between', pd.DataFrame(r9_), "f9: '유의한 변화 없음' 가운데 두 값의 차이 > 0.15 m 이고 MVS 무게(1 − w) 0.2~0.8 인 국소 표면 넓이와 그곳 깊이 목표(새 판단)·사전 정보 값·MVS 값 조각의 채점 거리(넓이 가중 평균·중앙값, m)", sub=SUB2)
    write('f54_sigma_pm_over_1m', pd.DataFrame(r54), "5.4 둘째 확인: 정밀도 지도의 σ_MVS(SigmaN_cloud2) > 1 m 인 국소 표면 넓이, 자료·탐지 결과마다", sub=SUB2)
    progress(f'덧붙임 2 묶음 {SUB2} f7~f9·5.4 둘째 끝')
# ---------------- f0
def f0():
    rows = []; mrec = json.loads((OLD/'detect_records.json').read_text()) if JS == 'ga3' else {}
    for prior in PRIORS:
        Do = loadz(OLD/f'detect_{prior}.npz'); Dn = loadz(JC2/f'detect_{prior}.npz'); A = Dn['area']; no = len(loadz(OLD/f'new_{prior}.npz', ['xyz'])['xyz']); nn = len(loadz(JC2/f'new_{prior}.npz', ['xyz'])['xyz'])
        rows.append(dict(data=PN[prior], item='탐지 결과 같은 넓이 (%)', ma=np.nan, sa=100*A[Do['detect'] == Dn['detect']].sum()/A.sum()))
        for j in range(3): rows.append(dict(data=PN[prior], item=f'넓이 m²: {DET[j]}', ma=float(A[Do['detect'] == j].sum()), sa=float(A[Dn['detect'] == j].sum())))
        rows.append(dict(data=PN[prior], item=f'넓이 m²: {DET[3]}(0.25 m 표본 수 x 0.0625)', ma=0.0625*no, sa=0.0625*nn))
        ok = np.isfinite(Do['dist']) & np.isfinite(Dn['dist']); x = np.abs(Dn['dist'][ok] - Do['dist'][ok]); q = np.percentile(x, [50, 95, 100]) if len(x) else [np.nan]*3
        rows.append(dict(data=PN[prior], item='핵심점 거리 절대 차 |사 − 마| (m): 중앙값 / 95번째 / 최댓값', ma=q[0], sa=q[1], max=q[2], n=int(ok.sum())))
        n2o = np.nan_to_num(Do['n2']); n2n = np.nan_to_num(Dn['n2'])
        rows.append(dict(data=PN[prior], item='원통 안 MVS 점: 마 1개 이상 → 사 0개 넓이 m²', sa=float(A[(n2o > 0) & (n2n == 0)].sum())))
        rows.append(dict(data=PN[prior], item='원통 안 MVS 점: 마 4개 이상 → 사 4개 미만 넓이 m²', sa=float(A[(n2o >= 4) & (n2n < 4)].sum())))
        rows.append(dict(data=PN[prior], item='원통 안 MVS 점 0개 넓이 m² (마 / 사)', ma=float(A[n2o == 0].sum()), sa=float(A[n2n == 0].sum())))
        rows.append(dict(data=PN[prior], item='원통 안 MVS 점 4개 미만 넓이 m² (마 / 사)', ma=float(A[n2o < 4].sum()), sa=float(A[n2n < 4].sum())))
        for j in range(3):
            for i in range(3): rows.append(dict(data=PN[prior], item=f'넓이 m²: 마 {DET[j]} → 사 {DET[i]}', sa=float(A[(Do['detect'] == j) & (Dn['detect'] == i)].sum())))
    write('f0_order', pd.DataFrame(rows).rename(columns=dict(ma='묶음 마', sa='묶음 사')), "f0: 같은 10동에서 묶음 마(변화 탐지 먼저, 정제 전 MVS 점군) 대 묶음 사(이상치 제거 먼저, 정제된 MVS 점군). 둘 다 CloudCompare 출력, 첫·두 번째 계산 합친 값. 원통 안 MVS 점 수 = 정밀도 지도 실행 Npoints_cloud2", sub=SUB2)
# ---------------- f4
def f4():
    B, site = scope_buildings(); SB, _ = D7.sites_of_scope(); HMAX = json.loads((OUT/'hmax.json').read_text())['hmax_m']; R_ = C['m3c2']['diameter_m'][0]/2; H1 = C['m3c2']['half_length_first_m'][0]; rows = []
    ks, xs = [], []
    for b in sorted(B):
        z = loadz(JC2/'sor'/f'{b}.npz'); ks.append(tkey(z['removed_tile'], z['removed_local'])); xs.append(z['removed_xyz'])
    K = np.concatenate(ks); X = np.concatenate(xs); _, u = np.unique(K, return_index=True); K = K[u]; X = X[u]; ntot = sum(int(loadz(JC2/'sor'/f'{b}.npz', ['n_input'])['n_input']) for b in B)
    # 기준 자료 0.15 m 안(0.25 m 칸 대표점)
    first, cnt = D3.voxel_pick(X, 0.25); rep = np.zeros(len(X), bool); rep[first] = True; near = np.zeros(len(X), bool); gtf = OUT/'tmp'
    for s, blds in SB.items():
        tiles = sorted({t for bb in blds for t in B[bb]['tiles']}); G = np.concatenate([np.load(WI/'points'/t/'gt_xyz.npy') for t in tiles]).astype(np.float64); lo = G.min(0) - 1; hi = G.max(0) + 1
        m = rep & ((X >= lo) & (X <= hi)).all(1)
        if m.any(): d, _ = cKDTree(G).query(X[m], distance_upper_bound=.15, workers=24); near[np.flatnonzero(m)] |= np.isfinite(d)
        del G
    for prior in PRIORS:
        cyl = []
        for g in D3.groups(B, site):
            z = loadz(JC2/'stage1'/f'{prior}__{g}.npz', ['core', 'normal', 'n1', 'patch']); kk = loadz(inp('patches', prior=prior), ['kind'])['kind'][z['patch']]
            cyl.append(np.c_[z['core'], z['normal'], np.full(len(z['core']), R_), np.full(len(z['core']), H1)]); s2 = (z['n1'] < 1) & (kk == 1); cyl.append(np.c_[z['core'][s2], z['normal'][s2], np.full(s2.sum(), R_), np.full(s2.sum(), HMAX)])
        cov = np.zeros(len(X), np.uint8); jd('cyl', X, np.concatenate(cyl), covered=cov); cv = cov > 0
        for gn, gm in [('사전 정보가 있는 곳(2단계 원통 안)', cv), ('사전 정보가 없는 곳(어느 원통에도 들지 않음)', ~cv)]:
            fr, _ = D3.voxel_pick(X[gm], 0.25) if gm.any() else (np.zeros(0, int), None); Xi = X[gm]
            nr = np.zeros(len(Xi), bool)
            if len(Xi):
                for s, blds in SB.items():
                    tiles = sorted({t for bb in blds for t in B[bb]['tiles']}); G = np.concatenate([np.load(WI/'points'/t/'gt_xyz.npy') for t in tiles]).astype(np.float64); lo = G.min(0) - 1; hi = G.max(0) + 1
                    mm = ((Xi[fr] >= lo) & (Xi[fr] <= hi)).all(1)
                    if mm.any(): d, _ = cKDTree(G).query(Xi[fr][mm], distance_upper_bound=.15, workers=24); nr[fr[np.flatnonzero(mm)]] |= np.isfinite(d)
                    del G
            rows.append(dict(data=PN[prior], place=gn, removed_points=int(gm.sum()), removed_area_m2=0.0625*len(fr), within_015_area_m2=0.0625*int(nr[fr].sum()) if len(fr) else 0.0))
        print('F4', prior, flush=True)
    rows.append(dict(data='(공통)', place='넣은 점 / 지운 점(건물 사이 겹침 한 번)', removed_points=int(len(X)), removed_area_m2=np.nan, within_015_area_m2=np.nan, input_points=ntot))
    write('f4_removed', pd.DataFrame(rows), "f4: 1단계(SOR)가 지운 MVS 점. 넓이 = 지운 점을 0.25 m 칸으로 묶은 칸 수 x 0.0625 m², 0.15 m 안 = 칸 대표점(무게중심에 가장 가까운 점)에서 3차원 0.15 m 안에 기준 자료 점이 있는 칸. 사전 정보가 있는 곳 = 그 자료의 2단계 원통(첫 계산 모든 핵심점 + 첫 원통 점 0개 지붕의 두 번째 원통, 정제된 덮임과 같은 원통) 안", sub=SUB2)
    progress(f'덧붙임 2 묶음 {SUB2} f4 끝')
if __name__ == '__main__':
    for a in sys.argv[1:]: {'f0': f0, 'f1': f1, 'f4': f4, 'f56': f56, 'f789': f789, 'surf': surf}[a]()
