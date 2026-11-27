"""2.3 갈래 나: 영상 표본점(참값 읽지 않음). 구역마다
  범위(범위 건물 LoD2 패치 중심 XY 5 m 안, 구역 자기 칸) 영상 점 -> 0.25 m 복셀 표본점 -> 법선(evcols pca 0.5 m, 10점 이상, 카메라 쪽 +), 지붕(위 성분 > 0.5)/벽
  -> ⓐ LoD2: 축과 LoD2 패치 정사각형의 교점(jrtool comp), 항공 LiDAR: 원통 안 항공 LiDAR 점(jrtool cyl) -> 고리(JUDGECHECK-v2 ring_kernel, 필요한 표본점만)
  -> u_M(고리, 없으면 C), L, 설명됨 -> ⓑ 땅 위 높이·고리 흩어짐 -> ③(cylids 시작 점, judgevis fuse) -> 목표(±0.15 m 평균).
-> /out/jr/branchb/<구역>.npz. 사용: run.sh j3_branchb.py [구역 ...]"""
from jr_common import *
import multiprocessing as mp
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent/'inherited'))
J = jcfg(); BB = J['branch_b']; ADD = os.environ.get('JR_PART') == 'add'; OD = JR/('branchb_add' if ADD else 'branchb'); OD.mkdir(parents=True, exist_ok=True)
RAD = {1: .075, 2: .125}; HL = {1: 10., 2: 5.}
K = None
def ring_chunk(ids): return [(int(i), K.one_patch(int(i))[1.5]) for i in ids]
def scope():
    """JR_PART=add 이면 1절에서 더한 건물만(출력 branchb_add), 아니면 10동."""
    if not ADD: return dict(buildings(JS))
    add = json.loads((JR/'cases_added.json').read_text())['added']; Bf = buildings('full'); return {b: Bf[b] for b in add}
