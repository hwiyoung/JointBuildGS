"""묶음 하2(덧붙임 7) 2절: 고른 건물의 그림 재료 뽑기 + t48(항공 LiDAR 벽 빈 덩어리). 참값은 채점·분류·귀속·색칠에만. 판단 규칙·값 그대로.
 (1) 잃은 참값 점 단계(덧붙임 6 t44 와 같은 귀속; j55 의 parts·stages_new 를 그대로 부르고 같은 차례로 이름 붙임) -> /out/jr_full/ha2/lost_<사전 정보>.npz,
     점검 = 단계별 넓이 합이 t44 와 같음.
 (2) 고른 건물마다(t49 '고름'): 판 셋(영상 단독, 사전 정보 단독, 판단)의 조각(중심·법선·면·판단 분류·참값 분류·σ·갈래·패치)과 조각마다 잴 수 있는 목표 점 수·0.15/0.30 m 안 점 수·잴 수 있는 거리 평균,
     솎은 참값 건물 점(좌표·면·분류·판 셋 거리·잃은 단계), 사전 정보 패치 기준점, 영상 점(건물 둘레 2 m), ③ 패치 일관 비율 -> /out/jr_full/ha2/fig/<건물>__<사전 정보>.npz
 (3) t48: 항공 LiDAR 벽에서 판단이 덮지 못한(0.15 m) 솎은 참값 벽 점을 0.25 m 정육면체 칸으로 묶고 이웃 칸(26 이웃)끼리 이은 덩어리 넓이(점 x 0.0025 m²).
사용: JR_STAGE=full run.sh j58b_ha2_extract.py [lost extract t48]"""
from jr_common import *
import pandas as pd
from scipy.spatial import cKDTree
import j11_tables as J11
import j55_ha_final as J55
import j52_ha_tables as J52
HA = CJ/'judgerev_v1_ha2_v1.json'; assert json.loads((CJ/'judgerev_v1_ha2_v1.lock.json').read_text())['config_sha256'] == sha(HA), 'ha2 v1 config changed after lock'
H = json.loads(HA.read_text()); AG = H['truth_point_area_m2'][0]; CELL = H['wall_gap_cell_m'][0]; SB_ = H['wall_gap_size_bins_m2'][0]; PCT = [5, 25, 50, 75, 95]
SUB = '하2'; HD = JR/'ha2'; FD = HD/'fig'; FD.mkdir(parents=True, exist_ok=True); JUD = '설정 1 판단'; IMG = '영상 단독'; PRI = '사전 정보 단독'; S1 = '설정 1'
SHORT = {'ⓑ 평평함': 'ⓑ 평평함', 'ⓑ 고리 면 못 찾음·평면 맞춤 실패': 'ⓑ 고리 면·맞춤', '③ 최소 표본': '③ 최소 표본', '③ 비율': '③ 비율', '사전 정보 패치: ① 같다(두 자료 섞은 높이)': '패치 ① 같다',
         '사전 정보 패치: ③ 비율': '패치 ③', '사전 정보 패치: ③ 최소 표본': '패치 ③'}
