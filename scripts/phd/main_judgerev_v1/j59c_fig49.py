"""묶음 하4 2절 3D 정성 그림 fig49_3d: t51 일곱 항목을 모두 통과한 건물만. 재료 = viewer_v6 HTML 에 박힌 자료(뷰어와 같은 값·색), 뷰어와 같은 정사영(방위·고도).
한 장 = 건물 하나, 두 시점(행) x 세 칸(열): (가) 판단 분류 (나) 0.15 m 맞음·틀림(4906965 는 지붕 틀림·σ < 0.034 m 만 진빨강, 나머지 회색) (다) 드론 LiDAR 참값 점 + LoD2 면(반투명) 또는 항공 LiDAR 점.
시점 = 고도 35°, 손실 자리가 있는 건물은 건물 가운데에서 손실 자리 쪽 방위와 그 반대쪽, 없는 건물은 45°·225°. 깊이 차례로 칠함(먼 것 먼저).
손실 자리 테두리 = 손실 점이 있는 패치 가운데 손실 자리에서 6 m 안 패치를 감싼 사각형(그 시점의 화면 좌표), (나) 칸에만.
-> /docs/full/figures/하4/fig49_3d__<건물>_<사전 정보>.png·json. 사용: JR_STAGE=full run.sh j59c_fig49.py"""
from jr_common import *
import pandas as pd
import j59b_viewer_check as CK
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
from matplotlib.collections import PolyCollection
from matplotlib.patches import Patch, Rectangle
for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7, 'axes.linewidth': .5})
SUB = '하4'; FGh = FG/SUB; VD = FGh/'viewer_v6'; EL = 35.
def quads(c, n, t1, h=.125):
    u = t1 - np.einsum('ij,ij->i', t1, n)[:, None]*n; l = np.linalg.norm(u, axis=1); bad = l < 1e-6
    if bad.any(): nb = n[bad]; u[bad] = np.where(np.abs(nb[:, 2:3]) < .9, np.c_[nb[:, 1], -nb[:, 0], 0*nb[:, 0]], np.c_[0*nb[:, 0], nb[:, 2], -nb[:, 1]])
    u /= np.maximum(np.linalg.norm(u, axis=1), 1e-9)[:, None]; v = np.cross(n, u); return np.stack([c + h*(a*u + b*v) for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]], 1)
def basis(az, el=EL):
    a, e = np.deg2rad(az), np.deg2rad(el); d = np.array([np.cos(e)*np.cos(a), np.cos(e)*np.sin(a), np.sin(e)]); r = np.cross([0, 0, 1.], d); r /= np.linalg.norm(r); return d, r, np.cross(d, r)
def paint(ax, Q, cols, d, r, up, alpha=1., hatch=None):
    X = Q@r; Y = Q@up; Z = (Q@d).mean(1); o = np.argsort(Z); pc = PolyCollection(np.stack([X[o], Y[o]], -1), facecolors=np.array(cols, object)[o], edgecolors='none', linewidths=0, antialiased=False, alpha=alpha); ax.add_collection(pc)
def frame(ax, Q, r, up):
    P = Q.reshape(-1, 3); bx, by = P@r, P@up; ax.set_xlim(np.percentile(bx, .1) - 2, np.percentile(bx, 99.9) + 2); ax.set_ylim(np.percentile(by, .1) - 2, np.percentile(by, 99.9) + 2); ax.set_aspect('equal'); ax.axis('off')