def main(only=None):
    global K
    T = Timer(); B = scope(); Bf = buildings('full'); cams = train_cameras(); ct = cKDTree(cams); D_ = dtm()
    P = {p: loadz(inp('patches', prior=p), ['centre', 'normal', 'tangent1', 'prior_height_m', 'kind', 'building', 'place', 'sigma_P', 'sigma_W', 'r_m']) for p in PRIORS}
    fin = {p: np.isin(P[p]['building'], list(Bf)) & np.isfinite(P[p]['prior_height_m']) & np.isfinite(P[p]['normal']).all(1) for p in PRIORS}
    base = {p: P[p]['centre'] + np.nan_to_num(P[p]['prior_height_m'])[:, None]*np.nan_to_num(P[p]['normal']) for p in PRIORS}
    bl = sorted(B); sm = np.flatnonzero(np.isin(P['LoD2']['building'], bl)); stree = cKDTree(P['LoD2']['centre'][sm, :2]); sb = np.array([bl.index(b) for b in P['LoD2']['building'][sm]], np.int16)
    am = np.flatnonzero(fin['ALS']); atree = cKDTree(P['ALS']['centre'][am])
    amed = {b: (np.nanmedian(P['ALS']['sigma_W'][am][P['ALS']['building'][am] == b]), np.nanmedian(P['ALS']['r_m'][am][P['ALS']['building'][am] == b])) for b in bl}
    shift = {b: np.array(Bf[b].get('als_shift_m', [0, 0, 0]), float) for b in bl}
    tiles = sorted({t for b in bl for t in B[b]['tiles']}) if not only else only
    import ring_kernel as RK; K = RK; K.U.R_ID.update({1.5: 1})
    FAST = os.environ.get('RING_FAST') == '1'
    if FAST: import j3r_fast as RF; RF.patch()  # 고리 LMedS 고르기만 C++(같은 답, j3r_ring_check.py 로 확인)
    for t in tiles:
        f = OD/f'{t}.npz'
        if f.exists(): continue
        t0 = T.s(); rec = dict(tile=t); fx = WI/'points'/t/'mvs_a_xyz.npy'; Xm = np.load(fx, mmap_mode='r'); x0, x1, y0, y1 = tile_core(t); sel = []
        for s in range(0, len(Xm), 20_000_000):
            q = np.asarray(Xm[s:s+20_000_000], np.float64); m = (q[:, 0] >= x0) & (q[:, 0] < x1) & (q[:, 1] >= y0) & (q[:, 1] < y1); ii = np.flatnonzero(m)
            if len(ii): d, _ = stree.query(q[ii, :2], distance_upper_bound=5.0, workers=24); sel.append(ii[np.isfinite(d)] + s)
        sel = np.concatenate(sel) if sel else np.zeros(0, np.int64); rec['range_points'] = int(len(sel))
        if not len(sel): savez(f, n=np.zeros(0)); continue
        Q = np.asarray(Xm[sel], np.float64); first, cnt = voxel_pick(Q, BB['voxel_m'][0]); S = Q[first]; rec['samples'] = int(len(S)); del Q
        pc = run('pca', fx, S, f'jrpca_{t}'); ok = pc[:, 0] >= BB['normal']['min_points'][0]; rec['no_normal'] = int((~ok).sum()); S = S[ok]; nr = pc[ok, 1:4]
        sv = np.asarray(np.load(WI/'points'/t/'mvs_a_view.npy', mmap_mode='r')[sel[first][ok]]).astype(np.int64); assert sv.max() < len(cams); sg = np.sign(np.einsum('ij,ij->i', cams[sv] - S, nr)); sg[sg == 0] = 1; nr = nr*sg[:, None]; kind = np.where(nr[:, 2] > 0.5, 1, 2).astype(np.int8)
        _, j = stree.query(S[:, :2]); bidx = sb[j]; bname = np.array(bl)[bidx]; hag = S[:, 2] - ground_at(S[:, :2], D_); N = len(S); rad = np.where(kind == 1, RAD[1], RAD[2]); H = np.where(kind == 1, HL[1], HL[2])
        out = dict(view=sv, xyz=S, normal=nr, kind=kind, bidx=bidx, hag=hag, buildings=np.array(bl))
        lo, hi = S.min(0) - 12, S.max(0) + 12
        # ⓐ LoD2
        lm = np.flatnonzero(fin['LoD2'] & (P['LoD2']['centre'] >= lo).all(1) & (P['LoD2']['centre'] <= hi).all(1))
        ol = jr('comp', base['LoD2'][lm], np.c_[S, nr, np.full(N, 1e-6), H, np.full(N, -2.), np.full(N, .125)], np.c_[P['LoD2']['normal'][lm], P['LoD2']['tangent1'][lm]]); out['LoD2_dP_any_face'] = ol[:, 0]
        o = jr('comp', base['LoD2'][lm], np.c_[S, nr, np.full(N, 1e-6), H, np.full(N, np.cos(np.deg2rad(45.))), np.full(N, .125)], np.c_[P['LoD2']['normal'][lm], P['LoD2']['tangent1'][lm]])
        pi = np.where(o[:, 1] >= 0, lm[np.maximum(o[:, 1], 0).astype(np.int64)], -1); out['LoD2_dP'] = o[:, 0]; out['LoD2_patch'] = pi; g = pi >= 0
        for k in ['sigma_P', 'sigma_W', 'r_m']: v = np.full(N, np.nan); v[g] = P['LoD2'][k][pi[g]]; out[f'LoD2_{k}'] = v
        # ⓐ 항공 LiDAR
        A = np.load(WI/'points'/t/'als_xyz.npy').astype(np.float64); sh = np.array([shift[b] for b in bname]); oa = jr('cyl', A, np.c_[S - sh, nr, rad, H, np.full(N, .15)])
        hasA = oa[:, 0] >= 4; out['ALS_n'] = oa[:, 0]; out['ALS_dP'] = np.where(hasA, oa[:, 1], np.nan); out['ALS_sigma_P'] = np.where(hasA, oa[:, 2], np.nan)
        d, j = atree.query(S, distance_upper_bound=1.0); gj = np.isfinite(d); pj = np.where(gj, am[np.minimum(j, len(am)-1)], -1); out['ALS_patch'] = pj
        out['ALS_sigma_W'] = np.where(gj, P['ALS']['sigma_W'][np.maximum(pj, 0)], [amed[b][0] for b in bname]); out['ALS_r_m'] = np.where(gj, P['ALS']['r_m'][np.maximum(pj, 0)], [amed[b][1] for b in bname])
        need = np.zeros(N, bool)
        for p in PRIORS:
            dP = out[f'{p}_dP']; L0 = 1.96*(np.sqrt(out[f'{p}_sigma_P']**2 + out[f'{p}_sigma_W']**2) + np.abs(out[f'{p}_r_m'])); e0 = np.isfinite(dP) & np.isfinite(L0) & (np.abs(dP) <= L0); out[f'{p}_explained0'] = e0; need |= ~e0
        rec['ring_needed'] = int(need.sum())
        # 영상 원통(C·목표)
        Xa = np.load(fx); Xa = Xa[((Xa[:, :2] >= lo[:2]) & (Xa[:, :2] <= hi[:2])).all(1)].astype(np.float64); oc = jr('cyl', Xa, np.c_[S, nr, rad, H, np.full(N, .15)]); del Xa
        out['img_n'] = oc[:, 0]; out['uC'] = np.where(oc[:, 0] >= 4, oc[:, 2], np.nan); out['target'] = S + np.nan_to_num(oc[:, 4])[:, None]*nr; out['target_n'] = oc[:, 3]
        # 고리
        st = np.full(N, -1, np.int8); ru = np.full(N, np.nan); rs = np.full(N, np.nan); ids = np.flatnonzero(need)
        if len(ids):
            X = np.load(fx).astype(np.float64); V = np.load(WI/'points'/t/'mvs_a_view.npy'); Kk = np.load(WI/'points'/t/'mvs_a_key.npy')
            K.G.clear(); K.G.update(X=X, V=V, data='mvs_a', site=t, gt=None, radii=[1.5], pset='LoD2', c=S, n=nr, roof=kind == 1, original_index=np.arange(N))
            K.G['tree'] = cKDTree(X, leafsize=32, balanced_tree=False, compact_nodes=False); K.G['levels'] = {}
            for k in range(1, 6):
                nk = int(np.searchsorted(Kk, 4.0 ** -k))
                if nk < 1000: break
                K.G['levels'][k] = (nk, cKDTree(X[:nk], leafsize=32, balanced_tree=False, compact_nodes=False))
            del V, Kk; t1 = T.s()
            with mp.get_context('fork').Pool(int(os.environ.get('JR_WORKERS', '24'))) as pool:
                for res in pool.imap_unordered(ring_chunk, [ids[i:i+200] for i in range(0, len(ids), 200)]):
                    for i, r in res:
                        st[i] = r['status']
                        if r['status'] == 0: ru[i] = r['u']; rs[i] = r['s']
            K.G.clear(); del X; rec['ring_seconds'] = round(T.s() - t1); rec['ring_fast'] = FAST
        out.update(ring_status=st, ring_u=ru, ring_s=rs)
        uM = np.where(st == 0, ru, out['uC']); out['uM'] = uM; out['uM_src'] = np.where(st == 0, 0, np.where(np.isfinite(out['uC']), 1, -1)).astype(np.int8)
        cand_any = np.zeros(N, bool)
        for p in PRIORS:
            dP = out[f'{p}_dP']; L = 1.96*(np.sqrt(uM**2 + out[f'{p}_sigma_P']**2 + out[f'{p}_sigma_W']**2) + np.abs(out[f'{p}_r_m'])); has = np.isfinite(dP)
            ex = (has & np.isfinite(L) & (np.abs(dP) <= L)) | out[f'{p}_explained0']; out[f'{p}_L'] = L; out[f'{p}_has'] = has; out[f'{p}_explained'] = ex; out[f'{p}_L_none'] = has & ~np.isfinite(L) & ~ex
            assert not (out[f'{p}_explained0'] & ~ex).any(); cand_any |= ~ex
        loose = cand_any & (hag >= min(J['branch_b']['building_face']['sensitivity']['height_m'])) & (st == 0) & (rs <= max(J['branch_b']['building_face']['sensitivity']['flat_nmad_m']))
        # ③
        i3 = np.flatnonzero(loose); cons = np.full(N, np.nan)
        if len(i3):
            o3, pr = run_ids(fx, np.c_[S[i3], nr[i3], rad[i3], H[i3]], f'jrids_{t}')
            vw = np.load(inp('image_point_view', tile=t), mmap_mode='r'); px = np.load(inp('image_point_pixel', tile=t), mmap_mode='r')
            starts = np.c_[np.asarray(vw[pr[:, 1]]).astype(np.int32), np.asarray(px[pr[:, 1]]).astype(np.int32)] if len(pr) else np.zeros((0, 2), np.int32)
            cc, tot, nu = fuse(starts, pr[:, 0].astype(np.int64), len(i3), f'b_{t}'); cons[i3] = cc; rec['fuse_pixels'] = nu
        out['cons'] = cons; rec['step3'] = int(len(i3)); rec['seconds'] = round(T.s() - t0)
        savez(f, **out); jprogress(f'갈래 나 {t}: {rec}'); print('BB', rec, flush=True)
if __name__ == '__main__': main(sys.argv[1:] or None)
