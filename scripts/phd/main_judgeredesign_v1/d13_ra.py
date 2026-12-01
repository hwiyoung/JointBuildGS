"""덧붙임 1 묶음 라(2절): 묶음 나의 결과 파일에서 확인과 표 r1~r8. 다시 계산하지 않음(판단·채점 값은 묶음 나 그대로 읽음).
기준 자료(드론 LiDAR)는 확인·채점 거리·무리 나누기에만 씀.
-> docs tables/라/r*.md·csv, figures/라/r6_*.png·json, /out/surfaces/라/surfaces_<prior>.csv.gz(불확실도 열 더함)·surfaces_<prior>_light.csv.gz.
사용: run.sh d13_ra.py [r1 r2 r3 r4 r5 r6 r7 r8]"""
from jd_common import *
import pandas as pd
from scipy.spatial import cKDTree
import d7_score as D7
import d3_stage1 as D3
SUB = '라'; TDs = TD/SUB; FDs = FG/SUB; TDs.mkdir(parents=True, exist_ok=True); FDs.mkdir(parents=True, exist_ok=True)
SRC_P, SRC_N = '사전 정보 국소 표면', '사전 정보가 없음'; KINDS = ['지붕', '벽']; DETS = ['유의한 변화 없음', '유의한 변화 있음', 'MVS 점이 없음', '사전 정보가 없음']
C = cfg(); SIGP = {p: C['detection_limit']['sigma_prior_m'][p][0] for p in PRIORS}
def S_(prior):
    S = loadz(JD/f'surfaces_{prior}.npz'); return pd.DataFrame({k: S[k] for k in S.keys()})
def wq(x, w, q):
    o = np.argsort(x); x = x[o]; w = w[o]; c = np.cumsum(w); return float(x[np.searchsorted(c, q*c[-1])]) if len(x) else np.nan
def piece_flags(prior, cond, nsurf, nnew):
    """조건의 조각이 있는 국소 표면(중복 빼기 뒤)과, 조각 25점 가운데 0.5 m 안 기준 자료 점이 있는 점(채점 관측 기준 obs05)이 하나라도 있는지."""
    pc = loadz(JD/'pieces'/f'{prior}__{cond}.npz', ['surf']); z = loadz(D7.ED/f'{prior}__{cond}.npz', ['t_obs05', 't_piece'])
    anyobs = np.zeros(len(pc['surf']), bool); np.logical_or.at(anyobs, z['t_piece'], z['t_obs05'])
    has = np.zeros(nsurf + nnew, bool); obs = np.zeros(nsurf + nnew, bool); sp = pc['surf']; row = np.where(sp >= 0, sp, nsurf + (-1 - sp)); has[row] = True; obs[row] = anyobs
    return has, obs
def rows_of(prior):
    """surfaces 행 순서 = 사전 정보 국소 표면(detect 차례) 다음 사전 정보가 없음 표본(차례)."""
    Dz = loadz(JD/f'detect_{prior}.npz', ['patch']); n = len(Dz['patch']); df = S_(prior); return df, n, len(df) - n