def short(s): return SHORT.get(s, '그 밖')
def lost():
    """t44 와 같은 이름(점마다). 행 = 평가 파일 g 차례."""
    T = Timer(); chk = {}
    t44 = pd.read_csv(TD/'하'/'t44_wall_loss.csv')
    for prior in PRIORS:
        L = J55.parts(prior, ['l_row', 'l_piece']); pim = loadz(JR/'pieces'/f'{prior}__{IMG}.npz', ['c', 'branch', 'patch', 'kind']); lab_new, S, _ = J55.stages_new(prior)
        nb = np.flatnonzero(pim['branch'] == 1); _, jq = cKDTree(S['설정 0|target']).query(pim['c'][nb], workers=24); smp = np.full(len(pim['c']), -1, np.int64); smp[nb] = jq
        Gj = np.load(JR/'column'/f'judge_{prior}.npz'); idx = Gj['patch_index']; pos = -np.ones(int(idx.max()) + 1, np.int64); pos[idx] = np.arange(len(idx)); Jj = Gj[f'{S1}|J|1+2+3단계']; r3 = Gj[f'{S1}|r3']; del Gj
        lp = L['l_piece']; lab = np.full(len(lp), '덮은 조각 못 찾음', object); br = np.where(lp >= 0, pim['branch'][np.maximum(lp, 0)], -1)
        m1 = br == 1; lab[m1] = lab_new[smp[lp[m1]]]
        m0 = np.flatnonzero(br == 0); pq = pim['patch'][lp[m0]]; pp = np.where(pq <= idx.max(), pos[np.minimum(pq, idx.max())], -1); jj = np.where(pp >= 0, Jj[np.maximum(pp, 0)], -9); rr3 = np.where(pp >= 0, r3[np.maximum(pp, 0)], -9)
        l0 = np.full(len(m0), '사전 정보 패치: 그 밖', object); l0[jj == 0] = '사전 정보 패치: ① 같다(두 자료 섞은 높이)'; l0[jj == 2] = '사전 정보 패치: ② 사전 정보(미관측)'; l0[(jj == 3) & (rr3 == -1)] = '사전 정보 패치: ③ 최소 표본'; l0[(jj == 3) & (rr3 == 0)] = '사전 정보 패치: ③ 비율'; l0[jj == 1] = '사전 정보 패치: 그 밖(판단도 영상 위치)'
        lab[m0] = l0; row = L['l_row'].astype(np.int64)
        zi = np.load(JR/'eval_v2'/f'{prior}__{IMG}.npz', mmap_mode='r'); zj = np.load(JR/'eval_v2'/f'{prior}__{JUD}.npz', mmap_mode='r'); gk = np.asarray(zi['g_kind'])[row]
        di = np.nan_to_num(np.asarray(zi['g_dist'])[row], nan=np.inf); dj = np.nan_to_num(np.asarray(zj['g_dist'])[row], nan=np.inf); del zi, zj
        bad = 0; cells = 0
        for tau in (.15, .30):
            lt = (di <= tau) & (dj > tau)
            for sn, kk in [('벽', 2), ('지붕', 1)]:
                m = lt & (gk == kk); g = t44[(t44.prior == PN[prior]) & (t44.surface == sn) & np.isclose(t44.tau, tau)]
                for _, r in g.iterrows():
                    if r.stage == '-': continue
                    cells += 1; bad += int(not np.isclose((m & (lab == r.stage)).sum()*AG, r.area_m2))
        chk[PN[prior]] = dict(cells=cells, different=bad, points=int(len(row)))
        uniq = np.array(sorted(set(lab.tolist()))); savez(HD/f'lost_{prior}.npz', row=row, label=np.searchsorted(uniq, lab.astype(str)).astype(np.int16), names=uniq, di=di.astype(np.float32), dj=dj.astype(np.float32), kind=gk.astype(np.int8))
        print('LOST', prior, chk[PN[prior]], round(T.s()), flush=True)
    dump(HD/'checks_lost.json', dict(at=now(), t44_stage_area_equal=chk, scientific_verdict=None)); jprogress(f'묶음 하2 잃은 점 단계(t44 귀속) {chk}, {T.s():.0f} s')
