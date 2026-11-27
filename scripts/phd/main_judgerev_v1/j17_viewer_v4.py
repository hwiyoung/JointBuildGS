"""묶음 자 viewer_v4(j12_viewer 복사 고침: 평가 = 패치 면 하나 색, 규칙 B, 패치 평가 S 값 설정 judgerev_v1_add2_v4). 아래는 묶음 아 설명:
묶음 아 viewer_v3(건물 x 사전 정보, 새 판), fig15 원인별 단면, fig13 신규 무리(위에서). 저장값만 읽음(참값은 평가 층·단면 그림에만).
평가 층 = 목표 점마다 맞음(관측됨·정답 없음 아님·거리 ≤ 0.15 m) / 틀림 / 잴 수 없음(관측 안 됨 또는 정답 없음), 조각을 5 x 5 작은 칸으로 칠함(넓이 = 채점 집계).
판단 분류 층 = 조각의 판정(일치·변화·신규·미관측·오관측). 고른 건물(설정 fig12.pick)마다 HTML 하나 + 단면 자리 번호.
-> /docs/figures/아/viewer_v3/*.html(+json), /docs/figures/아/fig15_section_*.png, fig13_newface_groups_*.png, /docs/tables/아/t16_fig12_areas.*. 사용: run.sh j12_viewer.py"""
from jr_common import *
import pandas as pd, base64
from scipy.spatial import cKDTree
import j5_eval as J5
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
from matplotlib.patches import Polygon as MPoly
for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7, 'axes.linewidth': .5})
R3 = json.loads((CJ/'judgerev_v1_rescore_v3.json').read_text()); assert sha(CJ/'judgerev_v1_rescore_v3.json') == json.loads((CJ/'judgerev_v1_rescore_v3.lock.json').read_text())['config_sha256']
A2 = json.loads((CJ/'judgerev_v1_add2_v4.json').read_text()); assert sha(CJ/'judgerev_v1_add2_v4.json') == json.loads((CJ/'judgerev_v1_add2_v4.lock.json').read_text())['config_sha256']
PE = A2['patch_eval']; FR = PE['fraction_correct_ge'][0]; MINP = PE['min_measurable_points'][0]
F3 = FG/'자'; VD = F3/'viewer_v4'; VD.mkdir(parents=True, exist_ok=True); SC = {'10': JR/'eval_v2', 'add': JR/'eval_add_v2'}
JN = {0: '일치', 1: '변화', 4: '신규', 2: '미관측', 3: '오관측'}; JORD = [0, 1, 4, 2, 3]
JCOL = {0: '#1D9E75', 1: '#378ADD', 4: '#7F77DD', 2: '#EF9F27', 3: '#D85A30'}; ECOL = [('맞음', '#2E86C1'), ('틀림', '#C0392B'), ('잴 수 없음', '#B4B2A9')]
PRIOR_C, IMG_C, GT_C = '#D3D1C7', '#C9A227', '#2C2C2A'  # 사전 정보 면 = 연한 회색(뷰어에서 면 방향 밝기)
import j4_targets as J4T
def b64(a): return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def save(fig, name, meta):
    fig.savefig(F3/f'{name}.png', dpi=220, bbox_inches='tight', pad_inches=.06); plt.close(fig); dump(F3/f'{name}.json', dict(at=now(), figure=name, **meta, scientific_verdict=None)); print('FIG', name, flush=True)
def per_building(scope, prior):
    z = np.load(SC[scope]/f'{prior}__새 판.npz', mmap_mode='r'); t = {k: np.asarray(z['t_' + k]) for k in ['dist', 'case', 'judg', 'piece', 'kind', 'branch']}
    t['obs05'] = np.load(JR/'eval_v3'/f'{scope}__{prior}__새 판.npz')['obs05']; pcs = loadz(JR/'pieces'/f'{prior}__새 판.npz', ['c', 'n', 't1', 'building', 'sigma'])
    d = np.nan_to_num(t['dist'], nan=np.inf); st = np.where(~t['obs05'] | (t['case'] == 5), 2, np.where(d <= .15, 0, 1)).astype(np.uint8); t['status'] = st  # 묶음 아(규칙 A, 점) — 단면 자리 고르기에만
    t['meas'] = t['obs05'] & (t['case'] != 5) & np.isfinite(t['dist']); t['ok15'] = t['meas'] & (d <= .15); t['b'] = pcs['building'][t['piece']]; return t, pcs