# ---------------- r1
def r1():
    rows = []
    for prior in PRIORS:
        df, n, nw = rows_of(prior); hasM, _ = piece_flags(prior, 'MVS 점군 단독', n, nw); hasP, _ = piece_flags(prior, '사전 정보 단독', n, nw)
        for src in [SRC_P, SRC_N]:
            sm = (df.source == src).to_numpy()
            for kn in KINDS:
                km = sm & (df.surface_kind == kn).to_numpy(); A = df.area_m2.to_numpy()
                for tau, sfx in [(0.15, '015'), (0.30, '030')]:
                    poss = [('MVS 값', f'truth_mvs_pts_{sfx}', 'target_truth_dist_m|MVS 점군 단독', hasM)] + ([('사전 정보 값', f'truth_prior_pts_{sfx}', 'target_truth_dist_m|사전 정보 단독', hasP)] if src == SRC_P else [])
                    for pos, cnt, dist, has in poss:
                        cl = df[cnt].to_numpy() >= 4; dd = df[dist].to_numpy(); fin = np.isfinite(dd); sc = fin & (dd <= tau); m = km
                        r = dict(data=f'{PN[prior]} {kn}', source=src, tau_m=tau, position=pos, area_m2=A[m].sum(), both_in_m2=A[m & cl & sc].sum(), class_only_m2=A[m & cl & fin & ~sc].sum(), score_only_m2=A[m & ~cl & sc].sum(),
                                 both_out_m2=A[m & ~cl & fin & ~sc].sum(), no_piece_m2=A[m & ~has].sum(), no_piece_class_in_m2=A[m & ~has & cl].sum(), not_measurable_m2=A[m & has & ~fin].sum(), not_measurable_class_in_m2=A[m & has & ~fin & cl].sum())
                        r['disagree_m2'] = r['class_only_m2'] + r['score_only_m2']; r['disagree_pct_of_measured'] = 100*r['disagree_m2']/max(A[m & fin].sum(), 1e-9); rows.append(r)
            # 묶음 나 t3 의 'MVS 점군만 맞음'(0.15) 자리
            for kn in KINDS:
                m = sm & (df.surface_kind == kn).to_numpy() & (df.truth_class_015 == 'MVS 점군만 맞음').to_numpy(); dd = df['target_truth_dist_m|MVS 점군 단독'].to_numpy(); A = df.area_m2.to_numpy()
                rows.append(dict(data=f'{PN[prior]} {kn}', source=src, tau_m=0.15, position="분류 'MVS 점군만 맞음' 안 MVS 점군 단독 조각", area_m2=A[m].sum(), both_in_m2=A[m & (dd <= .15)].sum(), class_only_m2=A[m & np.isfinite(dd) & (dd > .15)].sum(),
                                 no_piece_m2=A[m & ~hasM].sum(), not_measurable_m2=A[m & hasM & ~np.isfinite(dd)].sum()))
    write('r1_class_vs_score', pd.DataFrame(rows), "r1: 분류의 거리 대 채점의 거리. 분류 = 국소 표면 기둥(옆 ±0.125 m 정사각, 지붕 ±10·벽 ±5 m, 패치 법선) 안 기준 자료 점(솎지 않은 gt_xyz, 법선 조건 없음)이 그 자리 ± τ 안에 4개 이상. 채점 = 그 조건 조각(0.25 m, 5x5 점)의 점마다 법선 방향으로 가장 가까운 기준 자료 점(구역 기준 자료 파일, 옆 r_g = max(0.05, 점 간격 x 2), 법선 각 조건) 거리의 중앙값 ≤ τ. both_in = 둘 다 맞음, class_only = 분류만, score_only = 채점만, no_piece = 중복 빼기(0.25 m 칸, 사전 정보 면 조각 먼저)로 그 조건 조각이 없음, not_measurable = 조각은 있으나 25점 모두 잴 수 없음. t3 은 조각 없음·잴 수 없음을 허용 오차 밖으로 셈", sub=SUB)
# ---------------- r2
def r2():
    rows = []
    for prior in PRIORS:
        df, n, nw = rows_of(prior); hasP, obsP = piece_flags(prior, '사전 정보 단독', n, nw); hasM, obsM = piece_flags(prior, 'MVS 점군 단독', n, nw)
        anypiece = hasP | hasM; noref = anypiece & ~(obsP | obsM); both_out = (df.truth_class_015 == '분류 밖: 둘 다 틀림').to_numpy()
        for kn in KINDS:
            km = (df.surface_kind == kn).to_numpy(); A = df.area_m2.to_numpy(); out = (df.source == SRC_N).to_numpy()
            for cat, m in [('기준 자료가 없음', noref), ('기준 자료가 있고 두 자료 모두 허용 오차 밖', ~noref & anypiece & both_out), ('그 밖', ~(noref) & ~(~noref & anypiece & both_out))]:
                mm = km & m; rows.append(dict(data=f'{PN[prior]} {kn}', category=cat, area_m2=A[mm].sum(), pct=100*A[mm].sum()/A[km].sum(), outside_prior_m2=A[mm & out].sum(), no_piece_m2=A[mm & ~anypiece].sum()))
            rows.append(dict(data=f'{PN[prior]} {kn}', category='합(점검)', area_m2=A[km].sum(), pct=100.0, outside_prior_m2=A[km & out].sum(), no_piece_m2=A[km & ~anypiece].sum()))
    write('r2_no_reference', pd.DataFrame(rows), "r2: 허용 오차 0.15 m. 기준 자료가 없음 = 그 국소 표면의 사전 정보 단독·MVS 점군 단독 조각 점(25점씩) 가운데 0.5 m 안에 기준 자료 점이 있는 점이 하나도 없음(채점이 '관측 안 됨'으로 빼는 기준 obs05 그대로). no_piece = 중복 빼기로 조각이 없는 국소 표면(그 밖에 넣음). outside_prior = 사전 정보의 면 밖 조각(사전 정보가 없음)", sub=SUB)
