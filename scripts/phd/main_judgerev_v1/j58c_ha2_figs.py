"""묶음 하2(덧붙임 7) 2절 정성 그림: fig46, fig43, fig47, fig42, fig48, fig45, fig44. 재료 = j58b 의 /out/jr_full/ha2/fig/<건물>__<사전 정보>.npz.
참값은 색칠·고르기에만. 위에서 본 지도 = 조각 중심을 0.25 m 칸에 칠함(벽 그림은 고른 벽 하나를 정면에서 본 펼친 면: 가로 = 벽 따라, 세로 = 높이).
맞음/틀림 = 조각의 잴 수 있는 목표 점 가운데 τ 안 점이 절반 이상(규칙 B-패치처럼 조각마다; 잴 수 있는 점 4개 미만 = 잴 수 없음, 옅은 회색).
단면 = 고른 자리(지표 넓이가 가장 많은 2 m 칸의 가운데)를 지나는 수평 방향 직선 하나, 폭 0.5 m 띠 안 점을 직선에 투영: 참값 점 검정, 사전 정보 면 회색, 영상 점 옅은 주황, 판단 신호 파랑.
영상 조각 = 그 자리를 가장 정면에 가깝게 본 학습 영상 한 장(자리 법선과 카메라 방향의 코사인 최대, 영상 안)에서 자른 조각, 윤곽 겹치지 않음.
-> /docs/full/figures/하2/<그림>__<자료>.png·json. 사용: JR_STAGE=full run.sh j58c_ha2_figs.py [fig46 fig43 fig47 fig42 fig48 fig45 fig44]"""
from jr_common import *
import pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm; from matplotlib.colors import ListedColormap, LogNorm
from matplotlib.patches import Patch
import g3_prep_cams as G3
for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7, 'axes.linewidth': .5})
HA = CJ/'judgerev_v1_ha2_v1.json'; assert json.loads((CJ/'judgerev_v1_ha2_v1.lock.json').read_text())['config_sha256'] == sha(HA), 'ha2 v1 config changed after lock'
H = json.loads(HA.read_text()); COL = H['colors'][0]; RIGHT, WRONG, COVER = COL['right'], COL['wrong'], COL['covered']; BAND = H['section_band_m'][0]; AG = H['truth_point_area_m2'][0]
SUB = '하2'; HD = JR/'ha2'; FD = HD/'fig'; FGh = FG/SUB; FGh.mkdir(parents=True, exist_ok=True); TT = TD/SUB
NOMEAS = '#E6E6E6'; CELL = .25
CASEC = {0: ('일치', '#4C9F70'), 1: ('변화', '#E39B2B'), 10: ('신규', '#8E6BBF'), 3: ('미관측', '#9BB7D4'), 2: ('오관측', '#C2577A'), 4: ('둘 다 틀림', '#5A5A5A'), 5: ('정답 없음', '#D9D9D9')}
STAGEC = {'판단이 덮음': COVER, 'ⓑ 평평함': '#E07B39', 'ⓑ 고리 면·맞춤': '#F2C14E', '③ 최소 표본': '#6A4C93', '③ 비율': '#1982C4', '패치 ① 같다': '#8AC926', '패치 ③': '#FF595E', '그 밖': '#3D3D3D', '영상 단독도 못 덮음': '#F7B6D2'}
DBIN = [(.15, '0.15 m 안', RIGHT), (.30, '0.15–0.3 m', '#F4A259'), (1., '0.3–1 m', '#D1495B'), (np.inf, '1 m 넘음', WRONG)]
# ---- 카메라
_CAM = {}
def cams():
    if not _CAM:
        IB = G3.images_bin(inp('cameras_sparse')/'images.bin'); names = [n for n in json.loads(inp('image_split').read_text())['train'] if n in IB]
        import struct
        with (inp('cameras_sparse')/'cameras.bin').open('rb') as f:
            f.read(8); _, model, w, h = struct.unpack('<iiQQ', f.read(24)); fx, fy, cx, cy = struct.unpack('<4d', f.read(32))
        assert model == 1, ('카메라 모형이 PINHOLE 이 아님', model)
        R = np.array([rotation(IB[n][0]) for n in names]); t = np.array([IB[n][1] for n in names]); C = -np.einsum('kji,kj->ki', R, t)
        _CAM.update(names=names, R=R, t=t, C=C, K=(fx, fy, cx, cy), W=w, H=h)
    return _CAM
def proj(X):
    c = cams(); Xc = np.einsum('kij,nj->kni', c['R'], X) + c['t'][:, None, :]; fx, fy, cx, cy = c['K']
    z = Xc[..., 2]; u = fx*Xc[..., 0]/z + cx; v = fy*Xc[..., 1]/z + cy; return u, v, z