def tile_pts(tiles, name, box, cap, rng):
    out = []
    for tl in tiles:
        X = np.load(WI/'points'/tl/f'{name}_xyz.npy', mmap_mode='r'); x0, x1, y0, y1 = tile_core(tl)
        for s0 in range(0, len(X), 20_000_000):
            q = np.asarray(X[s0:s0 + 20_000_000], np.float64); m = (q[:, 0] >= max(x0, box[0])) & (q[:, 0] < min(x1, box[3])) & (q[:, 1] >= max(y0, box[1])) & (q[:, 1] < min(y1, box[4])) & (q[:, 2] >= box[2]) & (q[:, 2] < box[5]); out.append(q[m])
    X = np.concatenate(out) if out else np.empty((0, 3)); n0 = len(X)
    return (X[np.sort(rng.choice(n0, cap, replace=False))] if cap and n0 > cap else X), n0
def main():
    T = Timer(); Bf = buildings('full'); add = json.loads((JR/'cases_added.json').read_text())['added']; areas = []; idx = []
    three = Path('/repo/src/apps/gs3d_4way_viewer/build/three.module.min.js').read_text(); tpl = (Path(__file__).resolve().parent/'viewer_v4.html').read_text()
    for prior in PRIORS:
        t10, pcs = per_building('10', prior); ta, _ = per_building('add', prior)
        # 고르기: 10동에서 틀림 넓이, 변화 넓이, 오관측 넓이 1위(겹치면 다음 순위)
        bs = np.unique(t10['b']); A = {b: dict(wrong=float(((t10['b'] == b) & (t10['status'] == 1)).sum())/400, change=float(((t10['b'] == b) & (t10['judg'] == 1)).sum())/400, mis=float(((t10['b'] == b) & (t10['judg'] == 3)).sum())/400) for b in bs}
        picks = []
        for key, nm in [('wrong', '틀림'), ('change', '변화'), ('mis', '오관측')]:
            for b in sorted(bs, key=lambda b: -A[b][key]):
                if b not in [p[0] for p in picks]: picks.append((b, nm, '10')); break
        picks += [(b, '더한 건물', 'add') for b in add]
        pk = {b: w for b, w, _ in picks}; allb = [(b, pk.get(b, ''), '10') for b in sorted(bs)] + [(b, '더한 건물', 'add') for b in add]  # 뷰어 = 10동 + 더한 두 동 모두, 단면 = 고른 건물만
        for bid, why, scope in allb:
            Tm = Timer(); t = t10 if scope == '10' else ta; m = t['b'] == bid; rows = np.flatnonzero(m); pc_ = t['piece'][rows][::25]; st = t['status'][rows].reshape(-1, 25); jg = t['judg'][rows][::25]
            c = pcs['c'][pc_]; nr = pcs['n'][pc_]; t1 = pcs['t1'][pc_]; sg = pcs['sigma'][pc_]
            nm_ = t['meas'][rows].reshape(-1, 25).sum(1); nk_ = t['ok15'][rows].reshape(-1, 25).sum(1); sp = np.where(nm_ < MINP, 2, np.where(nk_ >= FR*nm_, 0, 1)).astype(np.uint8)  # 패치 평가(규칙 B)
            # 넓이 점검: 채점 집계(점 셈) 대 뷰어 자료(조각 칸 셈)
            agg = [float(((t['b'] == bid) & (t['status'] == k)).sum())/400 for k in range(3)]; vw = [float((sp == k).sum())*0.0625 for k in range(3)]
            pt_B = dict(measurable_m2=float(nm_.sum())/400, correct_points_m2=float(nk_.sum())/400, target_m2=float(len(rows))/400)
            jar = [float((jg == k).sum())*0.0625 for k in JORD]
            if why: areas.append(dict(prior=PN[prior], building=bid, why=why, patch_correct_m2=vw[0], patch_wrong_m2=vw[1], patch_unmeasurable_m2=vw[2], patch_sum_m2=sum(vw), building_target_m2=pt_B['target_m2'], sum_equal=bool(np.isclose(sum(vw), pt_B['target_m2'])), point_measurable_m2=pt_B['measurable_m2'], point_correct_m2=pt_B['correct_points_m2'], **{f'{JN[k]}_m2': a for k, a in zip(JORD, jar)}))
            lo = c.min(0) - 1.0; hi = c.max(0) + 1.0; box = np.r_[lo - [2, 2, 2], hi + [2, 2, 2]]; rng = np.random.default_rng([R3['sparsification']['seed'], PRIORS.index(prior), len(rows)])
            tiles = Bf[bid]['tiles']; img, nimg = tile_pts(tiles, 'mvs_a', box, 300000, rng); gt, ngt = tile_pts(tiles, 'gt', box, 300000, rng)
            P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'prior_height_m', 'building']); pm = (P['building'] == bid) & np.isfinite(P['prior_height_m']) & np.isfinite(P['normal']).all(1)
            pb = P['centre'][pm] + P['prior_height_m'][pm][:, None]*P['normal'][pm]
            if prior == 'ALS': pb = pb  # 패치 기준 위치 그대로(평가와 같은 좌표)
            # 단면 자리: 판정마다 틀린 조각(25점 가운데 13점 넘게 틀림) 가운데 1 m 안 같은 판정 틀린 조각이 가장 많은 것
            wr = (st == 1).sum(1) >= 13; marks = []
            for k in JORD:
                cand = np.flatnonzero(wr & (jg == k))
                if not len(cand): continue
                cnt = cKDTree(c[cand]).query_ball_point(c[cand], 1.0, return_length=True); i0 = cand[int(np.argmax(cnt))]; marks.append(dict(k=len(marks) + 1, judg=JN[k], i=int(i0), p=(c[i0] - lo).tolist()))
            if not why: marks = []  # 단면 번호는 고른 건물(fig12·fig15)에만
            ext = np.maximum(hi - lo + 4, 1e-3); ql = lo - 2
            q16 = lambda X: np.clip(np.round((X - ql)/ext*65535), 0, 65535).astype('<u2')
            Dd = dict(c=b64((c - lo).astype('<f4')), n=b64(np.round(nr*127).astype('i1')), t1=b64(np.round(t1*127).astype('i1')), j=b64(np.array([JORD.index(x) for x in jg], np.uint8)), s=b64(sp),
                      pc=b64((pb - lo).astype('<f4')), pn=b64(np.round(P['normal'][pm]*127).astype('i1')), pt1=b64(np.round(np.nan_to_num(P['tangent1'][pm])*127).astype('i1')), img=b64(q16(img)), gt=b64(q16(gt)))
            site = J4T.site_of(buildings('ga3'), bid) if scope == '10' else '더한 건물'; name = f"{site.replace(' ', '')}_{bid.replace('DEBY_LOD2_', '')}_{PN[prior].replace(' ', '')}"
            meta = dict(site=site, rule='B', patch_eval=PE, title=f"{site} · {bid.replace('DEBY_LOD2_', '')} · {PN[prior]} · 새 판" + (f" ({why})" if why else ''), picked=bool(why), building=bid, prior=prior, why=why, tau=0.15, lo=[0, 0, 0], qlo=(ql - lo).tolist(), ext=ext.tolist(), bbox=np.r_[c.min(0) - lo, c.max(0) - lo].tolist(),
                        judg_colours=[dict(name=JN[k], c=JCOL[k]) for k in JORD], eval_colours=[dict(name=a, c=b) for a, b in ECOL], prior_colour=PRIOR_C, image_colour=IMG_C, truth_colour=GT_C,
                        areas=dict(judg=jar, eval=vw), marks=[dict(k=x['k'], judg=x['judg'], p=x['p']) for x in marks], points=dict(image_total=nimg, image_shown=len(img), truth_total=ngt, truth_shown=len(gt)), pieces=int(len(pc_)), origin_local_m=lo.tolist())
            html = tpl.replace('/*THREE*/', three).replace('/*META*/', json.dumps(meta, ensure_ascii=False)).replace('/*DATA*/', json.dumps(Dd)); (VD/f'{name}.html').write_text(html)
            dump(VD/f'{name}.json', dict(at=now(), file=f'{name}.html', mb=(VD/f'{name}.html').stat().st_size/1e6, **{k: v for k, v in meta.items() if k not in ('judg_colours', 'eval_colours')}, scientific_verdict=None))
            idx.append(dict(file=f'{name}.html', site=site, prior=PN[prior], building=bid, why=why, picked=bool(why), pieces=int(len(pc_)), marks=len(marks)))
            # fig15 단면: 고른 자리마다
            if why: sections(name, meta['title'], marks, c, nr, t1, sg, jg, st, pb, img_all(tiles, box), gt_all(tiles, box), lo)
            print('VIEW', name, len(pc_), len(marks), round(Tm.s()), flush=True); jprogress(f'묶음 아 뷰어·단면 {name}: 조각 {len(pc_):,}, 단면 {len(marks)}, {Tm.s():.0f} s')
        del t10, ta
    write('자', 't23_fig12_v2_areas', pd.DataFrame(areas), 'fig12_pair_v2 건물: 패치 평가(규칙 B, 0.15 m 안 비율 ≥ 절반 = 맞음, 잴 수 있는 점 < 4 = 잴 수 없음) 넓이 m² = 패치 x 0.0625, 합 = 그 건물 목표 넓이(목표 점/400). point_* = 점 단위 규칙 B 값(비교), 판단 분류 넓이')
    dump(VD/'index.json', dict(at=now(), files=idx, scientific_verdict=None)); index_page(idx); jprogress(f'묶음 자 뷰어 {len(idx)}개·단면·fig13 끝: {T.s():.0f} s')