# ---------------- r3
def r3():
    rows = []
    for prior in PRIORS:
        pv = loadz(JRP/'pieces'/f'{prior}__영상 단독.npz', ['branch', 'kind']); me = loadz(JD/'pieces'/f'{prior}__MVS 점군 단독.npz', ['branch', 'kind'])
        for kv, kn in [(1, '지붕'), (2, '벽')]:
            for br, bn in [(0, '사전 정보 면 조각'), (1, '사전 정보 면 밖 조각')]:
                a = int(((pv['branch'] == br) & (pv['kind'] == kv)).sum()); b = int(((me['branch'] == br) & (me['kind'] == kv)).sum())
                rows.append(dict(data=f'{PN[prior]} {kn}', pieces=bn, previous_image_only=a, previous_area_m2=a*0.0625, this_mvs_only=b, this_area_m2=b*0.0625, diff_area_m2=(b - a)*0.0625))
    df = pd.DataFrame(rows)
    note = ("r3: 앞 작업 영상 단독 대 이 작업 MVS 점군 단독의 조각 수(한 조각 0.0625 m²). 다른 점(코드 읽기): "
            "(1) 사전 정보 면 조각의 MVS 값 — 앞 작업 = 패치 파일에 저장된 MVS 평균 높이(mvs_mean_m, judgeeval g14 'cur'; 없으면 영상 깊이 d_mean_2), 이 작업 = 지름 0.36 m·앞뒤 1 m 원통 안 MVS 점 평균(4점 이상, 두 번째 계산 포함). "
            "(2) 사전 정보 면 밖 조각 — 앞 작업 = 갈래 나 후보(영상 깊이 경로, 판 '영상 단독'에서 사전 정보 면 조각과 겹치는 것 뺌), 이 작업 = 어느 원통에도 들지 않은 MVS 점 전부를 0.25 m 칸으로 솎은 표본. "
            "(3) 입력 점군·건물 범위·채점 설정 — 같음(같은 WIDEN0 MVS 점군, 같은 10동, 채점 코드 복사).")
    write('r3_prev_vs_this', df, note, sub=SUB)
# ---------------- r4
def r4():
    import d4_stage2 as D4
    SB, B = D7.sites_of_scope(); rows = []
    for prior in PRIORS:
        Dz = loadz(JD/f'detect_{prior}.npz', ['new_xyz', 'new_kind', 'new_building']); X = Dz['new_xyz']; cls = np.full(len(X), -1, np.int16); near = np.zeros(len(X), bool)
        for s, blds in SB.items():
            j = np.flatnonzero(np.isin(Dz['new_building'], blds))
            if not len(j): continue
            lo = X[j].min(0) - 1; hi = X[j].max(0) + 1; A, ac = D4.laz(lo, hi); d, i = cKDTree(A[:, :2]).query(X[j, :2], distance_upper_bound=.5, workers=24); ok = np.isfinite(d); cls[j[ok]] = ac[i[ok]]
            tiles = sorted({t for b in blds for t in B[b]['tiles']}); G = np.concatenate([np.load(WI/'points'/t/'gt_xyz.npy') for t in tiles]).astype(np.float64); dg, _ = cKDTree(G).query(X[j], distance_upper_bound=.15, workers=24); near[j] = np.isfinite(dg); del G
            print('R4', prior, s, flush=True)
        groups = [('지면', [2]), ('건물', [6]), ('식생', [3, 4, 5])] + [(f'그 밖: 분류 {c}', [c]) for c in sorted(set(np.unique(cls).tolist()) - {-1, 2, 3, 4, 5, 6})] + [('항공 LiDAR 점이 없음', [-1])]
        for kv, kn in [(1, '지붕'), (2, '벽')]:
            km = Dz['new_kind'] == kv
            for gname, codes in groups:
                m = km & np.isin(cls, codes); rows.append(dict(data=f'{PN[prior]} {kn}', als_class=gname, codes=','.join(map(str, codes)), points=int(m.sum()), area_m2=0.0625*m.sum(), within_015_pct=100*near[m].mean() if m.any() else np.nan))
    write('r4_no_prior_points', pd.DataFrame(rows), "r4: 탐지 결과 '사전 정보가 없음' MVS 표본점(0.25 m 칸, 한 점 0.0625 m²)을 수평 0.5 m 안 가장 가까운 항공 LiDAR 점의 분류로 나눔. within_015 = 3차원 0.15 m 안에 기준 자료 점이 있는 비율. 자료에 분류 3·4·5 없음. 분류 20 은 앞 작업(s04_gt)에서 식생 몫을 셀 때 쓴 번호이나 뜻은 자료 설명으로 확인 못 함. 판단에 쓰지 않음", sub=SUB)