def photo(ax, X0, n0, half, title=''):
    """X0 자리를 가장 정면에 가깝게 본 영상 한 장에서 자리 둘레 사각형(반변 half m)을 자름."""
    c = cams(); n0 = n0/np.linalg.norm(n0); a = np.cross(n0, [0, 0, 1.]) if abs(n0[2]) < .9 else np.array([1., 0, 0]); a /= np.linalg.norm(a); b = np.cross(n0, a)
    corners = np.array([X0 + half*(sa*a + sb*b) for sa in (-1, 1) for sb in (-1, 1)] + [X0]); u, v, z = proj(corners)
    inside = (z > 0).all(1) & (u >= 0).all(1) & (u < c['W']).all(1) & (v >= 0).all(1) & (v < c['H']).all(1)
    d = c['C'] - X0; cos = (d @ n0)/np.linalg.norm(d, axis=1); cos[~inside] = -2; k = int(np.argmax(cos))
    if cos[k] < -1: ax.text(.5, .5, '자리를 다 담은 영상 없음', ha='center', transform=ax.transAxes); ax.axis('off'); return dict(image=None)
    from PIL import Image
    im = np.asarray(Image.open(Path(str(inp('cameras_sparse'))).parent/'images'/c['names'][k]).convert('RGB')); x0, x1 = int(max(u[k].min() - 10, 0)), int(min(u[k].max() + 10, c['W'])); y0, y1 = int(max(v[k].min() - 10, 0)), int(min(v[k].max() + 10, c['H']))
    ax.imshow(im[y0:y1, x0:x1]); ax.set_xticks([]); ax.set_yticks([]); ax.set_title(title or '영상 조각', fontsize=6); ax.set_xlabel(f'{c["names"][k]} · 정면 코사인 {cos[k]:.2f}', fontsize=4.5)
    return dict(image=c['names'][k], cos=float(cos[k]), crop_px=[x0, y0, x1, y1])
# ---- 재료
_TH = {}
def _th():
    if not _TH: th = np.load(JR/'eval_v6'/'thin_10.npz'); _TH.update(kind=th['kind'], keep=th['keep_0050'], gb=np.load(HD/'gt_building.npz')['building'])
    return _TH
def GK(): return _th()['kind']
def KEEP(): return _th()['keep']
def GB(): return _th()['gb']
def mat(b, prior): z = np.load(FD/f'{b}__{prior}.npz', allow_pickle=False); return {k: z[k] for k in z.files}
def ok_of(M, tag, tau):
    n = M[f'{tag}_nmeas']; o = M[f'{tag}_ok{int(round(tau*100)):03d}']; return np.where(n >= 4, (o >= .5*n).astype(int), -1)
def raster(ax, U, V, colors, extent=None, cell=CELL):
    """U,V 좌표의 칸에 색(RGB 문자열) 칠: 나중 것이 위. extent = (u0,u1,v0,v1)."""
    if not len(U): return
    u0, u1, v0, v1 = extent or (U.min() - 1, U.max() + 1, V.min() - 1, V.max() + 1); nx = int(np.ceil((u1 - u0)/cell)); ny = int(np.ceil((v1 - v0)/cell)); img = np.ones((ny, nx, 4)); img[..., 3] = 0
    from matplotlib.colors import to_rgba
    i = np.clip(((U - u0)/cell).astype(int), 0, nx - 1); j = np.clip(((V - v0)/cell).astype(int), 0, ny - 1); rgba = np.array([to_rgba(c_) for c_ in colors])
    img[j, i] = rgba; ax.imshow(img, origin='lower', extent=(u0, u0 + nx*cell, v0, v0 + ny*cell), interpolation='nearest'); ax.set_aspect('equal')
def frame_of(M, tag, mask, kind):
    """보기 틀: 지붕 = 위에서(x, y). 벽 = mask 가 가장 많은 벽 하나(법선 10° x 평면 위치 0.5 m 묶음)를 정면에서(u, z)."""
    c = M[f'{tag}_c'].astype(np.float64); n = M[f'{tag}_n'].astype(np.float64)
    if kind == 1:
        return dict(kind=1, f=lambda X: (X[:, 0], X[:, 1]), sel=lambda X, N=None: np.ones(len(X), bool), lab=('x m (동쪽)', 'y m (북쪽)'))
    wm = mask & (M[f'{tag}_kind'] == 2); ang = np.round(np.degrees(np.arctan2(n[:, 1], n[:, 0]))/10).astype(int) % 36; off = np.round((c*n).sum(1)/.5).astype(int)
    key = ang*100000 + off; kk, cnt = np.unique(key[wm], return_counts=True); best = kk[np.argmax(cnt)]; g = wm & (key == best); nn = n[g].mean(0); nn[2] = 0; nn /= np.linalg.norm(nn); c0 = c[g].mean(0)
    t = np.array([-nn[1], nn[0], 0.])
    def sel(X, N=None):
        ok = np.abs((X - c0) @ nn) <= .6
        if N is not None: ok &= (N @ nn) > .7
        return ok
    return dict(kind=2, f=lambda X: ((X - c0) @ t, X[:, 2]), sel=sel, nn=nn, c0=c0, t=t, lab=('벽 따라 m', '높이 m'))