def extract():
    T = Timer(); bm = json.loads((HD/'bmetrics.json').read_text()); sel = sorted({b for v in bm['pick'].values() for b in v}); Bf = buildings('full'); print('BUILDINGS', sel, flush=True)
    th = np.load(JR/'eval_v6'/'thin_10.npz'); keep = th['keep_0050']; gxyz = th['xyz']; gb = np.load(HD/'gt_building.npz')['building']; gsel = {b: np.flatnonzero((gb == b) & keep) for b in sel}; del th
    for prior in PRIORS:
        out = {b: {} for b in sel}; gc = np.load(HD/f'gtcase_{prior}.npz')['case']; L = np.load(HD/f'lost_{prior}.npz'); lrow = L['row']; lnames = [short(s) for s in L['names']]
        lab = np.full(len(keep), -1, np.int16); lab[lrow] = L['label']
        S = J52.patch_state(prior); frac = np.where(S['n_win'] >= 4, S['cons_win']/np.maximum(S['n_win'], 1), np.nan); go3 = S['route1'] | S['route2']
        pf = np.full(int(S['idx'].max()) + 1, np.nan); pf[S['idx'][go3]] = frac[go3]; prev = np.zeros(int(S['idx'].max()) + 1, bool); prev[S['idx'][go3 & (S['r3'] != 1)]] = True
        P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'prior_height_m', 'kind', 'building'])
        for b in sel:
            g = gsel[b]; o = out[b]; o['g_xyz'] = gxyz[g]; o['g_case'] = gc[g]; o['g_lost'] = lab[g]
            m = np.flatnonzero((P['building'] == b) & np.isfinite(P['prior_height_m']) & np.isfinite(P['normal']).all(1)); o['p_base'] = (P['centre'][m] + P['prior_height_m'][m][:, None]*P['normal'][m]).astype(np.float32); o['p_kind'] = P['kind'][m]; o['p_normal'] = P['normal'][m].astype(np.float32)
        for plan, tag in [(JUD, 'j'), (IMG, 'i'), (PRI, 'p')]:
            pc = loadz(JR/'pieces'/f'{prior}__{plan}.npz'); z = np.load(JR/'eval_v2'/f'{prior}__{plan}.npz', mmap_mode='r'); piece = np.asarray(z['t_piece']); dist = np.asarray(z['t_dist']); case = np.asarray(z['t_case']); obs = np.load(J11.OD/f'10__{prior}__{plan}.npz')['obs05']
            meas = obs & (case != 5) & np.isfinite(dist); del obs, case; gd = np.asarray(z['g_dist'])
            bix = pd.Series(pc['building']).map({b: i for i, b in enumerate(sel)}).fillna(-1).astype(np.int32).to_numpy(); rowb = bix[piece]
            for bi_, b in enumerate(sel):
                o = out[b]; ids = np.flatnonzero(bix == bi_); rr = np.flatnonzero(rowb == bi_); loc = np.searchsorted(ids, piece[rr]); assert np.array_equal(ids[loc], piece[rr]); mm = meas[rr]; dd = np.nan_to_num(dist[rr], nan=np.inf)
                o[f'{tag}_nmeas'] = np.bincount(loc, weights=mm, minlength=len(ids)); o[f'{tag}_ok015'] = np.bincount(loc, weights=mm & (dd <= .15), minlength=len(ids)); o[f'{tag}_ok030'] = np.bincount(loc, weights=mm & (dd <= .30), minlength=len(ids))
                o[f'{tag}_dmean'] = np.bincount(loc, weights=np.where(mm, dd, 0), minlength=len(ids))/np.maximum(o[f'{tag}_nmeas'], 1)
                for k in ['c', 'n', 'kind', 'judg', 'case', 'sigma', 'branch', 'patch']:
                    if k in pc: o[f'{tag}_{k}'] = pc[k][ids]
                if f'{tag}_patch' in o: pt = o[f'{tag}_patch']; inr = (pt >= 0) & (pt < len(pf)); o[f'{tag}_ratio'] = np.where(inr, pf[np.clip(pt, 0, len(pf) - 1)], np.nan); o[f'{tag}_reverted'] = inr & prev[np.clip(pt, 0, len(pf) - 1)]
                o[f'g_d{tag}'] = gd[gsel[b]]
            del piece, dist, meas, gd, z, rowb; print('PLAN', prior, plan, round(T.s()), flush=True)
        # 영상 점
        for b in sel:
            o = out[b]; X = o['g_xyz'].astype(np.float64); lo, hi = X.min(0) - 2, X.max(0) + 2; parts_ = []
            for t in Bf[b]['tiles']:
                f = Path(str(inp('image_points', tile=t)))
                if not f.exists(): continue
                Y = np.load(f).astype(np.float64); Y = Y[((Y >= lo) & (Y <= hi)).all(1)]; parts_.append(Y)
            o['img_xyz'] = (np.concatenate(parts_) if parts_ else np.zeros((0, 3))).astype(np.float32)
            savez(FD/f'{b}__{prior}.npz', lost_names=np.array(lnames), **o)
        print('SAVED', prior, round(T.s()), flush=True)
    jprogress(f'묶음 하2 그림 재료(건물 {len(sel)}) 끝, {T.s():.0f} s')