# ---------------- r5
def sigma_new(prior):
    Dz = loadz(JD/f'detect_{prior}.npz', ['new_tile', 'new_local', 'new_normal']); out = np.full(len(Dz['new_tile']), np.nan)
    for ti in np.unique(Dz['new_tile']):
        m = np.flatnonzero(Dz['new_tile'] == ti); Sg = np.load(PMD/'points'/f'{D3.TILES[ti]}.npy', mmap_mode='r'); o = np.argsort(Dz['new_local'][m]); s = np.asarray(Sg[Dz['new_local'][m][o]], np.float64)
        out[m[o]] = np.linalg.norm(Dz['new_normal'][m[o]]*s, axis=1)
    return out
def target_sigma(prior, df, n):
    sM = df.sigma_mvs_m.to_numpy().copy(); sP = SIGP[prior]; v = df['verdict|1~3단계'].to_numpy(); sig = np.full(len(df), np.nan)
    sM[n:] = sigma_new(prior); p = np.arange(len(df)) < n
    sig[p & (v == '두 자료')] = 1/np.sqrt(1/sM[p & (v == '두 자료')]**2 + 1/sP**2); sig[p & (v == 'MVS 점군')] = sM[p & (v == 'MVS 점군')]; sig[p & (v == '사전 정보')] = sP
    sig[~p] = sM[~p]; return sig, sM
def r5():
    rows = []; SO = OUT/'surfaces'/SUB; SO.mkdir(parents=True, exist_ok=True)
    for prior in PRIORS:
        df, n, nw = rows_of(prior); sig, sM = target_sigma(prior, df, n); df['sigma_mvs_m'] = sM; df['target_sigma_m|1~3단계'] = sig
        has, _ = piece_flags(prior, '1~3단계', n, nw); df['target_present|1~3단계'] = has
        df.to_csv(SO/f'surfaces_{prior}.csv.gz', index=False, float_format='%.6g')
        light = df[['surface', 'building', 'surface_kind', 'source', 'detection', 'verdict|1~3단계', 'distance_m', 'L_m', 'sigma_mvs_m', 'target_sigma_m|1~3단계', 'target_present|1~3단계', 'target_truth_dist_m|1~3단계', 'mvs_truth_dist_m', 'prior_truth_dist_m', 'area_m2']].copy(); light.insert(2, 'data', PN[prior])
        light.to_csv(SO/f'surfaces_{prior}_light.csv.gz', index=False, float_format='%.5g')
        det = np.where(df.source == SRC_N, '사전 정보가 없음', df.detection)
        for kn in KINDS:
            for dn in DETS:
                m = (df.surface_kind == kn).to_numpy() & (det == dn) & has; x = sig[m]; a = df.area_m2.to_numpy()[m]; f = np.isfinite(x)
                rows.append(dict(data=f'{PN[prior]} {kn}', detection=dn, target_area_m2=a.sum(), p05=np.nanpercentile(x, 5) if f.any() else np.nan, median=np.nanmedian(x) if f.any() else np.nan, p95=np.nanpercentile(x, 95) if f.any() else np.nan, no_sigma_m2=a[~f].sum()))
        print('R5', prior, flush=True)
    write('r5_target_sigma', pd.DataFrame(rows), "r5: 1~3단계 깊이 목표의 불확실도(m). 유의한 변화 없음 = 1/√(1/σ_MVS² + 1/σ_사전²), 유의한 변화 있음·사전 정보가 없음 = σ_MVS(정밀도 지도, 법선 방향; 사전 정보가 없음은 그 표본점의 값), MVS 점이 없음 = σ_사전(항공 LiDAR 0.15, LoD2 0.30). 열 'target_sigma_m|1~3단계' 로 surfaces 표에 더함", sub=SUB)