def hot(X, w, cell=2.):
    k = np.floor(X[:, :2]/cell).astype(np.int64); kk, inv = np.unique(k, axis=0, return_inverse=True); s = np.bincount(inv.ravel(), weights=w, minlength=len(kk)); i = int(np.argmax(s)); m = inv.ravel() == i; return X[m].mean(0), m
def section(ax, M, prior_tag, X0, a, L, title='단면', extra=None, sig_mask=None):
    """X0 를 지나는 수평 방향 a 의 직선, 폭 BAND 띠."""
    a = np.array([a[0], a[1], 0.]); a /= np.linalg.norm(a); bvec = np.array([-a[1], a[0], 0.])
    def pr(X): d = X - X0; s = d @ a; m = (np.abs(d @ bvec) <= BAND/2) & (np.abs(s) <= L); return s[m], X[m, 2], m
    s, z, _ = pr(M['img_xyz'].astype(np.float64)); ax.scatter(s, z, s=.6, c='#F6C89F', lw=0, label='영상 점', rasterized=True)
    s, z, _ = pr(M['p_base'].astype(np.float64)); o = np.argsort(s); ax.plot(s[o], z[o], '-', c='#8C8C8C', lw=1.0, label='사전 정보 면', marker='.', ms=1.5)
    s, z, _ = pr(M['g_xyz'].astype(np.float64)); ax.scatter(s, z, s=.5, c='k', lw=0, label='참값 점', rasterized=True)
    jc = M['j_c'].astype(np.float64); mm = np.ones(len(jc), bool) if sig_mask is None else sig_mask; s, z, m = pr(jc[mm]); ax.scatter(s, z, s=2.5, c='#1F5FA8', lw=0, label='판단 신호')
    if extra: extra(ax, pr)
    ax.set_xlabel('단면 따라 m'); ax.set_ylabel('높이 m'); ax.set_title(title, fontsize=6); ax.legend(fontsize=4.5, markerscale=3, loc='best'); ax.grid(alpha=.2); ax.set_aspect('equal', adjustable='datalim')
    return dict(origin=X0.tolist(), direction=a.tolist(), band_m=BAND, half_length_m=L)
def draw_line(ax, fr, X0, a, L):
    a = np.array([a[0], a[1], 0.]); a /= np.linalg.norm(a); P2 = np.array([X0 - L*a, X0 + L*a]); u, v = fr['f'](P2)
    if fr['kind'] == 2:  # 벽 정면 그림: 수평 단면은 그 벽을 가로지르므로 벽 따라 한 자리의 세로선으로 보임
        u0 = float(fr['f'](X0[None])[0][0]); ax.axvline(u0, ls='--', c='k', lw=.9); ax.text(u0, ax.get_ylim()[1], ' 단면', fontsize=5, va='top'); return
    ax.plot(u, v, '--', c='k', lw=.9); ax.text(u[1], v[1], ' 단면', fontsize=5)
def okmap(ax, M, tag, tau, fr, mask=None, title=''):
    c = M[f'{tag}_c'].astype(np.float64); ok = ok_of(M, tag, tau); m = fr['sel'](c, M[f'{tag}_n'].astype(np.float64)) & ((M[f'{tag}_kind'] == fr['kind']) if fr['kind'] == 2 else True)
    if mask is not None: m &= mask
    o = np.argsort(ok[m], kind='stable'); u, v = fr['f'](c[m][o]); col = np.array([NOMEAS, WRONG, RIGHT], object)[ok[m][o] + 1]
    order = np.argsort(np.where(ok[m][o] == 0, 2, ok[m][o] + 1), kind='stable'); raster(ax, u[order], v[order], col[order]); ax.set_title(title, fontsize=6); ax.set_xlabel(fr['lab'][0]); ax.set_ylabel(fr['lab'][1])
    return dict(right_m2=float((ok[m] == 1).sum()*.0625), wrong_m2=float((ok[m] == 0).sum()*.0625), unmeasured_m2=float((ok[m] == -1).sum()*.0625))
def catmap(ax, U, V, codes, cmap, title=''):
    col = np.array([cmap.get(int(c_), ('', '#000000'))[1] for c_ in codes], object); raster(ax, U, V, col); ax.set_title(title, fontsize=6)
    ax.legend(handles=[Patch(color=v[1], label=v[0]) for k, v in cmap.items() if (codes == k).any()], fontsize=4.5, loc='upper right')
def rec(p): return jsafe(p.to_dict('records') if isinstance(p, pd.DataFrame) else p.to_dict())
def zoom(axs, fr, X0, r=15.):
    """고른 자리 둘레만 보이게(지붕 ±r m, 벽 = 벽 따라 ±(r+5) m)."""
    u, v = fr['f'](X0[None, :])
    for ax in axs:
        if fr['kind'] == 1: ax.set_xlim(u[0] - r, u[0] + r); ax.set_ylim(v[0] - r, v[0] + r)
        else: ax.set_xlim(u[0] - r - 5, u[0] + r + 5)
