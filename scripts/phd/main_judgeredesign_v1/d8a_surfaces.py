"""7.1절 국소 표면마다 값 표와 참값 분류(참값은 채점·평가에만). 반올림하지 않음.
참값 분류: 국소 표면 기둥(옆 ±0.125 m, 지붕 ±10 m·벽 ±5 m, 패치 법선) 안 참값 점(gt_xyz 솎지 않음)이 그 자료 자리 ± τ 안에 4개 이상이면 맞음(앞 작업 판단 정답과 같은 규칙).
'…와 참값의 거리' = 그 조건 목표 조각 25점 채점 거리(|t|, 잴 수 있는 점) 중앙값. 원통 안 참값 점 수 = 값이 나온 계산의 원통.
-> /out/jd/surfaces_<prior>.npz, /out/surfaces/<나|다>/surfaces_{LoD2,ALS}.csv.gz(크기 때문에 결과 폴더). 사용: run.sh d8a_surfaces.py"""
from jd_common import *
import pandas as pd
import d7_score as D7
C = cfg(); M = C['m3c2']; R = M['diameter_m'][0]/2; H1 = M['half_length_first_m'][0]; MINP = M['min_points'][0]
CONDS = ['MVS 점군 단독', '사전 정보 단독', '1단계', '1~2단계', '1~3단계', '고정 기준 판단']
SUB = '나' if JS == 'ga3' else '다'
def gt_raw(tiles): return np.concatenate([np.load(WI/'points'/t/'gt_xyz.npy') for t in tiles]).astype(np.float64)
def piece_dist(prior, cond, nsurf, nnew):
    """조각 25점 거리 중앙값 -> 국소 표면(사전 정보 surf, 사전 정보가 없음 -1-j)"""
    z = loadz(D7.ED/f'{prior}__{cond}.npz', ['t_dist', 't_piece']); pc = loadz(JD/'pieces'/f'{prior}__{cond}.npz', ['surf']); d = z['t_dist'].astype(np.float64); pi = z['t_piece']
    o = np.argsort(pi, kind='stable'); pi = pi[o]; d = d[o]; u, st = np.unique(pi, return_index=True); med = np.full(len(pc['surf']), np.nan)
    for a, b, p in zip(st, np.r_[st[1:], len(pi)], u):
        x = d[a:b]; x = x[np.isfinite(x)]
        if len(x): med[p] = np.median(x)
    sp = pc['surf']; ds = np.full(nsurf, np.nan); dn = np.full(nnew, np.nan); m0 = sp >= 0; ds[sp[m0]] = med[m0]; dn[-1 - sp[~m0]] = med[~m0]; return ds, dn