# ---------------- r6·r7 공통
def targets(prior):
    df, n, nw = rows_of(prior); sig, _ = target_sigma(prior, df, n); has, _ = piece_flags(prior, '1~3단계', n, nw)
    det = np.where(df.source == SRC_N, '사전 정보가 없음', df.detection); d = df['target_truth_dist_m|1~3단계'].to_numpy()
    up = np.where(df.source == SRC_N, d, np.fmin(df.mvs_truth_dist_m.to_numpy(), df.prior_truth_dist_m.to_numpy()))
    return pd.DataFrame(dict(data=[f'{PN[prior]} {k}' for k in df.surface_kind], building=df.building, det=det, A=df.area_m2, sig=sig, d=d, up=up, has=has))
def calib(T):
    """Levi 외 2019: 불확실도 오름차순, 넓이 같은 다섯 구간. RMV·RMSE 넓이 가중."""
    T = T[np.isfinite(T.d) & np.isfinite(T.sig)].sort_values('sig', kind='stable'); a = T.A.to_numpy(); out = []
    if a.sum() < 100: bins = [np.arange(len(T))]
    else: c = np.cumsum(a)/a.sum(); b = np.minimum((c*5 - 1e-12).astype(int), 4); bins = [np.flatnonzero(b == i) for i in range(5)]
    for i, ix in enumerate(bins):
        t = T.iloc[ix]; w = t.A.to_numpy(); s = t.sig.to_numpy(); d = t.d.to_numpy()
        if not len(t): continue
        rmv = np.sqrt((w*s**2).sum()/w.sum()); rmse = np.sqrt((w*d**2).sum()/w.sum())
        out.append(dict(bin=i + 1, area_m2=w.sum(), sigma_min=s.min(), sigma_max=s.max(), RMV=rmv, RMSE=rmse, d_mean=(w*d).sum()/w.sum(), d_median=wq(d, w, .5)))
    return out
def r6(tag='r6', loader=targets, sub=SUB, title='묶음 나 1~3단계'):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
    fm.fontManager.addfont('/fonts/NotoSansCJK-Regular.ttc'); plt.rcParams['font.family'] = fm.FontProperties(fname='/fonts/NotoSansCJK-Regular.ttc').get_name(); plt.rcParams['font.size'] = 7
    rows = []; TT = pd.concat([loader(p) for p in PRIORS]); TT = TT[TT.has]
    for dn, T in TT.groupby('data', sort=False):
        fig, axs = plt.subplots(1, 5, figsize=(13, 2.8)); meta = {}
        for ax, grp in zip(axs, ['전체'] + DETS):
            t = T if grp == '전체' else T[T.det == grp]; out = calib(t)
            for r in out: rows.append(dict(data=dn, group=grp, **r))
            if out:
                ence = np.mean([abs(r['RMV'] - r['RMSE'])/r['RMV'] for r in out]); rows.append(dict(data=dn, group=grp, bin='ENCE', area_m2=sum(r['area_m2'] for r in out), RMV=np.nan, RMSE=np.nan, ENCE=ence, target_area_all_m2=t.A.sum()))
                x = [r['bin'] for r in out]; ax.plot(x, [r['RMV'] for r in out], 'o-', c='#4C72B0', ms=3, label='RMV(불확실도)'); ax.plot(x, [r['RMSE'] for r in out], 's-', c='#DD8452', ms=3, label='RMSE(거리)')
                ax.set_title(f'{grp}\nENCE {ence:.2f}, 넓이 {sum(r["area_m2"] for r in out):,.0f} m²', fontsize=7); meta[grp] = out
            else: ax.set_title(f'{grp}\n(값 없음)', fontsize=7)
            ax.set_xlabel('구간(불확실도 작은 쪽부터)'); ax.set_xticks(range(1, 6))
        axs[0].set_ylabel('m'); axs[0].legend(fontsize=6); fig.suptitle(f'{dn}: {title}'); fig.tight_layout(); fn = f'{tag}_calibration_{dn.replace(" ", "_")}'
        fig.savefig((FG/sub)/f'{fn}.png', dpi=200); plt.close(fig); dump((FG/sub)/f'{fn}.json', dict(at=now(), data=dn, bins=jsafe(meta), rule='Levi 외 2019, 넓이 같은 다섯 구간, 넓이 100 m² 미만 묶음은 한 구간'))
    write(f'{tag}_calibration', pd.DataFrame(rows), f"{tag}: 불확실도 보정(Levi 외 2019). {title} 깊이 목표 가운데 거리를 잴 수 있는 것. 불확실도 오름차순 넓이 같은 다섯 구간, RMV = √(넓이 가중 평균 σ²), RMSE = √(넓이 가중 평균 거리²), 거리 = 조각 25점 채점 거리 중앙값. ENCE = 구간 |RMV − RMSE|/RMV 평균. 넓이 100 m² 미만 묶음은 한 구간", sub=sub)
