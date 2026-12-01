"""덧붙임 2 그림: 5.5 정성 그림 두 동(탐지 결과·깊이 목표 거리·원통 안 표준편차 지도·단면·영상 조각), 5.4 첫째 확인(LoD2 벽 'MVS 점이 없음' 사전 정보 값 조각의 채점에서 닿은 기준 자료 점, 건물 둘 단면).
기준 자료는 거리 색칠·단면 겹치기·5.4 확인에만. 카메라·영상 조각 코드는 PHD-MAIN-JUDGEREV-v1 j58c_ha2_figs.py 의 cams·proj·photo 를 복사(값 바꾸지 않음). 사용: run2.sh g7_figs.py [cases check54]"""
from g_common import *
import pandas as pd
from scipy.spatial import cKDTree
import g5_score as G5
D7 = G5.D7
import d3_stage1 as D3
sys.path.insert(0, '/repo/scripts/phd/main_judgeeval_v1'); import g3_prep_cams as G3
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
fm.fontManager.addfont('/fonts/NotoSansCJK-Regular.ttc'); plt.rcParams['font.family'] = fm.FontProperties(fname='/fonts/NotoSansCJK-Regular.ttc').get_name(); plt.rcParams['font.size'] = 7
FD = FG/SUB2; FD.mkdir(parents=True, exist_ok=True); DETS = ['유의한 변화 없음', '유의한 변화 있음', 'MVS 점이 없음', '사전 정보가 없음']; DC = {DETS[0]: '#4C72B0', DETS[1]: '#DD8452', DETS[2]: '#55A868', DETS[3]: '#8172B3'}
# ---- 카메라(복사: j58c_ha2_figs.py)
_CAM = {}
def cams():
    if not _CAM:
        IB = G3.images_bin(inp('cameras_sparse')/'images.bin'); names = [n for n in json.loads(inp('image_split').read_text())['train'] if n in IB]
        import struct
        with (inp('cameras_sparse')/'cameras.bin').open('rb') as f:
            f.read(8); _, model, w, h = struct.unpack('<iiQQ', f.read(24)); fx, fy, cx, cy = struct.unpack('<4d', f.read(32))
        assert model == 1, ('카메라 모형이 PINHOLE 이 아님', model)
        R = np.array([D3.rotation(IB[n][0]) for n in names]); t = np.array([IB[n][1] for n in names]); Cc = -np.einsum('kji,kj->ki', R, t)
        _CAM.update(names=names, R=R, t=t, C=Cc, K=(fx, fy, cx, cy), W=w, H=h)
    return _CAM
def proj(X):
    c = cams(); Xc = np.einsum('kij,nj->kni', c['R'], X) + c['t'][:, None, :]; fx, fy, cx, cy = c['K']
    z = Xc[..., 2]; u = fx*Xc[..., 0]/z + cx; v = fy*Xc[..., 1]/z + cy; return u, v, z
def photo(ax, X0, n0, half, title=''):
    c = cams(); n0 = n0/np.linalg.norm(n0); a = np.cross(n0, [0, 0, 1.]) if abs(n0[2]) < .9 else np.array([1., 0, 0]); a /= np.linalg.norm(a); b = np.cross(n0, a)
    corners = np.array([X0 + half*(sa*a + sb*b) for sa in (-1, 1) for sb in (-1, 1)] + [X0]); u, v, z = proj(corners)
    inside = (z > 0).all(1) & (u >= 0).all(1) & (u < c['W']).all(1) & (v >= 0).all(1) & (v < c['H']).all(1)
    d = c['C'] - X0; cos = (d @ n0)/np.linalg.norm(d, axis=1); cos[~inside] = -2; k = int(np.argmax(cos))
    if cos[k] < -1: ax.text(.5, .5, '자리를 다 담은 영상 없음', ha='center', transform=ax.transAxes); ax.axis('off'); return dict(image=None)
    from PIL import Image
    im = np.asarray(Image.open(Path(str(inp('cameras_sparse'))).parent/'images'/c['names'][k]).convert('RGB')); x0, x1 = int(max(u[k].min() - 10, 0)), int(min(u[k].max() + 10, c['W'])); y0, y1 = int(max(v[k].min() - 10, 0)), int(min(v[k].max() + 10, c['H']))
    ax.imshow(im[y0:y1, x0:x1]); ax.set_xticks([]); ax.set_yticks([]); ax.set_title(title or '영상 조각', fontsize=6); ax.set_xlabel(f'{c["names"][k]} · 정면 코사인 {cos[k]:.2f}', fontsize=4.5)
    return dict(image=c['names'][k], cos=float(cos[k]), crop_px=[x0, y0, x1, y1])