def mark(ax, fr, X, label):
    if not len(X): return
    u, v = fr['f'](X); ax.scatter(u, v, s=.8, c='k', lw=0, label=label); ax.legend(fontsize=4.5, loc='upper right', markerscale=4)
def pick(fig, dn):
    t = pd.read_csv(TT/'t49_figure_buildings.csv'); return t[(t.figure == fig) & (t.data == dn) & t.role.str.startswith('고름')]
def save(fig, name, meta, foot):
    fig.text(.5, -.02, foot, ha='center', fontsize=5.5, wrap=True); fig.savefig(FGh/f'{name}.png', dpi=200, bbox_inches='tight', pad_inches=.06); plt.close(fig)
    dump(FGh/f'{name}.json', dict(at=now(), figure=name, **meta, footnote=foot, scientific_verdict=None)); print('FIG', name, flush=True)
def bm(): return json.loads((HD/'bmetrics.json').read_text())
def tot(key): return float(np.nansum(bm()['metrics'][key]))
def bval(key, b): B = bm(); return float(B['metrics'][key][B['buildings'].index(b)])
PRK = {'LoD2': 'LoD2', '항공 LiDAR': 'ALS'}
# ---- 그림
def fig46():
    p = pick('fig46_overview', 'LoD2'); b = p.building.iloc[0]; M = mat(b, 'LoD2'); fr = frame_of(M, 'j', None, 1); fig, axs = plt.subplots(1, 3, figsize=(11, 3.8), sharex=True, sharey=True); meta = dict(building=b, selection=rec(p)); vals = []
    for ax, (tag, nm) in zip(axs, [('i', '영상 단독'), ('p', '사전 정보 단독'), ('j', '판단')]):
        r = okmap(ax, M, tag, .15, fr, title=f'{nm} · 0.15 m'); meta[nm] = r
        P = {tau: 100*M[f'{tag}_ok{int(round(tau*100)):03d}'].sum()/max(M[f'{tag}_nmeas'].sum(), 1) for tau in (.15, .30)}; R = {tau: 100*(np.nan_to_num(M[f'g_d{tag}'], nan=np.inf) <= tau).mean() for tau in (.15, .30)}
        F = {t_: 2*P[t_]*R[t_]/(P[t_] + R[t_]) for t_ in P}; vals.append(f"{nm} F {F[.15]:.1f}·{F[.30]:.1f}"); meta[nm].update(P=P, R=R, F=F)
    axs[0].legend(handles=[Patch(color=RIGHT, label='맞음'), Patch(color=WRONG, label='틀림'), Patch(color=NOMEAS, label='잴 수 없음')], fontsize=5, loc='upper right')
    save(fig, 'fig46_overview__LoD2', meta, f'{b} (판단 F 0.15 m = {p.value.iloc[0]:.1f} %, 중앙값 {p.median_of.iloc[0]:.1f}, 순위 {p.rank_desc.iloc[0]}/{p.eligible.iloc[0]}) · LoD2, 지붕+벽 · F(0.15·0.30 m): ' + ' / '.join(vals))