def main():
    T = Timer(); SB, B = D7.sites_of_scope(); _, site = scope_buildings()
    for prior in PRIORS:
        Dz = loadz(JD/f'detect_{prior}.npz'); S2 = loadz(JD/f'stage2_{prior}.npz'); S3 = loadz(JD/f'stage3_{prior}.npz'); VZ = loadz(JD/f'verdicts_{prior}.npz'); N = len(Dz['patch']); nw = len(Dz.get('new_xyz', []))
        gtn = np.full(N, np.nan); col = np.full((N, 4), np.nan); ncol = np.full((nw, 4), np.nan)
        for s, blds in SB.items():
            tiles = sorted({t for b in blds for t in B[b]['tiles']}); G = gt_raw(tiles); m = np.flatnonzero(np.isin(Dz['building'], blds))
            h = np.where(Dz['calc'][m] == 2, json.loads((OUT/'hmax.json').read_text())['hmax_m'], H1)
            gtn[m] = jd('cyl', G, np.c_[Dz['core'][m], Dz['normal'][m], np.full(len(m), R), h])[:, 0]
            Hc = np.where(Dz['kind'][m] == 1, 10., 5.); pos_m = np.where(Dz['n'][m] >= MINP, Dz['m_mvs'][m], np.nan)
            col[m] = jd('col', G, np.c_[Dz['core'][m], Dz['patch_normal'][m], Dz['tangent1'][m], np.full(len(m), .125), Hc, np.zeros(len(m)), pos_m])
            if nw:
                j = np.flatnonzero(np.isin(Dz['new_building'], blds)); Hn = np.where(Dz['new_kind'][j] == 1, 10., 5.)
                ncol[j] = jd('col', G, np.c_[Dz['new_xyz'][j], Dz['new_normal'][j], perp_t1(Dz['new_normal'][j]), np.full(len(j), .125), Hn, np.full(len(j), np.nan), Dz['new_target_off'][j]])
            print('GTC', prior, s, round(T.s()), flush=True); del G
        rows = dict(surface=np.r_[Dz['patch'], -1 - np.arange(nw)], building=np.r_[Dz['building'], Dz.get('new_building', np.zeros(0, '<U40'))], site=np.r_[Dz['site'], Dz.get('new_site', np.zeros(0, '<U20'))],
                    surface_kind=np.r_[np.where(Dz['kind'] == 1, '지붕', '벽'), np.where(Dz.get('new_kind', np.zeros(0)) == 1, '지붕', '벽')], area_m2=np.r_[Dz['area'], np.full(nw, 0.0625)],
                    source=np.r_[np.full(N, '사전 정보 국소 표면'), np.full(nw, '사전 정보가 없음')],
                    distance_m=np.r_[Dz['dist'], np.full(nw, np.nan)], mvs_points=np.r_[Dz['n'], Dz.get('new_target_n', np.zeros(0))], mvs_sd_normal_m=np.r_[Dz['sd'], np.full(nw, np.nan)], calculation=np.r_[Dz['calc'], np.full(nw, 0)],
                    sigma_mvs_m=np.r_[Dz['sigma_mvs'], np.full(nw, np.nan)], sigma_prior_m=np.r_[Dz['sigma_prior'], np.full(nw, np.nan)], L_m=np.r_[Dz['L'], np.full(nw, np.nan)],
                    detection=np.r_[np.array([DET[int(x)] for x in Dz['detect']]), np.full(nw, DET[3])], detection_fixed=np.r_[np.array([DET[int(x)] for x in Dz['detect_fixed']]), np.full(nw, DET[3])],
                    stage2_class=np.r_[np.full(N, ''), np.array([{1: '건물', 0: '건물 아님', -1: '셈 못함'}[int(x)] for x in S2['cls']], dtype='<U8')] if nw else np.full(N, ''),
                    stage2_confidence=np.r_[np.full(N, np.nan), S2['conf']] if nw else np.full(N, np.nan),
                    stage3_points_after=np.r_[S3['n_sor'], S3['new_n_sor']], stage3_points_removed=np.r_[Dz['n'] - S3['n_sor'], Dz.get('new_target_n', np.zeros(0)) - S3['new_n_sor']], stage3_sample_removed=np.r_[np.zeros(N, bool), S3['new_removed']],
                    truth_points_in_cylinder=np.r_[gtn, np.full(nw, np.nan)],
                    truth_prior_pts_015=np.r_[col[:, 0], ncol[:, 0]], truth_prior_pts_030=np.r_[col[:, 1], ncol[:, 1]], truth_mvs_pts_015=np.r_[col[:, 2], ncol[:, 2]], truth_mvs_pts_030=np.r_[col[:, 3], ncol[:, 3]])
        for cnd in CONDS:
            rows[f'verdict|{cnd}'] = np.r_[np.array(['' if x < 0 else VERD[int(x)] for x in VZ[f'verdict|{cnd}']]), np.where(VZ[f'new_in|{cnd}'], 'MVS 점군', '') if nw else np.zeros(0, '<U8')]
            ds, dn = piece_dist(prior, cnd, N, nw); rows[f'target_truth_dist_m|{cnd}'] = np.r_[ds, dn]
        rows['prior_truth_dist_m'] = rows['target_truth_dist_m|사전 정보 단독']; rows['mvs_truth_dist_m'] = rows['target_truth_dist_m|MVS 점군 단독']
        for tau, tg in ((0.15, '015'), (0.30, '030')):
            pc = rows[f'truth_prior_pts_{tg}'] >= 4; mc = rows[f'truth_mvs_pts_{tg}'] >= 4; pc[N:] = False
            rows[f'truth_class_{tg}'] = np.where(pc & mc, '둘 다 맞음', np.where(mc, 'MVS 점군만 맞음', np.where(pc, '사전 정보만 맞음', '분류 밖: 둘 다 틀림')))
        df = pd.DataFrame(rows); (OUT/'surfaces'/SUB).mkdir(parents=True, exist_ok=True); df.to_csv(OUT/'surfaces'/SUB/f'surfaces_{prior}.csv.gz', index=False, float_format='%.17g')
        savez(JD/f'surfaces_{prior}.npz', **{k: (v if v.dtype.kind != 'O' else v.astype(str)) for k, v in ((k, np.asarray(v)) for k, v in rows.items())})
        progress(f'7.1 국소 표면 표 {PN[prior]}: {len(df):,} 줄, {T.s():.0f} s'); print('SURF', prior, len(df), flush=True)
if __name__ == '__main__': main()
