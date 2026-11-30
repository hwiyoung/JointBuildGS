"""묶음 하3(덧붙임 8): fig48b 세기 그림 + 영상 조각, fig43·fig47 범례 이름 _v2. 재료 = 묶음 하2 의 /out/jr_full/ha2/fig/<건물>__<사전 정보>.npz, 그림 도구 = j58c.
fig48b: DEBY_LOD2_4906965 LoD2 지붕. 빨강 = 판단 신호 지붕 패치 가운데 잴 수 있는 점에 0.15 m 밖 점이 있고 σ < 맞은 신호 σ 중앙값(t43 0.15 m) 인 패치,
  빨간 넓이 = 그 패치들의 0.15 m 밖 점 수 x 0.0025 m²(t49 의 셈과 같음). 지붕면 = 판단 신호 지붕 패치를 이웃(0.4 m 안)·법선 15° 안·평면 거리 0.3 m 안으로 키운 묶음.
  (나) = 빨간 넓이가 가장 넓은 면, (다) = 잰 넓이 20 m² 이상·빨강 1 % 미만 면 가운데 '맞음이고 σ < 중앙값' 점 넓이가 가장 넓은 면.
  영상 = 그 면의 패치 중심이 모두 영상 안인 학습 영상 가운데 광축이 연직에 가장 가까운 한 장. 저텍스처 = T11(P0) 정의: 회색 0–1, np.gradient 크기 < 0.02137.
  면 마스크 = 조각 픽셀의 시선을 면 평면과 만나게 해 그 자리가 면 패치 칸(0.25 m, 한 칸 넓힘) 안인 픽셀. 마스크는 셈에만 쓰고 그림에 겹치지 않음.
-> /docs/full/figures/하3/. 사용: JR_STAGE=full run.sh j58d_ha3_figs.py [fig48b legend_v2]"""
from j58c_ha2_figs import *
import j58c_ha2_figs as C
from scipy.spatial import cKDTree
SUB3 = '하3'; FG3 = FG/SUB3; FG3.mkdir(parents=True, exist_ok=True); C.FGh = FG3
import csv
RED = '#A8202E'; GRAY = '#BDBDBD'; B48 = 'DEBY_LOD2_4906965'; AMIN = float(H['figure_min_area_m2'][0])
T11CSV = '/repo/docs/evidence/p0_g1_20260613/t11_survivor_texture_refine_thresholds.csv'
LOWG = float([r for r in csv.DictReader(open(T11CSV)) if r['threshold'] == 'local_gradient_low_threshold'][0]['value'])

def faces(c, n, r=.4, ang=15., dpl=.3):
    """지붕 패치를 면으로 묶음(영역 키우기). 돌려줌: 면 번호(-1 없음)."""
    n = n*np.sign(n[:, 2:3] + 1e-12); T = cKDTree(c[:, :2]); lab = -np.ones(len(c), int); cosA = np.cos(np.radians(ang)); f = 0
    for s in np.random.default_rng(0).permutation(len(c)):
        if lab[s] >= 0: continue
        lab[s] = f; st = [s]; nm = n[s].copy(); c0 = c[s].copy(); mem = [s]
        while st:
            i = st.pop()
            for j in T.query_ball_point(c[i, :2], r):
                if lab[j] >= 0 or n[j] @ nm < cosA or abs((c[j] - c0) @ nm) > dpl: continue
                lab[j] = f; st.append(j); mem.append(j)
                if len(mem) % 200 == 0: nm = n[mem].mean(0); nm /= np.linalg.norm(nm); c0 = c[mem].mean(0)
        f += 1
    return lab