def t48():
    T = Timer(); L = np.load(HD/'lost_ALS.npz'); th = np.load(JR/'eval_v6'/'thin_10.npz'); keep = th['keep_0050']; X = th['xyz']; gb = np.load(HD/'gt_building.npz')['building']
    zj = np.load(JR/'eval_v2'/f'ALS__{JUD}.npz', mmap_mode='r'); dj = np.nan_to_num(np.asarray(zj['g_dist']), nan=np.inf); gk = np.asarray(zj['g_kind']); del zj
    unc = np.flatnonzero(keep & (gk == 2) & (dj > .15) & (gb != '')); lab = np.full(len(keep), -1, np.int16); lab[L['row']] = L['label']; names = [short(s) for s in L['names']] + ['영상 단독도 못 덮음']
    li = np.where(lab[unc] >= 0, lab[unc], len(names) - 1); sn = np.array(names)[li]
    # 영상 단독이 덮은 점 가운데 0.15 m 에서 잃은 점만 단계가 있음(0.30 m 에서만 잃은 점 = 단계 있으나 0.15 m 에서는 영상 단독도 못 덮음)
    zi = np.load(JR/'eval_v2'/f'ALS__{IMG}.npz', mmap_mode='r'); di = np.nan_to_num(np.asarray(zi['g_dist'])[unc], nan=np.inf); del zi; sn[di > .15] = '영상 단독도 못 덮음'
    rows = []; comp_all = []
    for b in np.unique(gb[unc]):
        q = np.flatnonzero(gb[unc] == b); k = np.floor(X[unc[q]].astype(np.float64)/CELL).astype(np.int64); uk, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.ravel()
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        pr_ = cKDTree(uk.astype(np.float64)).query_pairs(np.sqrt(3) + 1e-6, output_type='ndarray').reshape(-1, 2)
        _, root = connected_components(coo_matrix((np.ones(len(pr_)), (pr_[:, 0], pr_[:, 1])), shape=(len(uk), len(uk))), directed=False)
        comp = root[inv]
        for cid in np.unique(comp):
            mm = comp == cid; st = pd.Series(sn[q][mm]).value_counts(); comp_all.append(dict(building=b, points=int(mm.sum()), area_m2=mm.sum()*AG, top_stage=st.index[0], top_stage_pct=100*st.iloc[0]/mm.sum()))
    dc = pd.DataFrame(comp_all); a = dc.area_m2.to_numpy(); edges = [0] + SB_ + [np.inf]
    r = dict(uncovered_m2=a.sum(), clumps=len(a), **{f'area_p{p:02d}_m2': v for p, v in zip(PCT, np.percentile(a, PCT))})
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (a > lo) & (a <= hi) if lo > 0 else (a <= hi); nm = f'{lo:g}–{hi:g} m²' if np.isfinite(hi) else f'{lo:g} m² 넘음'; r[f'{nm} 덩어리 수'] = int(m.sum()); r[f'{nm} 넓이 m²'] = a[m].sum(); r[f'{nm} 넓이 %'] = 100*a[m].sum()/a.sum()
    rows.append(r); rs = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (a > lo) & (a <= hi) if lo > 0 else (a <= hi); nm = f'{lo:g}–{hi:g} m²' if np.isfinite(hi) else f'{lo:g} m² 넘음'
        for s_, g in dc[m].groupby('top_stage'): rs.append(dict(size_bin=nm, top_stage=s_, clumps=len(g), area_m2=g.area_m2.sum(), pct_of_bin_area=100*g.area_m2.sum()/max(a[m].sum(), 1e-9)))
    write(SUB, 't48_wall_gap_size', pd.DataFrame(rows), f'항공 LiDAR 벽, 판단 판(설정 1), 0.15 m. 판단이 덮지 못한 솎은 참값 벽 점을 {CELL} m 정육면체 칸으로 묶고 이웃 칸(26 이웃)끼리 이은 덩어리(건물마다). 넓이 = 점 x 0.0025 m². 백분위 = 덩어리 넓이 분포')
    write(SUB, 't48_wall_gap_stage', pd.DataFrame(rs), '같은 덩어리를 크기 구간 x 덩어리 안에서 가장 많이 걸린 단계(덧붙임 6 t44 단계; 영상 단독도 못 덮음 = 0.15 m 에서 영상 단독도 덮지 못한 점)로 나눔')
    savez(HD/'t48_clumps.npz', building=dc.building.to_numpy().astype(str), area=a, top=dc.top_stage.to_numpy().astype(str)); jprogress(f'묶음 하2 t48 끝: 덩어리 {len(a)}, {T.s():.0f} s'); print('T48', r, flush=True)
if __name__ == '__main__':
    for n in sys.argv[1:] or ['lost', 'extract', 't48']: globals()[n]()