def refined_region(tiles, keepfn):
    X, T, L = D3.load_region(tiles, keepfn); k = ~is_removed(tkey(T, L)); return X[k]
def cases():
    SB, B = D7.sites_of_scope(); S = pd.read_csv(OUT/'surfaces'/SUB2/'surfaces_LoD2.csv.gz', low_memory=False); Dz = loadz(JD/'detect_LoD2.npz', ['core', 'patch', 'normal']); N = len(Dz['patch'])
    z = loadz(JC2/'eval'/'LoD2__새 판단.npz', ['t_dist', 't_obs05', 't_case', 't_piece']); pc = loadz(JC2/'pieces'/'LoD2__새 판단.npz', ['building', 'c', 'surf'])
    mA = z['t_obs05'] & (z['t_case'] != 5) & np.isfinite(z['t_dist']); tb = pc['building'][z['t_piece']]; Ab = {}
    for b in sorted(set(S.building)):
        m = mA & (tb == b); Ab[b] = 100*(z['t_dist'][m] <= .15).mean() if m.any() else np.nan
    order = sorted([b for b in Ab if np.isfinite(Ab[b])], key=lambda b: Ab[b]); bmed = order[len(order)//2]
    P = S[(S.source == '사전 정보 국소 표면') & (S.detection == DETS[1])]; ch = P.groupby('building').apply(lambda g: np.nansum(g.area_m2*g['target_dist_m|새 판단'])/max(g.area_m2[np.isfinite(g['target_dist_m|새 판단'])].sum(), 1e-9)); bmax = ch.drop(bmed, errors='ignore').idxmax()
    why = {bmed: f'새 판단 정확성(0.15 m, 건물 목표 점)이 10동 가운데 중앙({Ab[bmed]:.1f} %)', bmax: f"'유의한 변화 있음' 깊이 목표 거리 평균이 가장 큼({ch[bmax]:.3f} m)"}
    for b, reason in why.items():
        s = S[(S.building == b) & (S.source == '사전 정보 국소 표면')]; rows = s.surface.to_numpy(); ridx = np.searchsorted(Dz['patch'], rows) if np.all(np.diff(Dz['patch']) >= 0) else np.array([np.flatnonzero(Dz['patch'] == r)[0] for r in rows])
        xy = Dz['core'][ridx, :2]
        fig = plt.figure(figsize=(13, 8)); a1 = fig.add_subplot(2, 4, 1); a2 = fig.add_subplot(2, 4, 2); a4 = fig.add_subplot(2, 4, 3); a5 = fig.add_subplot(2, 4, 4); a3 = fig.add_subplot(2, 1, 2)
        for dn in DETS[:3]:
            m = (s.detection == dn).to_numpy(); a1.scatter(xy[m, 0], xy[m, 1], s=.3, c=DC[dn], lw=0, label=dn, rasterized=True)
        a1.set_aspect('equal'); a1.legend(fontsize=5, markerscale=10); a1.set_title('탐지 결과(사전 정보 국소 표면)')
        d = s['target_dist_m|새 판단'].to_numpy(); sc = a2.scatter(xy[:, 0], xy[:, 1], s=.3, c=np.clip(d, 0, 1), cmap='magma_r', vmin=0, vmax=1, lw=0, rasterized=True); plt.colorbar(sc, ax=a2, label='깊이 목표 거리 (m, 1 m 자름)', shrink=.7); a2.set_aspect('equal'); a2.set_title('새 판단 깊이 목표의 거리(기준 자료)')
        sm = s.s_mvs_m.to_numpy(); fm_ = np.isfinite(sm); a4.scatter(xy[~fm_, 0], xy[~fm_, 1], s=.3, c='#DDDDDD', lw=0, rasterized=True, label='s_MVS 없음(점 4개 미만)'); sc = a4.scatter(xy[fm_, 0], xy[fm_, 1], s=.3, c=np.clip(sm[fm_], 0, .5), cmap='viridis', vmin=0, vmax=.5, lw=0, rasterized=True)
        plt.colorbar(sc, ax=a4, label='s_MVS (m, 0.5 m 자름)', shrink=.7); a4.set_aspect('equal'); a4.legend(fontsize=5, markerscale=10, loc='lower left'); a4.set_title('원통 안 MVS 점 법선 방향 표준편차')
        k = np.nanargmax(np.where(np.isfinite(d), d, -1)); y0 = Dz['core'][ridx[k], 1]; sel = np.abs(Dz['core'][ridx, 1] - y0) <= .125
        x0, x1 = xy[sel, 0].min() - 3, xy[sel, 0].max() + 3; cz = Dz['core'][ridx[sel], 2]
        pinfo = photo(a5, Dz['core'][ridx[k]], Dz['normal'][ridx[k]], 3.0, f'영상 조각(단면이 지나는 국소 표면 둘레 6 m)')
        X = refined_region(B[b]['tiles'], lambda q: (np.abs(q[:, 1] - y0) <= .25) & (q[:, 0] >= x0) & (q[:, 0] <= x1)); G = np.concatenate([np.load(WI/'points'/t/'gt_xyz.npy') for t in B[b]['tiles']]).astype(np.float64); G = G[(np.abs(G[:, 1] - y0) <= .25) & (G[:, 0] >= x0) & (G[:, 0] <= x1)]
        pm = np.isin(pc['surf'], ridx[sel])
        a3.scatter(X[:, 0], X[:, 2], s=.2, c='#999999', lw=0, label='정제된 MVS 점', rasterized=True); a3.scatter(G[:, 0], G[:, 2], s=.2, c='k', lw=0, label='기준 자료', rasterized=True)
        a3.scatter(Dz['core'][ridx[sel], 0], cz, s=3, c='#55A868', label='사전 정보(국소 표면 핵심점)'); a3.scatter(pc['c'][pm, 0], pc['c'][pm, 2], s=3, c='#A8202E', label='깊이 목표(새 판단)')
        a3.set_xlim(x0, x1); a3.set_ylim(cz.min() - 5, cz.max() + 5); a3.set_aspect('equal'); a3.legend(fontsize=6, markerscale=4, loc='upper left', bbox_to_anchor=(1.01, 1)); a3.set_title(f'단면 y = {y0:.2f} ± 0.25 m(이 건물 거리가 가장 큰 국소 표면을 지남)'); a3.set_xlabel('x (m)'); a3.set_ylabel('높이 z (m)')
        fig.suptitle(f'LoD2 {b}: {reason}'); fig.text(.01, .005, '기준 자료는 색칠·겹치기에만. 영상 조각 = 그 국소 표면을 가장 정면에 가깝게 본 학습 영상 한 장.', fontsize=6); fig.tight_layout(rect=(0, .02, 1, .97))
        fn = f'case_{b}'; fig.savefig(FD/f'{fn}.png', dpi=200); plt.close(fig); dump(FD/f'{fn}.json', dict(at=now(), building=b, reason=reason, section_y=float(y0), photo=pinfo, building_accuracy_015=Ab)); print('FIG', fn, flush=True)
def check54():
    """LoD2 벽 'MVS 점이 없음' 국소 표면의 사전 정보 값 조각(새 판단 조각 = 사전 정보 값)에서 채점이 닿은 기준 자료 점: 채점 원통(반지름 r_g 벽, 앞뒤 5 m, 법선 |cos| ≥ 채점 기준) 안에서 |t| 가 가장 작은 점(d7·jrtool acc 와 같은 규칙)."""
    SB, B = D7.sites_of_scope(); S = pd.read_csv(OUT/'surfaces'/SUB2/'surfaces_LoD2.csv.gz', low_memory=False); Dz = loadz(JD/'detect_LoD2.npz', ['core', 'patch', 'normal', 'patch_normal', 'tangent1']); pidx = {p: i for i, p in enumerate(Dz['patch'])}
    W = S[(S.source == '사전 정보 국소 표면') & (S.surface_kind == '벽') & (S.detection == DETS[2]) & np.isfinite(S['target_dist_m|새 판단'])]
    top = W.groupby('building').area_m2.sum().sort_values(ascending=False).index[:2].tolist(); rows = []; pcs = loadz(JC2/'pieces'/'LoD2__새 판단.npz', ['c', 'n', 't1', 'surf'])
    for b in top:
        site = [s for s, bl in SB.items() if b in bl][0]; Gs = D7.gt_site(SB[site], B); vv = D7.v2_site(Gs); rg = vv['rg'][2]; Xg = Gs['xyz'].astype(np.float64); Ng = Gs['normal'].astype(np.float64); bn = Gs['bname']; tr = cKDTree(Xg)
        w = W[W.building == b]; ii = np.array([pidx[p] for p in w.surface]); pm = {s_: j for j, s_ in enumerate(pcs['surf']) if s_ >= 0}
        hit = []
        for i in ii:
            if i not in pm: continue
            j = pm[i]; c = pcs['c'][j]; n = pcs['n'][j]; P_, _ = D7.expand(dict(c=c[None], n=n[None], t1=pcs['t1'][j][None]))
            best = (np.inf, -1, np.nan)
            for p in P_:
                cand = tr.query_ball_point(p, np.hypot(5., rg))
                if not cand: continue
                cand = np.array(cand); dv = Xg[cand] - p; t = dv @ n; lat = np.linalg.norm(dv - t[:, None]*n, axis=1); ok = (np.abs(t) <= 5.) & (lat <= rg) & (np.abs(Ng[cand] @ n) >= D7.COS)
                if ok.any():
                    q = np.argmin(np.where(ok, np.abs(t), np.inf))
                    if abs(t[q]) < abs(best[0]): best = (t[q], cand[q], lat[q])
            if best[1] >= 0:
                g = best[1]; hit.append(dict(building=b, surface=int(Dz['patch'][i]), score_dist_m=float(w.loc[w.surface == Dz['patch'][i], 'target_dist_m|새 판단'].iloc[0]), hit_t_m=float(best[0]), hit_lateral_m=float(best[2]),
                                       hit_point_building=str(bn[g]) or '(건물 점 아님)', hit_same_building=bool(bn[g] == b), hit_normal_cos=float(abs(Ng[g] @ n)), hit_point_z_minus_piece_z_m=float(Xg[g, 2] - c[2]), hit_xyz=Xg[g].tolist(), piece_c=c.tolist(), piece_n=n.tolist()))
        H = pd.DataFrame(hit); H.to_csv(TD/SUB2/f'check54_hits_{b}.csv', index=False)
        rows.append(dict(building=b, surfaces=len(w), area_m2=w.area_m2.sum(), measured=len(H), dist_median_m=float(H.score_dist_m.median()) if len(H) else np.nan, hit_same_building_pct=100*H.hit_same_building.mean() if len(H) else np.nan,
                         hit_other_building_or_none_pct=100*(~H.hit_same_building).mean() if len(H) else np.nan, hit_normal_cos_median=float(H.hit_normal_cos.median()) if len(H) else np.nan, hit_dz_median_m=float(H.hit_point_z_minus_piece_z_m.median()) if len(H) else np.nan))
        # 단면: 거리가 중앙값에 가장 가까운 국소 표면을 지나는 수평 띠(높이 ± 0.25 m), 위에서 봄
        k = int(np.argmin(np.abs(H.score_dist_m - H.score_dist_m.median()))); c = np.array(H.piece_c[k]); n = np.array(H.piece_n[k]); hx = np.array(H.hit_xyz[k]); R_ = 8.
        mG = (np.abs(Xg[:, 2] - c[2]) <= .25) & (np.abs(Xg[:, 0] - c[0]) <= R_) & (np.abs(Xg[:, 1] - c[1]) <= R_)
        X = refined_region(B[b]['tiles'], lambda q: (np.abs(q[:, 2] - c[2]) <= .25) & (np.abs(q[:, 0] - c[0]) <= R_) & (np.abs(q[:, 1] - c[1]) <= R_))
        same = ws = W[W.building == b]; wi = np.array([pidx[p] for p in same.surface]); cw = Dz['core'][wi]; mw = (np.abs(cw[:, 2] - c[2]) <= .5) & (np.abs(cw[:, 0] - c[0]) <= R_) & (np.abs(cw[:, 1] - c[1]) <= R_)
        fig, ax = plt.subplots(figsize=(6.5, 6)); ax.scatter(X[:, 0], X[:, 1], s=.3, c='#BBBBBB', lw=0, label='정제된 MVS 점', rasterized=True); ax.scatter(Xg[mG, 0], Xg[mG, 1], s=.5, c=np.where(bn[mG] == b, '#000000', '#1f77b4'), lw=0, label='기준 자료(검정 = 이 건물, 파랑 = 다른 건물·지면)', rasterized=True)
        ax.scatter(cw[mw, 0], cw[mw, 1], s=4, c='#55A868', label='MVS 점이 없음 벽 국소 표면(사전 정보 값)'); ax.scatter([c[0]], [c[1]], s=40, marker='x', c='#A8202E', label='고른 조각'); ax.scatter([hx[0]], [hx[1]], s=40, marker='o', facecolor='none', edgecolor='#A8202E', label='채점이 닿은 기준 자료 점')
        ax.annotate('', xy=c[:2] + 2*n[:2], xytext=c[:2], arrowprops=dict(arrowstyle='->', color='#A8202E')); ax.set_aspect('equal'); ax.legend(fontsize=5, loc='upper left', bbox_to_anchor=(1.01, 1))
        ax.set_title(f'LoD2 {b}: 높이 {c[2]:.2f} ± 0.25 m 수평 띠(위에서 봄)\n조각 채점 거리 {H.score_dist_m[k]:.2f} m, 닿은 점 t = {H.hit_t_m[k]:.2f} m, 같은 건물 = {H.hit_same_building[k]}, |법선 cos| = {H.hit_normal_cos[k]:.2f}', fontsize=6)
        fig.tight_layout(); fn = f'check54_{b}'; fig.savefig(FD/f'{fn}.png', dpi=200); plt.close(fig); dump(FD/f'{fn}.json', dict(at=now(), building=b, piece=H.iloc[k].to_dict(), r_g=rg)); print('FIG', fn, flush=True); del Gs, Xg, tr
    write('check54_summary', pd.DataFrame(rows), "5.4 첫째 확인: LoD2 벽 'MVS 점이 없음'(새 판단 = 사전 정보 값) 국소 표면 넓이가 가장 큰 건물 둘. 국소 표면마다 채점(d7 규칙: 조각 25점, 원통 반지름 r_g, 앞뒤 5 m, |법선 cos| ≥ 채점 기준)에서 |t| 가 가장 작은 기준 자료 점을 다시 찾아, 그 점이 같은 건물 점인지·법선·높이 차를 셈. 점마다 = check54_hits_<건물>.csv", sub=SUB2)
if __name__ == '__main__':
    for a in (sys.argv[1:] or ['cases', 'check54']): {'cases': cases, 'check54': check54}[a]()