def main():
    T = Timer(); t51 = pd.read_csv(TD/SUB/'t51_viewer_check.csv'); ok = t51.groupby('building').match.all(); t49 = pd.read_csv(TD/'하2'/'t49_figure_buildings.csv'); g49 = t49[t49.role.str.startswith('고름')]
    for e in json.loads((VD/'index.json').read_text())['files']:
        bid = e['building']; name = e['file'][:-5]
        if not ok.get(bid, False): jissue(f'덧붙임 9 fig49: {bid} 는 t51 을 다 통과하지 못해 그림을 내지 않음'); continue
        meta, X, _ = CK.viewer(name); n = (np.frombuffer(__import__('base64').b64decode(json.loads(__import__('re').search(r'id="data">(.*?)</script>', (VD/e['file']).read_text(), __import__('re').S).group(1))['n']), 'i1').reshape(-1, 3)/127.).astype(np.float64)
        raw = json.loads(__import__('re').search(r'id="data">(.*?)</script>', (VD/e['file']).read_text(), __import__('re').S).group(1)); dec = lambda k, dt: np.frombuffer(__import__('base64').b64decode(raw[k]), dt)
        c = X['c'].astype(np.float64); t1 = dec('t1', 'i1').reshape(-1, 3)/127.; Q = quads(c, n, t1)
        pcq = quads(X['pc'].astype(np.float64), dec('pn', 'i1').reshape(-1, 3)/127., dec('pt1', 'i1').reshape(-1, 3)/127.)
        JC = [x['c'] for x in meta['judg_colours']]; nm = X['nm'].astype(int)
        s15 = np.where(nm < 4, 2, np.where(X['o15'] >= .5*nm, 0, 1)); EV = np.array([meta['right'], meta['wrong'], meta['nomeas']], object)
        lk = meta['loss']['key']; strong = (X['k'] == 1) & (X['sg'] >= 0) & (X['sg'] < meta['sigma_strong_m']) & (nm - X['o15'] > 0)
        colB = np.where(strong, meta['wrong'], meta['strong_other']) if lk == 'fig48' else EV[s15]
        gt = X['gt']/65535.*np.array(meta['ext']) + np.array(meta['qlo']); B = meta['bbox']; ctr = np.array([(B[0] + B[3])/2, (B[1] + B[4])/2, (B[2] + B[5])/2]); spot = np.array(meta['loss']['spot']) if meta['loss']['spot'] else None
        az0 = float(np.degrees(np.arctan2(*(spot - ctr)[[1, 0]]))) % 360 if spot is not None else 45.; views = [az0, (az0 + 180) % 360]
        fig, axs = plt.subplots(2, 3, figsize=(15, 9.6), gridspec_kw=dict(wspace=.02, hspace=.06)); cams = []
        for row, az in enumerate(views):
            d, r, up = basis(az)
            paint(axs[row, 0], Q, [JC[j] for j in X['j']], d, r, up); paint(axs[row, 1], Q, colB, d, r, up)
            paint(axs[row, 2], pcq, ['#9A9894']*len(pcq), d, r, up, alpha=.35 if meta['prior'] == 'LoD2' else .25)
            if 'als' in X: A = X['als']/65535.*np.array(meta['ext']) + np.array(meta['qlo']); axs[row, 2].scatter(A@r, A@up, s=.08, c=meta['als_colour'], lw=0, rasterized=True)
            gs = gt[np.random.default_rng(0).permutation(len(gt))[:150000]]; axs[row, 2].scatter(gs@r, gs@up, s=.05, c=meta['truth_colour'], lw=0, alpha=.7, rasterized=True)
            for ax in axs[row]: frame(ax, Q, r, up)
            box = None
            if spot is not None and lk in ('fig43', 'fig47', 'fig48'):
                fl = (X['nl'] > 0) & (np.linalg.norm(c - spot, axis=1) < 6.); P = Q[fl].reshape(-1, 3); bx, by = P@r, P@up; box = [float(bx.min() - 1.5), float(by.min() - 1.5), float(bx.max() - bx.min() + 3.), float(by.max() - by.min() + 3.)]
                axs[row, 1].add_patch(Rectangle(box[:2], box[2], box[3], fill=False, ec='k', lw=1.3))
            axs[row, 0].text(.01, .99, f'방위 {az:.0f}°, 고도 {EL:.0f}°', transform=axs[row, 0].transAxes, va='top', fontsize=7)
            org = np.array(meta['local_origin_epsg25832']) + np.array(meta['lo_local']); tgt = ctr + org
            cams.append(dict(azimuth_deg=az, elevation_deg=EL, projection='정사영', target_epsg25832=tgt.tolist(), view_direction=(-d).tolist(), camera_position_epsg25832=(tgt + 500*d).tolist(), up=up.tolist(),
                             viewer_hash=f"#layers=judg&az={az:.1f}&el={EL:.1f}&zoom=1.000&px=0.00&py=0.00", loss_box_screen_m=box))
        tt = ['(가) 판단 분류', "(나) 지붕 틀림·σ < 0.034 m" if lk == 'fig48' else '(나) 맞음·틀림 0.15 m', f"(다) 드론 LiDAR 참값 점 · {'LoD2 면' if meta['prior'] == 'LoD2' else '항공 LiDAR 점'}"]
        for j, s in enumerate(tt): axs[0, j].set_title(s, fontsize=9)
        axs[1, 0].legend(handles=[Patch(color=x['c'], label=x['name']) for x in meta['judg_colours']], fontsize=7, loc='upper left', bbox_to_anchor=(0, -.01), ncol=3, frameon=False)
        axs[1, 1].legend(handles=([Patch(color=meta['wrong'], label='지붕 틀림·σ < 0.034 m'), Patch(color=meta['strong_other'], label='그 밖')] if lk == 'fig48' else [Patch(color=meta['right'], label='맞음'), Patch(color=meta['wrong'], label='틀림'), Patch(color=meta['nomeas'], label='잴 수 없음')]) + ([Rectangle((0, 0), 1, 1, fill=False, ec='k', label='손실 자리')] if lk else []), fontsize=7, loc='upper left', bbox_to_anchor=(0, -.01), ncol=3, frameon=False)
        axs[1, 2].legend(handles=[Patch(color=meta['truth_colour'], label='드론 LiDAR 참값 점'), Patch(color='#9A9894', alpha=.5, label='LoD2 면' if meta['prior'] == 'LoD2' else '항공 LiDAR 패치')] + ([Patch(color=meta['als_colour'], label='항공 LiDAR 점')] if 'als' in X else []), fontsize=7, loc='upper left', bbox_to_anchor=(0, -.01), ncol=3, frameon=False)
        r_ = t51[t51.building == bid]; ar = {}
        for kk, sn in [(1, '지붕'), (2, '벽')]:
            for q, nm_ in enumerate([x['name'] for x in meta['judg_colours']]): ar[(sn, nm_)] = float(X['nm'][(X['k'] == kk) & (X['j'] == q)].astype(float).sum()/400)
        cls = ' · '.join(f"{sn} " + ', '.join(f"{nm_} {ar[(sn, nm_)]:,.1f}" for nm_ in [x['name'] for x in meta['judg_colours']] if ar[(sn, nm_)] > 0) for sn in ('지붕', '벽'))
        if lk in ('fig43', 'fig47', 'fig48'): loss = f"손실({meta['loss']['rule']}) {float(X['nl'].astype(float).sum()/400):,.2f} m²(t49 {float(g49[(g49.figure == meta['t49']['figure']) & (g49.data == meta['t49']['data']) & (g49.building == bid)].value.iloc[0]):,.2f})"
        else:
            g = g49[(g49.figure == meta['t49']['figure']) & (g49.building == bid)]; loss = f"t49 {meta['t49']['figure']} {g.metric.iloc[0]} {float(g.value.iloc[0]):,.2f}" if len(g) else ''
        foot = f"{bid} · {meta['prior_name']} · 판단(설정 1) · 잴 수 있는 넓이 m²: {cls} · {loss} · t51 점검 {int(r_.match.sum())}/{len(r_)} 통과"
        fig.text(.5, .02, foot, ha='center', fontsize=7, wrap=True); out = f"fig49_3d__{name}"; fig.savefig(FGh/f'{out}.png', dpi=170, bbox_inches='tight', pad_inches=.06); plt.close(fig)
        dump(FGh/f'{out}.json', dict(at=now(), figure=out, building=bid, prior=meta['prior'], why=meta['why'], viewer=f"viewer_v6/{e['file']}", cameras=cams, areas_m2={f'{a}|{b}': v for (a, b), v in ar.items()}, loss=loss, t51_pass=f"{int(r_.match.sum())}/{len(r_)}",
                                    judg_colours=meta['judg_colours'], right=meta['right'], wrong=meta['wrong'], footnote=foot, scientific_verdict=None))
        print('FIG', out, round(T.s()), flush=True)
    jprogress(f'묶음 하4 fig49 끝 {T.s():.0f} s')
if __name__ == '__main__': main()