PRI = {}
def jfaces(M):
    """면 = LoD2 사전 정보 지붕 조각(p, 법선 z > 0.5)을 이웃 0.4 m·법선 5°·평면 0.1 m 로 키운 묶음. 판단 신호 지붕 조각은 사전 정보 패치 번호로,
    번호 없는 조각(영상에서 온 조각)은 위에서 봐서 0.5 m 안 가장 가까운 사전 정보 지붕 조각의 면으로. 돌려줌: 판단 신호 지붕 조각의 면 번호."""
    pr = M['p_n'][:, 2] > .5; pc = M['p_c'][pr].astype(np.float64); pn = M['p_n'][pr].astype(np.float64); pl = faces(pc, pn, .4, 5., .1); PRI[id(M)] = dict(c=pc, n=pn, lab=pl)
    roof = M['j_kind'] == 1; jp = M['j_patch'][roof]; d = dict(zip(M['p_patch'][pr].tolist(), pl.tolist())); lab = np.array([d.get(int(q), -1) for q in jp])
    miss = lab < 0; dd, ii = cKDTree(pc[:, :2]).query(M['j_c'][roof][miss, :2].astype(np.float64)); lab[np.flatnonzero(miss)[dd <= .5]] = pl[ii[dd <= .5]]; return lab
def wmed(x, w):
    m = np.isfinite(x) & (w > 0)
    if not m.any(): return float('nan')
    o = np.argsort(x[m]); cw = np.cumsum(w[m][o]); return float(x[m][o][np.searchsorted(cw, .5*cw[-1])])

def pick_image(P):
    c = cams(); u, v, z = proj(P); inside = (z > 0).all(1) & (u >= 0).all(1) & (u < c['W']).all(1) & (v >= 0).all(1) & (v < c['H']).all(1)
    ax = c['R'][:, 2, :]; nad = -ax[:, 2]; nad[~inside] = -2; k = int(np.argmax(nad)); return (k, float(nad[k]), u[k], v[k]) if nad[k] > -1 else (None, None, None, None)

def face_crop(ax, P, nrm, cell_keys, red_P, title):
    """면 패치 중심 P(면 법선 nrm). 가장 연직 영상에서 면 둘레를 자르고 저텍스처 셈. 윤곽은 겹치지 않음."""
    c = cams(); k, nad, u, v = pick_image(P)
    if k is None: ax.text(.5, .5, '면을 다 담은 영상 없음', ha='center', transform=ax.transAxes); ax.axis('off'); return dict(image=None)
    W, Hh = c['W'], c['H']; x0, x1 = int(max(u.min() - 20, 0)), int(min(u.max() + 20, W)); y0, y1 = int(max(v.min() - 20, 0)), int(min(v.max() + 20, Hh))
    from PIL import Image
    rgb = Image.open(Path(str(inp('cameras_sparse'))).parent/'images'/c['names'][k]).convert('RGB'); im = np.asarray(rgb); gray = np.asarray(rgb.convert('L'), dtype=np.float32)/255.
    cg = gray[y0:y1, x0:x1]; gy, gx = np.gradient(cg); G = np.sqrt(gx*gx + gy*gy)
    # 면 마스크: 픽셀 시선 x 면 평면
    fx, fy, cx, cy = c['K']; R = c['R'][k]; Cc = c['C'][k]; c0 = P.mean(0); vv, uu = np.mgrid[y0:y1, x0:x1]
    dcam = np.stack([(uu + .5 - cx)/fx, (vv + .5 - cy)/fy, np.ones_like(uu, float)], -1); dw = dcam @ R  # R^T d
    t = ((c0 - Cc) @ nrm)/(dw @ nrm); Xh = Cc + t[..., None]*dw; key = np.floor(Xh[..., :2]/C.CELL).astype(np.int64)
    kk = key[..., 0]*1000003 + key[..., 1]; mask = np.isin(kk, cell_keys) & (t > 0)
    g = G[mask]; meta = dict(image=c['names'][k], nadir_cos=nad, nadir_angle_deg=float(np.degrees(np.arccos(np.clip(nad, -1, 1)))),
                            view_face_cos=float(((Cc - c0)/np.linalg.norm(Cc - c0)) @ nrm), crop_px=[x0, y0, x1, y1], mask_px=int(mask.sum()),
                            low_texture_ratio=float((g < LOWG).mean()) if g.size else float('nan'), gradient_p10=float(np.percentile(g, 10)) if g.size else float('nan'), low_gradient_threshold=LOWG,
                            face_center_px=[float(np.mean(u)), float(np.mean(v))])
    if red_P is not None and len(red_P):
        ur, vr, zr = proj(red_P); ur, vr = ur[k], vr[k]; ins = (ur >= x0) & (ur < x1) & (vr >= y0) & (vr < y1) & (zr[k] > 0)
        meta['red_projected_px'] = [float(ur.min()), float(vr.min()), float(ur.max()), float(vr.max())]; meta['red_patches_in_crop'] = f'{int(ins.sum())}/{len(ins)}'
    ax.imshow(im[y0:y1, x0:x1]); ax.set_xticks([]); ax.set_yticks([]); ax.set_title(title, fontsize=6)
    ax.set_xlabel(f"{c['names'][k]} · 광축과 연직 {meta['nadir_angle_deg']:.1f}° · 자른 픽셀 {x1 - x0}×{y1 - y0}", fontsize=4.5)
    un, vn, _ = proj(np.array([c0, c0 + [0, 3., 0]])); d = np.array([un[k][1] - un[k][0], -(vn[k][1] - vn[k][0])]); d /= np.linalg.norm(d); north(ax, d); meta['north_dir_px'] = d.tolist()
    return meta