def dist_table(T, keys):
    rows = []
    for k, t in T.groupby(keys, sort=False):
        f = np.isfinite(t.d.to_numpy()); w = t.A.to_numpy()[f]; d = t.d.to_numpy()[f]; u = t.up.to_numpy(); fu = np.isfinite(u); mean = (w*d).sum()/w.sum() if f.any() else np.nan
        rows.append(dict(zip(keys, k if isinstance(k, tuple) else (k,)), target_area_m2=t.A.sum(), measured_area_m2=w.sum(), d_mean_m=mean, d_median_m=wq(d, w, .5) if f.any() else np.nan,
                         d_sd_m=np.sqrt((w*(d - mean)**2).sum()/w.sum()) if f.any() else np.nan, d_max_m=d.max() if f.any() else np.nan,
                         upper_mean_m=(t.A.to_numpy()[fu]*u[fu]).sum()/t.A.to_numpy()[fu].sum() if fu.any() else np.nan, upper_median_m=wq(u[fu], t.A.to_numpy()[fu], .5) if fu.any() else np.nan))
    return pd.DataFrame(rows)
def r7(tag='r7', loader=targets, sub=SUB, title='묶음 나 1~3단계'):
    TT = pd.concat([loader(p) for p in PRIORS]); TT = TT[TT.has]; TT['det'] = pd.Categorical(TT.det, DETS, ordered=True)
    a = dist_table(TT.sort_values(['data', 'det']), ['data', 'det']); tot = TT.groupby('data', sort=False).A.sum()
    a['check_sum_m2'] = a.data.map(a.groupby('data').target_area_m2.sum()); a['check_total_m2'] = a.data.map(tot)
    write(tag, a, f"{tag}: {title} 깊이 목표를 탐지 결과 넷으로 나눈 거리(m, 넓이 가중, 큰 값 빼지 않음). 거리 = 채점 정확성 거리(조각 25점 중앙값). 상한 = MVS 값과 사전 정보 값 가운데 기준 자료에 가까운 쪽(사전 정보가 없음은 그 조각). check_sum = 넷의 넓이 합, check_total = 1~3단계 깊이 목표 넓이", sub=sub)
    write(f'{tag}_by_building', dist_table(TT.sort_values(['data', 'building', 'det']), ['data', 'building', 'det']), f"{tag} 건물마다", sub=sub)