def index_page(idx):
    """한 페이지 고르기 화면: 왼쪽 지역 → 건물 → 사전 정보, 오른쪽 뷰어(iframe). 층·시점은 뷰어 주소(#)를 이어 받아 유지."""
    tpl = (Path(__file__).resolve().parent/'viewer_v4_index.html').read_text()
    (VD/'index.html').write_text(tpl.replace('/*IDX*/', json.dumps(sorted(idx, key=lambda e: (e['site'] == '더한 건물', e['site'], e['building'], e['prior'])), ensure_ascii=False)))
_PT = {}
def img_all(tiles, box): return tile_pts(tiles, 'mvs_a', box, 0, None)[0]
def gt_all(tiles, box): return tile_pts(tiles, 'gt', box, 0, None)[0]
def sections(name, title, marks, c, nr, t1, sg, jg, st, pb, img, gt, lo):
    if not marks: return
    fig, axs = plt.subplots(1, len(marks), figsize=(2.6*len(marks), 2.8), squeeze=False); axs = axs[0]; info = []
    for ax, mk in zip(axs, marks):
        i = mk['i']; p0 = c[i]; n0 = nr[i]
        if abs(n0[2]) > .5:  # 지붕: 단면 = 법선과 그 수평 성분(경사 방향)
            h = np.r_[n0[:2], 0]; u = h/np.linalg.norm(h) if np.linalg.norm(h) > 1e-3 else np.r_[1., 0, 0]; u = u - (u@n0)*n0; u /= np.linalg.norm(u)
        else:  # 벽: 단면 = 법선과 연직
            u = np.r_[0, 0, 1.] - n0[2]*n0; u /= np.linalg.norm(u)
        w = np.cross(u, n0); HW, A0, B0 = .25, 3.0, 2.0
        def sl(X): d = X - p0; a = d@u; b = d@n0; e = d@w; m = (np.abs(e) <= HW) & (np.abs(a) <= A0) & (np.abs(b) <= B0); return a[m], b[m]
        a, b = sl(gt); ax.scatter(a, b, s=.6, c=GT_C, lw=0, label='참값 점', zorder=3)
        a, b = sl(img); ax.scatter(a, b, s=.6, c=IMG_C, lw=0, label='영상 점', zorder=2)
        a, b = sl(pb); ax.scatter(a, b, s=3, c=PRIOR_C, marker='s', lw=0, label='사전 정보 면', zorder=2)
        d = c - p0; e = d@w; near = np.flatnonzero((np.abs(e) <= .125) & (np.abs(d@u) <= A0 + .2) & (np.abs(d@n0) <= B0 + .2))
        for k in near:
            tk = np.cross(nr[k], w); tk = tk/np.linalg.norm(tk) if np.linalg.norm(tk) > 1e-6 else u; q0 = c[k] - p0; ends = np.array([q0 - .125*tk, q0 + .125*tk]); nn_ = nr[k]; s_ = 1.96*sg[k] if np.isfinite(sg[k]) else 0
            col = JCOL[int(jg[k])]; A2 = lambda X: np.c_[X@u, X@n0]
            if s_ > 0: ax.add_patch(MPoly(A2(np.array([ends[0] - s_*nn_, ends[1] - s_*nn_, ends[1] + s_*nn_, ends[0] + s_*nn_])), closed=True, fc=col, ec='none', alpha=.18, zorder=1))
            e2 = A2(ends); ax.plot(e2[:, 0], e2[:, 1], c=col, lw=1.4 if k != i else 2.4, zorder=4, solid_capstyle='butt')
        ax.set_xlim(-A0, A0); ax.set_ylim(-B0, B0); ax.set_aspect('equal'); ax.set_title(f"{mk['k']} {mk['judg']}", fontsize=8); ax.tick_params(labelsize=6); ax.set_xlabel('단면 가로 m', fontsize=6)
        sgi = sg[i]; info.append(dict(k=mk['k'], judg=mk['judg'], centre_local_m=(c[i] - lo).round(3).tolist(), normal=n0.round(3).tolist(), sigma_m=float(sgi) if np.isfinite(sgi) else None, wrong_points_of_25=int((st[i] == 1).sum()), near_pieces=int(len(near))))
    axs[0].set_ylabel('법선 방향 m', fontsize=6); h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc='lower center', ncol=3, fontsize=6, markerscale=4, frameon=False, bbox_to_anchor=(.5, -.06))
    fig.suptitle(title, fontsize=8, y=1.02); save(fig, f'fig15_section_v2_{name}', dict(source='저장 평가 값·조각·점', slab_m=.25, band='±1.96σ', sections=info, note='굵은 선 = 고른 조각, 선 색 = 판단 분류, 띠 = ±1.96σ'))