def fig_change(fig_name, dn, case_t, judg_t, ratio=True):
    pr_, sn = dn.rsplit(' ', 1); prior = PRK[pr_]; kind = 1 if sn == '지붕' else 2; t49 = pick(fig_name, dn); key = 'fig43' if fig_name.startswith('fig43') else 'fig47'
    for _, p in t49.iterrows():
        b = p.building; M = mat(b, prior); c = M['j_c'].astype(np.float64); n = M['j_n'].astype(np.float64)
        flag = (M['j_case'] == case_t) & (M['j_judg'] == judg_t) & (M['j_kind'] == kind) & (ok_of(M, 'j', .30) == 0); X0, _ = hot(c[flag], np.ones(flag.sum())) if flag.any() else (c.mean(0), None)
        fr = frame_of(M, 'j', flag | ((M['j_kind'] == kind) & (np.linalg.norm(c - X0, axis=1) < 3)), kind); sel = fr['sel'](c, n) & (M['j_kind'] == kind)
        fig, axs = plt.subplots(1, 5, figsize=(17, 3.6)); meta = dict(building=b, data=dn, selection=rec(p), spot=X0.tolist())
        u, v = fr['f'](c[sel]); catmap(axs[0], u, v, M['j_case'][sel], CASEC, '(가) 참값 분류'); axs[0].set_xlabel(fr['lab'][0]); axs[0].set_ylabel(fr['lab'][1])
        meta['okmap'] = okmap(axs[1], M, 'j', .30, fr, mask=(M['j_kind'] == kind), title='(가) 판단 신호 · 0.30 m'); axs[1].legend(handles=[Patch(color=RIGHT, label='맞음'), Patch(color=WRONG, label='틀림'), Patch(color=NOMEAS, label='잴 수 없음')], fontsize=4.5, loc='upper right')
        r_ = M['j_ratio'][sel]; fin = np.isfinite(r_); cm = plt.get_cmap('viridis')
        if fin.any(): raster(axs[2], u[fin], v[fin], [matplotlib.colors.to_hex(cm(x)) for x in r_[fin]])
        rv = M['j_reverted'][sel]; uu, vv_ = u[rv], v[rv]; axs[2].scatter(uu, vv_, s=.3, c='w', lw=0); axs[2].set_title('(나) ③ 일관된 점 비율(흰 점 = 되돌림)', fontsize=6); axs[2].set_aspect('equal')
        sm = plt.cm.ScalarMappable(cmap=cm, norm=plt.Normalize(0, 1)); fig.colorbar(sm, ax=axs[2], fraction=.04, pad=.02)
        nn0 = n[flag].mean(0) if flag.any() else np.array([0, 0, 1.]); meta['photo'] = photo(axs[3], X0, nn0, 4. if kind == 1 else 6., '(다) 영상 조각')
        if kind == 1: a = nn0[:2] if np.linalg.norm(nn0[:2]) > .2 else np.array([1., 0]); L = 8.
        else: a = fr['nn'][:2]; L = 6.
        meta['section'] = section(axs[4], M, 'j', X0, a, L, '(라) 단면'); draw_line(axs[1], fr, X0, a, L); draw_line(axs[0], fr, X0, a, L)
        fl = flag & fr['sel'](c, n); handles = [Patch(color=RIGHT, label='맞음'), Patch(color=WRONG, label='틀림'), Patch(color=NOMEAS, label='잴 수 없음')]
        u_, v_ = fr['f'](c[fl]); axs[1].scatter(u_, v_, s=.8, c='k', lw=0); axs[1].legend(handles=handles + [plt.Line2D([], [], ls='', marker='o', ms=2, c='k', label='지표 조각(참값·판단·0.30 m 밖)')], fontsize=4.5, loc='upper right')
        zoom(axs[:3], fr, X0)
        t42 = pd.read_csv(TD/'하'/'t42_error_source.csv'); cn = {1: '변화', 2: '오관측'}[case_t]; jn = {3: '오관측', 1: '변화'}[judg_t]; r42 = t42[(t42.data == dn) & (t42.case == cn) & (t42.signal == '틀림') & np.isclose(t42.tau, .15)]
        c42 = f"t42(0.15 m) {cn}·틀림·판단 {jn} {r42[f'{jn}_pct'].iloc[0]:.1f} %({r42[f'{jn}_m2'].iloc[0]:,.0f} m²)" if len(r42) else ''
        foot = (f"{b} ({p.role.iloc[0] if hasattr(p.role, 'iloc') else p.role}, 순위 {p.rank_desc}/{p.eligible}) · {dn} · 참값 {cn}·판단 {jn}·신호 τ 밖 넓이: 이 건물 0.15 m {p.value_015:,.1f} · 0.30 m {p.value:,.1f} m², "
                f"전체 0.15 m {tot(f'{key}|{dn}|015'):,.0f} · 0.30 m {tot(f'{key}|{dn}|030'):,.0f} m² · {c42}")
        save(fig, f"{fig_name}__{dn.replace(' ', '_')}__{'최악' if '최악' in p.role else '중앙'}", meta, foot)
def fig43():
    for dn in ['LoD2 지붕', 'LoD2 벽']: fig_change('fig43_change_reverted', dn, 1, 3)
def fig47():
    for dn in ['항공 LiDAR 지붕', 'LoD2 지붕']: fig_change('fig47_misobs_passed', dn, 2, 1)