def north(ax, d, col='w'):
    p = np.array([.1, .12]); ax.annotate('', xy=p + .08*d, xytext=p, xycoords='axes fraction', arrowprops=dict(arrowstyle='-|>', color=col, lw=1.2, mutation_scale=7))
    ax.text(*(p + .12*d), '북', transform=ax.transAxes, color=col, fontsize=6, ha='center', va='center', fontweight='bold')

def face_stats(M, sel, smed):
    n = M['j_nmeas'][sel]; o = M['j_ok015'][sel]; sg = M['j_sigma'][sel]; red = (np.nan_to_num(sg, nan=np.inf) < smed) & (n - o > 0)
    return dict(measured_m2=float(n.sum()/400), red_m2=float((n - o)[red].sum()/400), right_strong_m2=float(o[np.nan_to_num(sg, nan=np.inf) < smed].sum()/400),
                sigma_right_median_m=wmed(sg, o), sigma_wrong_median_m=wmed(sg, n - o), patches=int(sel.sum()))

def fig48b():
    T = Timer(); smed = bm()['sigma_right_median_LoD2_roof_015']; t49 = pd.read_csv(TT/'t49_figure_buildings.csv')
    v49 = float(t49[(t49.figure == 'fig48_strength_map') & (t49.building == B48) & t49.role.str.startswith('고름')].value.iloc[0])
    M = mat(B48, 'LoD2'); roof = M['j_kind'] == 1; idx = np.flatnonzero(roof); c = M['j_c'][roof].astype(np.float64); n = M['j_n'][roof].astype(np.float64)
    nm_, ok_ = M['j_nmeas'][roof], M['j_ok015'][roof]; sg = np.nan_to_num(M['j_sigma'][roof], nan=np.inf); red = (sg < smed) & (nm_ - ok_ > 0); red_m2 = float((nm_ - ok_)[red].sum()/400)
    lab = jfaces(M); jprogress(f'묶음 하3 fig48b 면 묶기 {lab.max() + 1}개, {T.s():.0f} s')
    F = []
    for f in np.unique(lab[lab >= 0]):
        s = np.zeros(len(M['j_kind']), bool); s[idx[lab == f]] = True; st = face_stats(M, s, smed); st['face'] = int(f); F.append(st)
    F = pd.DataFrame(F); fr_ = F.sort_values('red_m2', ascending=False).iloc[0]
    cand = F[(F.measured_m2 >= AMIN) & (F.red_m2 < .01*F.measured_m2)].sort_values('right_strong_m2', ascending=False)
    fig, axs = plt.subplots(1, 3, figsize=(14, 4.4), gridspec_kw=dict(width_ratios=[1.1, 1, 1], wspace=.08))
    o = np.flatnonzero(red); raster(axs[0], np.r_[c[:, 0], c[o, 0]], np.r_[c[:, 1], c[o, 1]], [GRAY]*len(c) + [RED]*len(o))
    axs[0].axis('off'); axs[0].set_title(f'(가) 위에서 본 판단 신호(LoD2 지붕): 회색 = 전체, 진빨강 = 틀림(0.15 m 밖)·σ < {smed:.3f} m', fontsize=6); north(axs[0], np.array([0, 1.]), 'k')
    def side(f, ax, title, Mx=None, cx_=None, nx_=None, lab_=None):
        sel = lab_ == f; PG = PRI[id(Mx)]; P = PG['c'][PG['lab'] == f]; nrm = PG['n'][PG['lab'] == f].mean(0); nrm *= np.sign(nrm[2]); nrm /= np.linalg.norm(nrm); key = np.floor(P[:, :2]/C.CELL).astype(np.int64)
        keys = np.unique(np.concatenate([(key[:, 0] + dx)*1000003 + (key[:, 1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]))
        nmx, okx = Mx['j_nmeas'][Mx['j_kind'] == 1][sel], Mx['j_ok015'][Mx['j_kind'] == 1][sel]; sgx = np.nan_to_num(Mx['j_sigma'][Mx['j_kind'] == 1][sel], nan=np.inf)
        rP = cx_[sel][(sgx < smed) & (nmx - okx > 0)]; m = face_crop(ax, P, nrm, keys, rP, title); m.update(face_normal=nrm.tolist(), face_center=P.mean(0).tolist(), face_xy_range=[*P[:, :2].min(0).tolist(), *P[:, :2].max(0).tolist()]); return m
    meta = dict(building=B48, data='LoD2 지붕', sigma_right_median_m=smed, red_m2=red_m2, t49_value_m2=v49, red_equals_t49=bool(abs(red_m2 - v49) < 1e-6),
                face_rule='LoD2 사전 정보 지붕 조각 이웃 0.4 m·법선 5°·평면 0.1 m 영역 키우기, 판단 신호는 사전 정보 패치 번호 또는 위에서 0.5 m 안 가장 가까운 조각으로', unassigned_red_m2=float((nm_ - ok_)[red & (lab < 0)].sum()/400), compare_rule=f'잰 넓이 {AMIN} m² 이상·빨강 1 % 미만, 맞음·σ<중앙값 넓이 최대')
    meta['face_red'] = dict(**fr_.to_dict(), **side(int(fr_.face), axs[1], '(나) 빨강이 가장 넓은 면의 영상 조각', M, c, n, lab))
    uc, vc = c[lab == fr_.face].mean(0)[:2]; axs[0].text(uc, vc, '나', fontsize=8, color='k', ha='center', va='center', fontweight='bold')
    if len(cand):
        fc = cand.iloc[0]; meta['face_compare'] = dict(building=B48, **fc.to_dict(), **side(int(fc.face), axs[2], '(다) 비교: 맞은 신호가 강한 면의 영상 조각', M, c, n, lab))
        uc, vc = c[lab == fc.face].mean(0)[:2]; axs[0].text(uc, vc, '다', fontsize=8, color='k', ha='center', va='center', fontweight='bold')
    else:
        b2 = t49[(t49.figure == 'fig48_strength_map') & t49.role.str.contains('중앙값에 가장')].building.iloc[0]; M2 = mat(b2, 'LoD2'); r2 = M2['j_kind'] == 1; i2 = np.flatnonzero(r2)
        c2, n2 = M2['j_c'][r2].astype(np.float64), M2['j_n'][r2].astype(np.float64); lab2 = jfaces(M2); F2 = []
        for f in np.unique(lab2[lab2 >= 0]):
            s = np.zeros(len(M2['j_kind']), bool); s[i2[lab2 == f]] = True; st = face_stats(M2, s, smed); st['face'] = int(f); F2.append(st)
        F2 = pd.DataFrame(F2); c2d = F2[(F2.measured_m2 >= AMIN) & (F2.red_m2 < .01*F2.measured_m2)].sort_values('right_strong_m2', ascending=False)
        fc = c2d.iloc[0]; meta['face_compare'] = dict(building=b2, note='이 건물에 조건 맞는 면 없음 → t49 중앙값 건물', **fc.to_dict(), **side(int(fc.face), axs[2], f'(다) 비교({b2}): 맞은 신호가 강한 면의 영상 조각', M2, c2, n2, lab2))
    meta['faces_table_top'] = jsafe(F.sort_values('red_m2', ascending=False).head(10).to_dict('records'))
    a, b = meta['face_red'], meta['face_compare']
    foot = (f"{B48} · LoD2 지붕 · 빨간 넓이 전체 {red_m2:,.2f} m²(t49 {v49:,.2f}) · "
            f"(나) 면: 빨강 {a['red_m2']:,.1f} m², 저텍스처 비율 {a['low_texture_ratio']*100:.1f} %, p10 기울기 {a['gradient_p10']:.4f}, σ 중앙값 맞음 {a['sigma_right_median_m']:.3f} · 틀림 {a['sigma_wrong_median_m']:.3f} m · "
            f"(다) 면: 빨강 {b['red_m2']:,.1f} m², 저텍스처 비율 {b['low_texture_ratio']*100:.1f} %, p10 기울기 {b['gradient_p10']:.4f}, σ 중앙값 맞음 {b['sigma_right_median_m']:.3f} · 틀림 {b['sigma_wrong_median_m']:.3f} m · 저텍스처 = T11 임계 {LOWG}")
    save(fig, 'fig48b_strength_photo', jsafe(meta), foot); jprogress(f'묶음 하3 fig48b 끝, {T.s():.0f} s')

# ---- 2절: 범례 이름 _v2
NEWN = {'일치': '두 자료', '변화': '영상', '신규': '영상(새 면)', '미관측': '사전 정보(영상 없음)', '오관측': '사전 정보(영상 틀림)', '둘 다 틀림': '둘 다 틀림', '정답 없음': '정답 없음'}
def legend_v2():
    T = Timer(); OLD = dict(C.CASEC); C.CASEC.clear(); C.CASEC.update({k: (NEWN[v[0]], v[1]) for k, v in OLD.items()}); inv = {v: k for k, v in NEWN.items()}; boxes = {}
    _save = C.save
    def save_v2(fig, name, meta, foot):
        fig.canvas.draw(); r = fig.canvas.get_renderer(); ax = fig.axes[0]; lg = ax.get_legend(); hs = getattr(lg, 'legend_handles', None) or lg.legendHandles; new = [t.get_text() for t in lg.get_texts()]
        tb = fig.get_tightbbox(r); pad = .06; dpi = 200.
        def px(e): return [ (e.x0/fig.dpi - (tb.x0 - pad))*dpi, (tb.y1 + pad - e.y1/fig.dpi)*dpi, (e.x1/fig.dpi - (tb.x0 - pad))*dpi, (tb.y1 + pad - e.y0/fig.dpi)*dpi ]
        ax.legend(handles=hs, labels=[inv.get(s, s) for s in new], fontsize=4.5, loc='upper right'); fig.canvas.draw(); e_old = ax.get_legend().get_window_extent(r)
        ax.legend(handles=hs, labels=new, fontsize=4.5, loc='upper right'); fig.canvas.draw(); e_new = ax.get_legend().get_window_extent(r)
        tb2 = fig.get_tightbbox(r); assert np.allclose(tb.bounds, tb2.bounds), '범례 바꾸며 그림 범위가 바뀜'
        meta = dict(jsafe(meta), legend_old_px=px(e_old), legend_new_px=px(e_new), legend_labels_new=new, legend_labels_old=[inv.get(s, s) for s in new], source_v1=f'하2/{name}.png')
        _save(fig, name + '_v2', meta, foot)
    C.save = save_v2
    try: C.fig43(); C.fig47()
    finally: C.save = _save; C.CASEC.clear(); C.CASEC.update(OLD)
    jprogress(f'묶음 하3 범례 _v2 8장, {T.s():.0f} s')

if __name__ == '__main__':
    for nm in sys.argv[1:] or ['fig48b', 'legend_v2']: globals()[nm]()