# ---------------- r8
def edge_dist(prior, patch_ids):
    """패치 id(정렬됨)마다 같은 면의 가장자리 패치(0.25 m 격자 8방향 이웃 가운데 같은 면이 8개 미만) 중심까지 거리. 면 열이 없으면 NaN."""
    try: P = loadz(inp('patches', prior=prior), ['centre', 'face', 'building'])
    except Exception: return np.full(len(patch_ids), np.nan)
    c = P['centre']; f = np.asarray(P['face']); out = np.full(len(patch_ids), np.nan)
    for b in np.unique(P['building'][patch_ids]):
        mb = np.flatnonzero(P['building'] == b); d, j = cKDTree(c[mb]).query(c[mb], k=9, distance_upper_bound=0.25*np.sqrt(2) + 1e-3, workers=24)
        ok = np.isfinite(d[:, 1:]); jj = np.where(ok, j[:, 1:], 0); same = (ok & (f[mb][jj] == f[mb][:, None])).sum(1); edge = same < 8
        q = np.intersect1d(patch_ids, mb); qi = np.searchsorted(mb, q)
        for fv in np.unique(f[mb][qi]):
            me = mb[edge & (f[mb] == fv)]; qq = q[f[q] == fv]
            if not len(me) or not len(qq): continue
            dd, _ = cKDTree(c[me]).query(c[qq], workers=24); out[np.searchsorted(patch_ids, qq)] = dd
    return out
def r8():
    tie = loadz(PMD/'tie_sigma.npz', ['xyz']); tt = cKDTree(tie['xyz']); rows = []
    for prior in PRIORS:
        df, n, _ = rows_of(prior); d = df.iloc[:n]; Dz = loadz(JD/f'detect_{prior}.npz', ['core', 'patch'])
        det = d.detection.isin(['유의한 변화 없음', '유의한 변화 있음']).to_numpy(); md = d.mvs_truth_dist_m.to_numpy(); pd_ = d.prior_truth_dist_m.to_numpy()
        tgt = det & (md > .15) & (pd_ <= .15); ctl = det & ~tgt & np.isfinite(md) & np.isfinite(pd_)
        tie_d, _ = tt.query(Dz['core'], workers=24); pid = Dz['patch'].astype(np.int64); o = np.argsort(pid); ed = np.full(n, np.nan); ed[o] = edge_dist(prior, pid[o])
        vals = {'σ_MVS (m)': d.sigma_mvs_m.to_numpy(), '원통 안 MVS 점 수': d.mvs_points.to_numpy().astype(float), 'MVS 점 법선 방향 표준편차 (m)': d.mvs_sd_normal_m.to_numpy(), '가장 가까운 접합점까지 (m)': tie_d, '면 가장자리까지 (m)': ed}
        for kn in KINDS:
            km = (d.surface_kind == kn).to_numpy()
            for gn, g in [('대상: MVS 값 0.15 밖·사전 정보 값 0.15 안', tgt), ('대조: 나머지', ctl)]:
                m = km & g; A = d.area_m2.to_numpy()[m]
                for q, v in vals.items():
                    x = v[m]; x = x[np.isfinite(x)]; p = np.percentile(x, [5, 25, 50, 75, 95]) if len(x) else [np.nan]*5
                    rows.append(dict(data=f'{PN[prior]} {kn}', group=gn, area_m2=A.sum(), quantity=q, n=len(x), p05=p[0], p25=p[1], p50=p[2], p75=p[3], p95=p[4]))
        print('R8', prior, flush=True)
    write('r8_large_distance', pd.DataFrame(rows), "r8: 탐지 결과가 유의한 변화 없음·있음인 국소 표면 가운데 MVS 값 거리 > 0.15 m 이고 사전 정보 값 거리 ≤ 0.15 m(묶음 나 채점 거리) 대 나머지(두 거리 모두 잴 수 있는 것). 면 가장자리까지 = 같은 면 패치 중심 가운데 같은 면 이웃(0.25 m 격자 8방향)이 8개 미만인 패치 중심까지 거리([제안]). 영상 수·영상 무늬 정도는 하지 않음(영상 다시 읽기 필요, 시간)", sub=SUB)
if __name__ == '__main__':
    for a in (sys.argv[1:] or ['r1', 'r2', 'r3', 'r4', 'r5', 'r6', 'r7', 'r8']):
        T = Timer(); {'r1': r1, 'r2': r2, 'r3': r3, 'r4': r4, 'r5': r5, 'r6': r6, 'r7': r7, 'r8': r8}[a](); progress(f'덧붙임 1 묶음 라 {a} 끝: {T.s():.0f} s')