def fig13():
    """더한 두 동과 10동에서 신규 조각이 가장 많은 건물, 위에서 본 무리 색."""
    Z = np.load(JR/'eval_v3'/'newface_groups.npz'); GN = ['건물 아님', '작은 면', '실제 신축·증축']; GC = ['#888780', '#EF9F27', '#7F77DD']; Bf = buildings('full'); add = json.loads((JR/'cases_added.json').read_text())['added']
    for prior in PRIORS:
        pcs = loadz(JR/'pieces'/f'{prior}__새 판.npz', ['c', 'building']); G = {}
        for scope in ['10', 'add']:
            k = f'{scope}__{prior}__'
            if k + 'piece' in Z.files: G.update(dict(zip(Z[k + 'piece'].tolist(), Z[k + 'group'].tolist())))
        up = np.array(sorted(G)); gr = np.array([G[x] for x in up]); bl = pcs['building'][up]; ten = [b for b in np.unique(bl) if b not in add]
        top = max(ten, key=lambda b: (bl == b).sum()) if ten else None
        for bid in [b for b in add + [top] if b]:
            m = bl == bid; fig, ax = plt.subplots(figsize=(4, 4)); P = loadz(inp('patches', prior=prior), ['centre', 'building']); pm = P['building'] == bid
            ax.scatter(P['centre'][pm, 0], P['centre'][pm, 1], s=.3, c='#E7E5DF', lw=0, rasterized=True)
            for g_, (gn, gc) in enumerate(zip(GN, GC)):
                mm = m & (gr == g_); ax.scatter(pcs['c'][up[mm], 0], pcs['c'][up[mm], 1], s=1.2, c=gc, lw=0, label=gn, rasterized=True)
            ax.set_aspect('equal'); ax.legend(fontsize=6, markerscale=5, loc='upper right'); ax.set_title(f"{bid.replace('DEBY_LOD2_', '')} · {PN[prior]} · 신규 무리", fontsize=8); ax.tick_params(labelsize=5)
            fig.text(.5, -.01, ' · '.join(f"{gn} {((bl == bid) & (gr == i)).sum()*0.0625:,.1f} m²" for i, gn in enumerate(GN)), ha='center', fontsize=6)
            save(fig, f"fig13_newface_groups_{PN[prior].replace(' ', '')}_{bid.replace('DEBY_LOD2_', '')}", dict(source='jr/eval_v3/newface_groups.npz', background='사전 정보 패치 중심(연회색)', areas={gn: float(((bl == bid) & (gr == i)).sum())*0.0625 for i, gn in enumerate(GN)}))
if __name__ == '__main__': main()