def fig42():
    t49 = pick('fig42_als_wall', '항공 LiDAR 벽'); t44 = pd.read_csv(TD/'하'/'t44_wall_loss.csv'); g44 = t44[(t44.prior == '항공 LiDAR') & (t44.surface == '벽') & np.isclose(t44.tau, .15)]
    cl = np.load(HD/'t48_clumps.npz')
    for _, p in t49.iterrows():
        b = p.building; M = mat(b, 'ALS'); names = list(M['lost_names']); gk_b = GK()[np.flatnonzero((GB() == b) & KEEP())]; assert len(gk_b) == len(M['g_xyz'])
        W_ = gk_b == 2; X = M['g_xyz'].astype(np.float64)[W_]; M = dict(M, g_dj=M['g_dj'][W_], g_di=M['g_di'][W_], g_lost=M['g_lost'][W_])
        dj = np.nan_to_num(M['g_dj'], nan=np.inf); di = np.nan_to_num(M['g_di'], nan=np.inf); lost = (di <= .15) & (dj > .15)
        st = np.full(len(X), '', object); st[dj <= .15] = '판단이 덮음'; st[(dj > .15) & (di > .15)] = '영상 단독도 못 덮음'; li = M['g_lost']; st[lost] = np.array(names, object)[li[lost]]
        # 벽 하나 = 잃은 점이 가장 많은 벽면(참값 점 법선 10° x 0.5 m)
        from scipy.spatial import cKDTree
        Ng = np.zeros_like(X); kd = cKDTree(X); _, nb = kd.query(X, k=12, workers=24)
        Q = X[nb] - X[nb].mean(1, keepdims=True); w_, v_ = np.linalg.eigh(np.einsum('nki,nkj->nij', Q, Q)); Ng = v_[:, :, 0]; isw = np.ones(len(X), bool)  # 벽 점 = 솎기 파일 kind 2(참값 법선 z <= 0.5)
        ang = np.round(np.degrees(np.arctan2(Ng[:, 1]*np.sign(Ng[:, 0] + 1e-9), np.abs(Ng[:, 0])))/10).astype(int); Nn = Ng*np.sign(Ng[:, 0] + 1e-9)[:, None]; off = np.round((X*Nn).sum(1)/.5).astype(int)
        key = ang*100000 + off; kk, cnt = np.unique(key[isw & lost], return_counts=True); best = kk[np.argmax(cnt)]; i0 = np.flatnonzero(isw & lost & (key == best))[0]; g = isw & (np.abs(ang - ang[i0]) <= 1) & (np.abs(off - off[i0]) <= 1)
        nn = Nn[g].mean(0); nn[2] = 0; nn /= np.linalg.norm(nn); c0 = X[g].mean(0); tvec = np.array([-nn[1], nn[0], 0.]); on = isw & (np.abs((X - c0) @ nn) <= .6)
        fig, axs = plt.subplots(1, 3, figsize=(14, 3.8), gridspec_kw=dict(width_ratios=[2.2, 1, 1.3])); u = (X[on] - c0) @ tvec; v = X[on, 2]
        order = np.argsort(np.array([0 if s == '판단이 덮음' else 1 for s in st[on]]), kind='stable'); raster(axs[0], u[order], v[order], [STAGEC.get(s, '#000000') for s in st[on][order]], cell=.1)
        axs[0].legend(handles=[Patch(color=STAGEC[s], label=s, ec='k', lw=.2) for s in STAGEC if (st[on] == s).any()], fontsize=4.5, loc='upper right'); axs[0].set_title('(가) 벽 하나 정면: 참값 벽 점 · 판단이 덮음 / 버린 단계(0.15 m)', fontsize=6); axs[0].set_xlabel('벽 따라 m'); axs[0].set_ylabel('높이 m')
        lw = lost & on; X0 = X[lw].mean(0) if lw.any() else c0; meta = dict(building=b, selection=rec(p), wall_normal=nn.tolist(), wall_centre=c0.tolist())
        meta['photo'] = photo(axs[1], X0, nn, 6., '(나) 영상 조각'); meta['section'] = section(axs[2], M, 'j', X0, nn[:2], 6., '(다) 단면')
        u0 = (X0 - c0) @ tvec; axs[0].axvline(u0, ls='--', c='k', lw=.8); axs[0].text(u0, v.max(), ' 단면', fontsize=5)
        # 점검: 이 건물 단계 넓이 합 = j58a 지표(t44 정의), 그리고 단계별 넓이
        stg = pd.Series(st[lost]).value_counts(); meta['stage_area_m2_building'] = {k: float(v_*AG) for k, v_ in stg.items()}; meta['check_lost_area_equals_t49'] = bool(np.isclose(lost.sum()*AG, p.value))
        cb = cl['area'][cl['building'] == b]; meta['clumps_building'] = dict(n=int(len(cb)), max_m2=float(cb.max()) if len(cb) else 0., median_m2=float(np.median(cb)) if len(cb) else 0.)
        sh = ' · '.join(f"{k} {v_*AG:,.1f}" for k, v_ in stg.items())
        foot = (f"{b} ({p.role}, 순위 {p.rank_desc}/{p.eligible}) · 항공 LiDAR 벽 0.15 m · 이 건물 잃은 넓이 {lost.sum()*AG:,.1f} m²(단계: {sh}) · 덩어리 {len(cb)}개, 가장 큰 {meta['clumps_building']['max_m2']:,.1f} m² · "
                f"t44 전체 잃음 {g44.lost_m2.iloc[0]:,.0f} m²(참값 {g44.lost_pct_of_truth.iloc[0]:.1f} %)")
        save(fig, f"fig42_als_wall__{'최악' if '최악' in p.role else '중앙'}", meta, foot)
def fig48():
    t49 = pick('fig48_strength_map', 'LoD2 지붕'); B = bm(); smed = B['sigma_right_median_LoD2_roof_015']; t43 = pd.read_csv(TD/'하'/'t43_strength.csv')
    for _, p in t49.iterrows():
        b = p.building; M = mat(b, 'LoD2'); c = M['j_c'].astype(np.float64); ok = ok_of(M, 'j', .15); roof = M['j_kind'] == 1; sg = M['j_sigma']
        flag = roof & (ok == 0) & (np.nan_to_num(sg, nan=np.inf) < smed); X0, _ = hot(c[flag], np.ones(flag.sum())) if flag.any() else (c[roof].mean(0), None); fr = frame_of(M, 'j', None, 1)
        fig, axs = plt.subplots(1, 3, figsize=(14, 3.8), gridspec_kw=dict(wspace=.45)); meta = dict(building=b, selection=rec(p), spot=X0.tolist(), sigma_right_median_m=smed)
        meta['okmap'] = okmap(axs[0], M, 'j', .15, fr, mask=roof, title='(가) 판단 신호 · 0.15 m'); axs[0].legend(handles=[Patch(color=RIGHT, label='맞음'), Patch(color=WRONG, label='틀림'), Patch(color=NOMEAS, label='잴 수 없음')], fontsize=4.5, loc='upper right')
        u, v = fr['f'](c[roof]); nr = LogNorm(.005, .3); cm = plt.get_cmap('magma_r'); s_ = sg[roof]; fin = np.isfinite(s_)
        raster(axs[1], u[fin], v[fin], [matplotlib.colors.to_hex(cm(nr(np.clip(x, .005, .3)))) for x in s_[fin]]); fig.colorbar(plt.cm.ScalarMappable(norm=nr, cmap=cm), ax=axs[1], fraction=.04, pad=.02, label='σ m(클수록 약함)')
        axs[1].set_title('(나) σ(모든 건물 같은 색 띠 0.005–0.3 m)', fontsize=6)
        a = np.array([1., 0]); meta['section'] = section(axs[2], M, 'j', X0, a, 8., '(다) 단면'); draw_line(axs[0], fr, X0, a, 8.); draw_line(axs[1], fr, X0, a, 8.); zoom(axs[:2], fr, X0)
        u_, v_ = fr['f'](c[flag]); axs[0].scatter(u_, v_, s=.8, c='k', lw=0); axs[0].legend(handles=[Patch(color=RIGHT, label='맞음'), Patch(color=WRONG, label='틀림'), Patch(color=NOMEAS, label='잴 수 없음'), plt.Line2D([], [], ls='', marker='o', ms=2, c='k', label=f'지표 조각(틀림·σ < {smed:.3f})')], fontsize=4.5, loc='upper right')
        r43 = t43[(t43.data == 'LoD2 지붕') & np.isclose(t43.tau, .15)].set_index('case').p_wrong_weaker
        foot = (f"{b} ({p.role}, 순위 {p.rank_desc}/{p.eligible}) · LoD2 지붕 · 틀림(> 0.15 m)이고 σ < {smed:.3f} m(맞은 신호 σ 중앙값) 넓이: 이 건물 {p.value:,.1f} m², 전체 {tot('fig48|LoD2 지붕|015'):,.0f} m² · "
                f"t43 틀린 쪽이 약할 확률(0.15 m): " + ' · '.join(f"{k} {v_:.2f}" for k, v_ in r43.items() if k in ('전체', '오관측', '신규', '변화')))
        save(fig, f"fig48_strength_map__{'최악' if '최악' in p.role else '중앙'}", meta, foot)
def fig45():
    t49 = pick('fig45_newface_wrong', 'LoD2'); t46 = pd.read_csv(TD/'하'/'t46_newface_wrong.csv'); g46 = t46[(t46.prior == 'LoD2') & (t46.surface == '모두')]
    for _, p in t49.iterrows():
        b = p.building; M = mat(b, 'LoD2'); c = M['j_c'].astype(np.float64); n = M['j_n'].astype(np.float64); new = M['j_branch'] == 1; meas = M['j_nmeas'] >= 4; dm = M['j_dmean']
        flag = new & meas & (ok_of(M, 'j', .15) == 0); X0, _ = hot(c[flag], np.ones(flag.sum())) if flag.any() else (c[new].mean(0), None); fr = frame_of(M, 'j', None, 1)
        fig, axs = plt.subplots(1, 3, figsize=(13, 3.8)); meta = dict(building=b, selection=rec(p), spot=X0.tolist())
        base = ~new; u, v = fr['f'](c[base]); raster(axs[0], u, v, ['#EFEFEF']*base.sum())
        m = new & meas; u, v = fr['f'](c[m]); col = []
        for x in dm[m]:
            for hi, _, cc in DBIN:
                if x <= hi: col.append(cc); break
        raster(axs[0], u, v, col); axs[0].legend(handles=[Patch(color=cc, label=nm) for _, nm, cc in DBIN] + [Patch(color='#EFEFEF', label='사전 정보 패치 조각')], fontsize=4.5, loc='upper right')
        axs[0].set_title('(가) 신규 조각 · 잴 수 있는 거리 평균 구간', fontsize=6); axs[0].set_xlabel(fr['lab'][0]); axs[0].set_ylabel(fr['lab'][1])
        nn0 = n[flag].mean(0) if flag.any() else np.array([0, 0, 1.]); meta['photo'] = photo(axs[1], X0, nn0, 4., '(나) 영상 조각')
        a = nn0[:2] if np.linalg.norm(nn0[:2]) > .2 else np.array([1., 0]); meta['section'] = section(axs[2], M, 'j', X0, a, 8., '(다) 단면(파랑 = 신규 조각)', sig_mask=new); draw_line(axs[0], fr, X0, a, 8.); zoom(axs[:1], fr, X0)
        meta['groups_json_only'] = '덧붙임 6 t46 (가) 무리(조각 단위)는 이 그림에 칠하지 않음: 틀린 신규의 약 95 %가 작은 면 무리'
        pc = {r.part: r.pct_of_wrong for r in g46[g46.axis == '(가) 무리'].itertuples()}; meta['t46_groups_pct_of_wrong'] = pc
        foot = (f"{b} ({p.role}, 순위 {p.rank_desc}/{p.eligible}) · LoD2 신규 틀림(> 0.15 m) 넓이: 이 건물 {p.value:,.1f} m², 전체 {tot('fig45|LoD2|015'):,.0f} m² · t46 틀림 {g46.wrong_m2.iloc[0]:,.0f} m²({g46.wrong_pct.iloc[0]:.1f} %), "
                + ' / '.join(f"{k} {v_:.1f} %" for k, v_ in pc.items()))
        save(fig, f"fig45_newface_wrong__{'최악' if '최악' in p.role else '중앙'}", meta, foot)
def fig44():
    t49 = pick('fig44_step1_averaged', 'LoD2 지붕'); t42 = pd.read_csv(TD/'하'/'t42_error_source.csv')
    for _, p in t49.iterrows():
        b = p.building; M = mat(b, 'LoD2'); c = M['j_c'].astype(np.float64); n = M['j_n'].astype(np.float64); roof = M['j_kind'] == 1; same = roof & (M['j_judg'] == 0) & (M['j_nmeas'] >= 4); dm = M['j_dmean']
        flag = same & np.isin(M['j_case'], [1, 2]) & (dm > .15) & (dm <= .30); X0, _ = hot(c[flag], np.ones(flag.sum())) if flag.any() else (c[same].mean(0), None); fr = frame_of(M, 'j', None, 1)
        fig, axs = plt.subplots(1, 2, figsize=(10, 3.8)); meta = dict(building=b, selection=rec(p), spot=X0.tolist())
        u, v = fr['f'](c[roof & ~same]); raster(axs[0], u, v, ['#EFEFEF']*len(u)); u, v = fr['f'](c[same]); col = [next(cc for hi, _, cc in DBIN if x <= hi) for x in dm[same]]; raster(axs[0], u, v, col)
        axs[0].legend(handles=[Patch(color=RIGHT, label='0.15 m 안'), Patch(color='#F4A259', label='0.15–0.30 m'), Patch(color='#D1495B', label='0.30 넘음: 0.3–1 m'), Patch(color=WRONG, label='0.30 넘음: 1 m 넘음'), Patch(color='#EFEFEF', label='판단 일치 아님·잴 수 없음')], fontsize=4.5, loc='upper right')
        axs[0].set_title("(가) 판단 '일치' 패치 조각 · 잴 수 있는 거리 평균", fontsize=6); axs[0].set_xlabel(fr['lab'][0]); axs[0].set_ylabel(fr['lab'][1])
        nn0 = n[flag].mean(0) if flag.any() else np.array([0, 0, 1.]); a = nn0[:2] if np.linalg.norm(nn0[:2]) > .2 else np.array([1., 0])
        meta['section'] = section(axs[1], M, 'j', X0, a, 8., "(나) 단면(파랑 = 판단 '일치'의 평균된 신호)", sig_mask=same); draw_line(axs[0], fr, X0, a, 8.); zoom(axs[:1], fr, X0)
        rows = t42[(t42.data == 'LoD2 지붕') & t42.case.isin(['변화', '오관측']) & (t42.signal == '틀림') & np.isclose(t42.tau, .15)]
        foot = (f"{b} ({p.role}, 순위 {p.rank_desc}/{p.eligible}) · LoD2 지붕 · 참값 변화·오관측이고 판단 일치, 0.15 m 밖·0.30 m 안 넓이: 이 건물 {p.value:,.1f} m², 전체 {tot('fig44|LoD2 지붕|015_030'):,.0f} m² · "
                f"t42(0.15 m) 틀림·판단 일치: " + ' · '.join(f"{r.case} {r.일치_pct:.1f} %" for r in rows.itertuples()))
        save(fig, f"fig44_step1_averaged__{'최악' if '최악' in p.role else '중앙'}", meta, foot)
if __name__ == '__main__':
    for n in sys.argv[1:] or ['fig46', 'fig43', 'fig47', 'fig42', 'fig48', 'fig45', 'fig44']: globals()[n]()
