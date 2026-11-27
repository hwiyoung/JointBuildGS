"""묶음 차 그림 fig16(설정 0·1 짝), fig17(단면), fig19(길이 차이 색·단면), fig21(신규 무리 위에서), viewer_v5(24개). 저장 값만 읽음(참값은 평가 색·단면의 참값 점·자리 고르기에만).
 평가 = 패치(조각)마다 규칙 B 로 잴 수 있는 목표 점 가운데 0.15 m 안이 절반 이상 = 맞음, 잴 수 있는 점 4개 미만 = 잴 수 없음(덧붙임 2 4절).
 달라진 패치: 사전 정보 패치는 패치 번호로, 신규 조각은 0.1 m 안 가장 가까운 조각으로 짝짓고, 판단 분류가 달라졌거나 한쪽에만 있는 것만 칠함:
   뒤 설정에서 맞음 & 앞에서 맞음 아님(틀림·없음) = 파랑, 앞에서 맞음 & 뒤에서 맞음 아님 = 빨강, 맞음 여부 그대로 = 회색, 어느 쪽이든 잴 수 없음 = 빗금.
 그림의 3차원 칠은 정사영(방위 45°, 고도 35°, fig12 와 같은 시점), 깊이 차례로 칠함(뷰어와 같은 꼴). -> /docs/figures/차/. 사용: run.sh j27_viewer_v5.py"""
from jc_col import *
import pandas as pd, base64
from scipy.spatial import cKDTree
import j23_pieces as J23
import j11_tables as J11
import j4_targets as J4T
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
from matplotlib.collections import PolyCollection
from matplotlib.patches import Rectangle
for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7, 'axes.linewidth': .5})
PE = CC['patch_eval']; FR = PE['fraction_correct_ge'][0]; MINP = PE['min_measurable_points'][0]; TAU = PE['tau_m'][0]
F5 = FG/'차'; VD = F5/'viewer_v5'; VD.mkdir(parents=True, exist_ok=True); CD = JR/'column'
JN = {0: '일치', 1: '변화', 4: '신규', 2: '미관측', 3: '오관측'}; JORD = [0, 1, 4, 2, 3]
JCOL = {0: '#1D9E75', 1: '#378ADD', 4: '#7F77DD', 2: '#EF9F27', 3: '#D85A30'}; ECOL = [('맞음', '#2E86C1'), ('틀림', '#C0392B'), ('잴 수 없음', '#B4B2A9')]
DCOL = [('그대로', '#B4B2A9'), ('맞게 됨', '#2E86C1'), ('틀리게 됨', '#C0392B'), ('잴 수 없음', '#888780')]
PRIOR_C, IMG_C, IMG_IN0, IMG_IN1, GT_C = '#D3D1C7', '#C9C6BC', '#EF9F27', '#7F77DD', '#2C2C2A'
def b64(a): return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def save(fig, name, meta):
    fig.savefig(F5/f'{name}.png', dpi=200, bbox_inches='tight', pad_inches=.06); plt.close(fig); dump(F5/f'{name}.json', dict(at=now(), figure=name, **meta, scientific_verdict=None)); print('FIG', name, flush=True)
def setplan(s): return J23.plan_name(s, '판단')
def load(prior, s):
    """설정 s 판단 판: 조각마다 판정·평가(10동 + 더한 두 동)."""
    pc = loadz(JR/'pieces'/f'{prior}__{setplan(s)}.npz'); n = len(pc['c']); meas = np.zeros(n); ok = np.zeros(n)
    for scope in J11.SC:
        L_ = J11.load(scope, prior, setplan(s), gkeys=('dist', 'kind'))
        if L_ is None: continue
        t, _ = L_; mm = t['obs05'] & (t['case'] != 5) & np.isfinite(t['dist']); meas += np.bincount(t['piece'], weights=mm, minlength=n); ok += np.bincount(t['piece'], weights=mm & (t['d'] <= TAU), minlength=n); del t
    pc['status'] = np.where(meas < MINP, 2, np.where(ok >= FR*meas, 0, 1)).astype(np.uint8); pc['meas'] = meas; pc['ok'] = ok; return pc
def diff(A, B, ma, mb):
    """A·B = 앞·뒤 판의 한 건물 조각(마스크 ma, mb). -> 칠할 조각(자리는 뒤, 없으면 앞) c n t1 code, 넓이 넷."""
    ia, ib = np.flatnonzero(ma), np.flatnonzero(mb); out = []
    pa = {int(p): i for p, i in zip(A['patch'][ia], ia) if p >= 0}; pb = {int(p): i for p, i in zip(B['patch'][ib], ib) if p >= 0}
    def code(sa, sb):   # sa, sb: 상태 또는 None(없음)
        if sa == 2 or sb == 2: return 3
        ca, cb = sa == 0, sb == 0; return 0 if ca == cb else (1 if cb else 2)
    for p in set(pa) | set(pb):
        a, b = pa.get(p), pb.get(p); ja = A['judg'][a] if a is not None else -1; jb = B['judg'][b] if b is not None else -1
        if ja == jb: continue
        src, i = (B, b) if b is not None else (A, a); out.append((src['c'][i], src['n'][i], src['t1'][i], code(A['status'][a] if a is not None else None, B['status'][b] if b is not None else None), 0))
    na_ = ia[A['branch'][ia] == 1]; nb_ = ib[B['branch'][ib] == 1]
    if len(na_) and len(nb_): da, ja_ = cKDTree(B['c'][nb_]).query(A['c'][na_], distance_upper_bound=.1); db, jb_ = cKDTree(A['c'][na_]).query(B['c'][nb_], distance_upper_bound=.1)
    else: da = np.full(len(na_), np.inf); db = np.full(len(nb_), np.inf)
    for k, i in enumerate(na_):
        if not np.isfinite(da[k]): out.append((A['c'][i], A['n'][i], A['t1'][i], code(A['status'][i], None), 1))
    for k, i in enumerate(nb_):
        if not np.isfinite(db[k]): out.append((B['c'][i], B['n'][i], B['t1'][i], code(None, B['status'][i]), 1))
    if not out: return dict(c=np.zeros((0, 3)), n=np.zeros((0, 3)), t1=np.zeros((0, 3)), code=np.zeros(0, np.uint8), new=np.zeros(0, bool)), [0., 0., 0., 0.]
    c, n, t1, cd, nw = (np.array(x) for x in zip(*out)); return dict(c=c, n=n, t1=t1, code=cd.astype(np.uint8), new=nw.astype(bool)), [float((cd == k).sum())*.0625 for k in range(4)]
def quads(c, n, t1):
    u = t1 - np.einsum('ij,ij->i', t1, n)[:, None]*n; l = np.linalg.norm(u, axis=1); bad = l < 1e-6; u[bad] = J4T.perp_t1(n[bad]) if bad.any() else u[bad]; u /= np.maximum(np.linalg.norm(u, axis=1), 1e-9)[:, None]; v = np.cross(n, u)
    return np.stack([c + .125*(a*u + b*v) for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]], 1)
def ortho(ax, Q, cols, lo, hi, az=45, el=35):
    a, e = np.deg2rad(az), np.deg2rad(el); d = np.array([np.cos(e)*np.cos(a), np.cos(e)*np.sin(a), np.sin(e)]); r = np.cross([0, 0, 1.], d); r /= np.linalg.norm(r); up = np.cross(d, r)
    X = Q@r; Y = Q@up; Z = Q@d; o = np.argsort(Z.mean(1)); ax.add_collection(PolyCollection(np.stack([X[o], Y[o]], -1), facecolors=np.array(cols)[o], edgecolors='none', linewidths=0, antialiased=False))
    B = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]); bx, by = B@r, B@up; ax.set_xlim(bx.min(), bx.max()); ax.set_ylim(by.min(), by.max()); ax.set_aspect('equal'); ax.axis('off'); return r, up
def mark(ax, r, up, p, k): ax.annotate(str(k), (p@r, p@up), ha='center', va='center', fontsize=7, fontweight='bold', bbox=dict(boxstyle='circle,pad=.2', fc='white', ec='#2C2C2A', lw=1))
def main():
    T = Timer(); Bf = buildings('full'); add = json.loads((JR/'cases_added.json').read_text())['added']; idx_ = []; area_rows = []; chk = dict(at=now(), scientific_verdict=None)
    three = Path('/repo/src/apps/gs3d_4way_viewer/build/three.module.min.js').read_text(); tpl = (Path(__file__).resolve().parent/'viewer_v5.html').read_text()
    picks = {e['file']: e for e in json.loads((FG/'자'/'viewer_v4'/'index.json').read_text())['files'] if e.get('picked')}
    for prior in PRIORS:
        PC = {s: load(prior, s) for s in ['설정 0', '설정 1', '설정 2', '설정 3']}; G = loadz(CD/f'judge_{prior}.npz'); gidx = G['patch_index']; gpos = {int(p): i for i, p in enumerate(gidx)}
        P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'prior_height_m', 'building', 'area']); print('LOAD', prior, round(T.s()), flush=True)
        blds = sorted(set(np.unique(PC['설정 0']['building'])) | set(np.unique(PC['설정 1']['building'])))
        for bid in blds:
            scope = 'add' if bid in add else '10'; site = J4T.site_of(buildings('ga3'), bid) if scope == '10' else '더한 건물'; name = f"{site.replace(' ', '')}_{bid.replace('DEBY_LOD2_', '')}_{PN[prior].replace(' ', '')}"
            why = picks.get(f'{name}.html', {}).get('why', ''); M_ = {s: PC[s]['building'] == bid for s in PC}
            c_all = np.concatenate([PC[s]['c'][M_[s]] for s in ('설정 0', '설정 1')]); lo = c_all.min(0) - 1.0; hi = c_all.max(0) + 1.0
            sets = []; areas = []
            for s in ('설정 0', '설정 1'):
                X = PC[s]; m = M_[s]; jg = X['judg'][m]; sp = X['status'][m]
                sets.append(dict(c=b64((X['c'][m] - lo).astype('<f4')), n=b64(np.round(X['n'][m]*127).astype('i1')), t1=b64(np.round(np.nan_to_num(X['t1'][m])*127).astype('i1')), j=b64(np.array([JORD.index(int(x)) for x in jg], np.uint8)), s=b64(sp)))
                areas.append(dict(judg=[float((jg == k).sum())*.0625 for k in JORD], eval=[float((sp == k).sum())*.0625 for k in range(3)], target_m2=float(m.sum())*.0625))
            Dd, da = diff(PC['설정 0'], PC['설정 1'], M_['설정 0'], M_['설정 1'])
            pm = (P['building'] == bid) & np.isfinite(P['prior_height_m']) & np.isfinite(P['normal']).all(1); pb = P['centre'][pm] + P['prior_height_m'][pm][:, None]*P['normal'][pm]
            box = np.r_[lo - 2, hi + 2]; rng = np.random.default_rng([CC['seed'][0], PRIORS.index(prior), int(M_['설정 1'].sum())]); tiles = Bf[bid]['tiles']
            img, nimg = tile_pts(tiles, 'mvs_a', box, 300000, rng); gt, ngt = tile_pts(tiles, 'gt', box, 300000, rng); ext = np.maximum(hi - lo + 4, 1e-3); ql = lo - 2
            q16 = lambda X: np.clip(np.round((X - ql)/ext*65535), 0, 65535).astype('<u2')
            data = dict(sets=sets, diff=dict(c=b64((Dd['c'] - lo).astype('<f4')), n=b64(np.round(Dd['n']*127).astype('i1')), t1=b64(np.round(np.nan_to_num(Dd['t1'])*127).astype('i1')), j=b64(np.zeros(len(Dd['code']), np.uint8)), s=b64(Dd['code'])),
                        pc=b64((pb - lo).astype('<f4')), pn=b64(np.round(P['normal'][pm]*127).astype('i1')), pt1=b64(np.round(np.nan_to_num(P['tangent1'][pm])*127).astype('i1')), img=b64(q16(img)), gt=b64(q16(gt)))
            meta = dict(site=site, sets=['설정 0', '설정 1'], rule='B', patch_eval=PE, title=f"{site} · {bid.replace('DEBY_LOD2_', '')} · {PN[prior]} · 판단 판" + (f" ({why})" if why else ''), picked=bool(why), building=bid, prior=prior, why=why, tau=TAU, lo=[0, 0, 0], qlo=(ql - lo).tolist(), ext=ext.tolist(),
                        bbox=np.r_[c_all.min(0) - lo, c_all.max(0) - lo].tolist(), judg_colours=[dict(name=JN[k], c=JCOL[k]) for k in JORD], eval_colours=[dict(name=a, c=b) for a, b in ECOL], diff_colours=[dict(name=a, c=b) for a, b in DCOL],
                        prior_colour=PRIOR_C, image_colour=IMG_C, truth_colour=GT_C, areas={0: areas[0], 1: areas[1], 'diff': da}, marks=[], points=dict(image_total=nimg, image_shown=len(img), truth_total=ngt, truth_shown=len(gt)))
            mk = section_marks(prior, bid, PC, G, gpos, lo) if why else []; meta['marks'] = [dict(k=x['k'], judg=x['kind'], p=x['p']) for x in mk]
            html = tpl.replace('/*THREE*/', three).replace('/*META*/', json.dumps(meta, ensure_ascii=False)).replace('/*DATA*/', json.dumps(data)); (VD/f'{name}.html').write_text(html)
            dump(VD/f'{name}.json', dict(at=now(), file=f'{name}.html', mb=(VD/f'{name}.html').stat().st_size/1e6, **{k: v for k, v in meta.items() if not k.endswith('colours')}, scientific_verdict=None))
            idx_.append(dict(file=f'{name}.html', site=site, prior=PN[prior], building=bid, why=why, picked=bool(why), pieces=int(M_['설정 1'].sum()), marks=len(mk)))
            if why:
                fig16(name, meta, PC, M_, Dd, da, areas, lo, hi, mk); fig19(name, meta, PC, M_, lo, hi, prior, bid, G, gpos)
                for k_, s in enumerate(('설정 0', '설정 1')): area_rows.append(dict(prior=PN[prior], building=bid, why=why, setting=s, correct_m2=areas[k_]['eval'][0], wrong_m2=areas[k_]['eval'][1], unmeasurable_m2=areas[k_]['eval'][2], eval_sum_m2=sum(areas[k_]['eval']), building_target_m2=areas[k_]['target_m2'],
                                                     judg_sum_m2=sum(areas[k_]['judg']), sum_equal=bool(np.isclose(sum(areas[k_]['eval']), areas[k_]['target_m2']) and np.isclose(sum(areas[k_]['judg']), areas[k_]['target_m2'])), **{f'{JN[k]}_m2': a for k, a in zip(JORD, areas[k_]['judg'])}))
                if mk: sections(name, meta['title'], mk, prior, bid, G, gpos, P, tiles, lo, ['설정 0', '설정 1'], 'fig17_column_section', '설정 0(원)·설정 1(패치 밑면)')
            print('VIEW', name, int(M_['설정 1'].sum()), len(mk), round(T.s()), flush=True)
        del PC
    write('차', 't31_fig16_areas', pd.DataFrame(area_rows), 'fig16 건물: 설정마다 패치 평가 넓이(맞음·틀림·잴 수 없음) 합 = 그 건물 판단 판 목표 넓이(조각 x 0.0625 = 목표 점/400), 판단 분류 넓이 합도 같음')
    chk['fig16_area_sum_equal'] = all(r['sum_equal'] for r in area_rows); dump(VD/'index.json', dict(at=now(), files=idx_, scientific_verdict=None))
    (VD/'index.html').write_text((Path(__file__).resolve().parent/'viewer_v5_index.html').read_text().replace('/*IDX*/', json.dumps(sorted(idx_, key=lambda e: (e['site'] == '더한 건물', e['site'], e['building'], e['prior'])), ensure_ascii=False)))
    fig21(); chk['seconds'] = T.s(); dump(TD/'차'/'checks_figs.json', chk); jprogress(f"묶음 차 viewer_v5 {len(idx_)}개·fig16·17·19·21 끝: 넓이 합 같음 {chk['fig16_area_sum_equal']}, {T.s():.0f} s")
def tile_pts(tiles, name, box, cap, rng):
    out = []
    for tl in tiles:
        X = np.load(WI/'points'/tl/f'{name}_xyz.npy', mmap_mode='r'); x0, x1, y0, y1 = tile_core(tl)
        for s0 in range(0, len(X), 20_000_000):
            q = np.asarray(X[s0:s0 + 20_000_000], np.float64); m = (q[:, 0] >= max(x0, box[0])) & (q[:, 0] < min(x1, box[3])) & (q[:, 1] >= max(y0, box[1])) & (q[:, 1] < min(y1, box[4])) & (q[:, 2] >= box[2]) & (q[:, 2] < box[5]); out.append(q[m])
    X = np.concatenate(out) if out else np.empty((0, 3)); n0 = len(X)
    return (X[np.sort(rng.choice(n0, cap, replace=False))] if cap and rng is not None and n0 > cap else X), n0
def colours(X, m, layer): return [JCOL[int(x)] for x in X['judg'][m]] if layer == 'judg' else [ECOL[int(x)][1] for x in X['status'][m]]
def fig16(name, meta, PC, M_, Dd, da, areas, lo, hi, mk):
    fig, axs = plt.subplots(1, 5, figsize=(17, 4.2))
    for ax, (s, layer, ttl) in zip(axs, [('설정 0', 'judg', '설정 0 판단 분류'), ('설정 1', 'judg', '설정 1 판단 분류'), ('설정 0', 'eval', '설정 0 평가'), ('설정 1', 'eval', '설정 1 평가')]):
        X = PC[s]; m = M_[s]; r, up = ortho(ax, quads(X['c'][m], X['n'][m], X['t1'][m]), colours(X, m, layer), lo, hi); ax.set_title(ttl, fontsize=9)
        for x in mk: mark(ax, r, up, np.array(x['p']) + lo, x['k'])
    ax = axs[4]; ortho(ax, quads(PC['설정 1']['c'][M_['설정 1']], PC['설정 1']['n'][M_['설정 1']], PC['설정 1']['t1'][M_['설정 1']]), ['#F1EFE8']*int(M_['설정 1'].sum()), lo, hi)
    if len(Dd['c']): r, up = ortho(ax, quads(Dd['c'], Dd['n'], Dd['t1']), [DCOL[int(k)][1] for k in Dd['code']], lo, hi)
    ax.set_title('분류가 달라진 패치', fontsize=9)
    hs = [Rectangle((0, 0), 1, 1, fc=JCOL[k]) for k in JORD] + [Rectangle((0, 0), 1, 1, fc=c) for _, c in ECOL] + [Rectangle((0, 0), 1, 1, fc=c) for _, c in DCOL]
    fig.legend(hs, [JN[k] for k in JORD] + [a for a, _ in ECOL] + [f'달라짐: {a}' for a, _ in DCOL], loc='lower center', ncol=12, fontsize=7, frameon=False, bbox_to_anchor=(.5, .02))
    fig.text(.5, -.02, meta['title'] + ' · 방위 45° 고도 35° · 평가 m² 설정 0 맞음 {:.1f} 틀림 {:.1f} 잴 수 없음 {:.1f} / 설정 1 맞음 {:.1f} 틀림 {:.1f} 잴 수 없음 {:.1f} · 달라짐 m² 그대로 {:.1f} 맞게 됨 {:.1f} 틀리게 됨 {:.1f} 잴 수 없음 {:.1f}'.format(*areas[0]['eval'], *areas[1]['eval'], *da), ha='center', fontsize=7)
    fig.subplots_adjust(wspace=.02, bottom=.12); save(fig, f'fig16_column_pair_{name}', dict(areas={'설정 0': areas[0], '설정 1': areas[1], 'diff': da}, view=dict(az=45, el=35), marks=[dict(k=x['k'], kind=x['kind']) for x in mk], note='달라진 패치 = 판단 분류가 다르거나 한쪽에만 있는 조각; 연한 바탕 = 설정 1 조각'))
def fig19(name, meta, PC, M_, lo, hi, prior, bid, G, gpos):
    fig, axs = plt.subplots(1, 2, figsize=(8, 4.2)); txt = []
    for ax, (sa, sb) in zip(axs, [('설정 1', '설정 2'), ('설정 1', '설정 3')]):
        Dd, da = diff(PC[sa], PC[sb], M_[sa], M_[sb]); ortho(ax, quads(PC[sb]['c'][M_[sb]], PC[sb]['n'][M_[sb]], PC[sb]['t1'][M_[sb]]), ['#F1EFE8']*int(M_[sb].sum()), lo, hi)
        if len(Dd['c']): ortho(ax, quads(Dd['c'], Dd['n'], Dd['t1']), [DCOL[int(k)][1] for k in Dd['code']], lo, hi)
        ax.set_title(f'{sa} → {sb}', fontsize=9); txt.append(f'{sa}→{sb} 그대로 {da[0]:.1f} 맞게 됨 {da[1]:.1f} 틀리게 됨 {da[2]:.1f} 잴 수 없음 {da[3]:.1f} m²')
    fig.legend([Rectangle((0, 0), 1, 1, fc=c) for _, c in DCOL], [a for a, _ in DCOL], loc='lower center', ncol=4, fontsize=7, frameon=False, bbox_to_anchor=(.5, .02))
    fig.text(.5, -.03, meta['title'] + ' · ' + ' · '.join(txt), ha='center', fontsize=6.5); fig.subplots_adjust(wspace=.02, bottom=.12); save(fig, f'fig19_length_{name}', dict(note='설정 1·2·3 판단 분류가 달라진 패치(fig16 다섯째 칸과 같은 방법)'))
    mk = length_marks(prior, bid, PC, G, gpos, lo)
    if mk:
        P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'prior_height_m', 'building', 'area']); sections(name, meta['title'], mk, prior, bid, G, gpos, P, buildings('full')[bid]['tiles'], lo, None, 'fig19_length_section', '설정 1·2·3(길이)')
    else: dump(F5/f'fig19_length_section_{name}.json', dict(at=now(), figure=f'fig19_length_section_{name}', result='없음', scientific_verdict=None))
def pick_near(cand, c):
    if not len(cand): return None
    cnt = cKDTree(c[cand]).query_ball_point(c[cand], 1.0, return_length=True); return cand[int(np.argmax(cnt))]
def patch_state(PC, s, gidx):
    X = PC[s]; m = X['branch'] == 0; st = np.full(len(gidx), 9, np.int8); pos = {int(p): i for i, p in enumerate(gidx)}; ii = np.array([pos.get(int(p), -1) for p in X['patch'][m]]); ok = ii >= 0; st[ii[ok]] = X['status'][m][ok]; return st
def section_marks(prior, bid, PC, G, gpos, lo):
    gidx = G['patch_index']; P = loadz(inp('patches', prior=prior), ['centre', 'building', 'place']); bm = P['building'][gidx] == bid; c = P['centre'][gidx]; pl = P['place'][gidx]
    s0 = patch_state(PC, '설정 0', gidx); s1 = patch_state(PC, '설정 1', gidx); r0 = G['설정 0|r1']; r1 = G['설정 1|r1']; out = []
    for kind_, cand in [('㉠ 설정 1 틀림·설정 0 맞음(가장자리·경계)', np.flatnonzero(bm & (s1 == 1) & (s0 == 0) & np.isin(pl, [1, 2]))), ('㉡ 설정 1 맞음·설정 0 틀림', np.flatnonzero(bm & (s1 == 0) & (s0 == 1))),
                        ('㉢ 설정 0 판정 못함 → 설정 1 판정', np.flatnonzero(bm & (r0 == 2) & (r1 != 2)))]:
        i = pick_near(cand, c)
        if i is None: out.append(dict(k=None, kind=kind_, result='없음')); continue
        out.append(dict(k=len([x for x in out if x.get('k')]) + 1, kind=kind_, gi=int(i), p=(c[i] - lo).tolist()))
    dump(F5/f'fig17_marks_{PN[prior].replace(" ", "")}_{bid.replace("DEBY_LOD2_", "")}.json', dict(at=now(), marks=out, scientific_verdict=None)); return [x for x in out if x.get('k')]
def length_marks(prior, bid, PC, G, gpos, lo):
    gidx = G['patch_index']; P = loadz(inp('patches', prior=prior), ['centre', 'building']); bm = P['building'][gidx] == bid; c = P['centre'][gidx]; case = loadz(JR/f'judgeC_{prior}.npz', ['answer'])['answer']; OUT = G['OUT']
    r1, r2, r3 = G['설정 1|r1'], G['설정 2|r1'], G['설정 3|r1']; far = OUT[:, 30 + 2] >= 4   # 설정 3 안 |t| > 10 m 점 4개 이상
    kind = loadz(inp('patches', prior=prior), ['kind'])['kind'][gidx]; beyond_short = np.where(kind == 1, OUT[:, 30 + 1], OUT[:, 30 + 0]) >= 1
    out = []
    for kind_, cand in [('㉣ 짧아서: 변화인데 설정 2 에서 판정이 바뀜(설정 1 기둥에 설정 2 길이 밖 점)', np.flatnonzero(bm & (case == 1) & (r1 != r2) & beyond_short)),
                        ('㉤ 길어서: 설정 3 에서 판정이 바뀜(10 m 밖 점 4개 이상)', np.flatnonzero(bm & (r3 != r1) & far))]:
        i = pick_near(cand, c)
        if i is None: out.append(dict(k=None, kind=kind_, result='없음')); continue
        out.append(dict(k=len([x for x in out if x.get('k')]) + 1, kind=kind_, gi=int(i), p=(c[i] - lo).tolist()))
    dump(F5/f'fig19_marks_{PN[prior].replace(" ", "")}_{bid.replace("DEBY_LOD2_", "")}.json', dict(at=now(), marks=out, scientific_verdict=None)); return [x for x in out if x.get('k')]
def sections(name, title, mk, prior, bid, G, gpos, P, tiles, lo, pair, fname, what):
    """단면: 패치 중심을 지나 법선과 밑면 축(LoD2 = tangent1, 항공 LiDAR = x 축을 면에 내린 방향)을 담은 면, 두께 ±0.125 m."""
    gidx = G['patch_index']; Bp = buildings(JS); base = patch_base(prior, P, gidx, Bp); fig, axs = plt.subplots(1, len(mk), figsize=(3.4*len(mk), 3.6), squeeze=False); axs = axs[0]; info = []
    for ax, x in zip(axs, mk):
        i = x['gi']; g = gidx[i]; c0 = P['centre'][g]; n0 = np.nan_to_num(P['normal'][g]); ph = float(np.nan_to_num(P['prior_height_m'][g])); kind = int(np.round(P['area'][g] > -1))
        u = base['u'][i] - (base['u'][i]@n0)*n0; u /= np.linalg.norm(u); w = np.cross(n0, u); roof = abs(n0[2]) > .5
        sets = pair or ['설정 1', '설정 2', '설정 3']; Ls = {s: float(set_length(s, np.array([1 if roof else 2]))[0]) for s in SETS}
        box = np.r_[c0 - 12, c0 + 12]; img, _ = tile_pts(tiles, 'mvs_a', box, 0, None); gt, _ = tile_pts(tiles, 'gt', box, 0, None)
        def loc(X): d = X - c0; return d@u, d@n0, d@w, d
        a, b, e, d = loc(img); sl = np.abs(e) <= .125
        r2 = ((d - b[:, None]*n0)**2).sum(1); rad0 = .125 if (prior == 'LoD2' and not roof) else .075
        if base['shape'][i] == 1: inb = (np.abs(a) <= base['hu'][i]) & (np.abs(e) <= base['hv'][i])
        else: pxy = d - b[:, None]*n0; inb = (np.abs(pxy[:, 0]) <= base['hu'][i]) & (np.abs(pxy[:, 1]) <= base['hv'][i])
        memb = {'설정 0': (r2 <= rad0**2) & (np.abs(b) <= Ls['설정 0']), '설정 1-원': (r2 <= .125**2) & (np.abs(b) <= Ls['설정 1'])}
        for s in ('설정 1', '설정 2', '설정 3'): memb[s] = inb & (np.abs(b) <= Ls[s])
        ylim = max(2.5, min(12, max(abs(G[f'{s}|hT|1+2+3단계'][i]) if np.isfinite(G[f'{s}|hT|1+2+3단계'][i]) else 0 for s in sets) + ph + 1.5)); A0 = 1.5
        vis = sl & (np.abs(a) <= A0) & (np.abs(b) <= ylim); cin = memb[sets[0]] | memb[sets[-1]]
        ax.scatter(a[vis & ~cin], b[vis & ~cin], s=.8, c=IMG_C, lw=0, label='영상 점(기둥 밖)', zorder=2)
        for s, cc in zip(sets[:2] if len(sets) == 2 else sets[:1], [IMG_IN0, IMG_IN1]):
            pass
        ax.scatter(a[vis & memb[sets[0]]], b[vis & memb[sets[0]]], s=1.4, c=IMG_IN0, lw=0, label=f'영상 점({sets[0]} 기둥 안)', zorder=3)
        o1 = vis & memb[sets[-1]] & ~memb[sets[0]]; ax.scatter(a[o1], b[o1], s=1.4, c=IMG_IN1, lw=0, label=f'영상 점({sets[-1]} 기둥에만)', zorder=3)
        ga, gb, ge, _ = loc(gt); gv = (np.abs(ge) <= .125) & (np.abs(ga) <= A0) & (np.abs(gb) <= ylim); ax.scatter(ga[gv], gb[gv], s=.8, c=GT_C, lw=0, label='참값 점', zorder=4)
        pm = (P['building'] == bid) & np.isfinite(P['prior_height_m']) & np.isfinite(P['normal']).all(1); pbv = P['centre'][pm] + P['prior_height_m'][pm][:, None]*P['normal'][pm]; pa, pb_, pe, _ = loc(pbv); pv = (np.abs(pe) <= .125) & (np.abs(pa) <= A0 + .2) & (np.abs(pb_) <= ylim)
        ax.scatter(pa[pv], pb_[pv], s=6, c=PRIOR_C, marker='s', lw=0, label='사전 정보 면', zorder=1)
        ls_ = {'설정 0': ':', '설정 1': '-', '설정 2': '--', '설정 3': '-.'}
        hw = {s: (rad0 if s == '설정 0' else (.125 if s == '설정 1-원' else (base['hu'][i] if base['shape'][i] == 1 else base['hu'][i]/max(abs(u[0]), 1e-3)))) for s in SETS}
        for s in sets: ax.add_patch(Rectangle((-hw[s], -Ls[s]), 2*hw[s], 2*Ls[s], fill=False, ec='#2C2C2A', ls=ls_[s], lw=.9, zorder=5, label=f'{s} 기둥'))
        for s, cc in zip(sets, ['#1D9E75', '#378ADD', '#D85A30']):
            hT = G[f'{s}|hT|1+2+3단계'][i]; jj = int(G[f'{s}|J|1+2+3단계'][i])
            if np.isfinite(hT): ax.plot([-.125, .125], [ph + hT]*2, c=cc, lw=2.2, zorder=6, label=f'{s} 감독 신호({ {0: "두 자료", 1: "영상", 2: "사전 정보", 3: "사전 정보(영상 틀림)"}.get(jj, jj)})', solid_capstyle='butt')
        ax.set_xlim(-A0, A0); ax.set_ylim(-ylim, ylim); ax.set_aspect('equal'); ax.set_title(f"{x['k']} {x['kind'].split(' ')[0]}", fontsize=8); ax.tick_params(labelsize=6); ax.set_xlabel('밑면 축 방향 m', fontsize=6)
        ax.legend(fontsize=4.8, loc='upper left', markerscale=3, frameon=True, framealpha=.8)
        info.append(dict(k=x['k'], kind=x['kind'], patch=int(g), centre_local_m=(c0 - lo).round(3).tolist(), normal=n0.round(3).tolist(), **{f'{s}|r1': int(G[f'{s}|r1'][i]) for s in sets}, **{f'{s}|n': int(stats(G['OUT'][i:i+1], s)['n'][0]) for s in sets},
                         **{f'{s}|J': int(G[f'{s}|J|1+2+3단계'][i]) for s in sets}, **{f'{s}|hT': float(G[f'{s}|hT|1+2+3단계'][i]) for s in sets}))
    axs[0].set_ylabel('법선 방향 m(0 = 패치 중심)', fontsize=6); fig.suptitle(f'{title} · {what}', fontsize=8, y=1.02)
    save(fig, f'{fname}_{name}', dict(sections=info, slab_m=.125, note='기둥 테두리는 단면 면 위 너비(원 = 반지름, 패치 밑면 = 밑면 축 반너비), 길이 = 기둥 반길이(그림 밖은 잘림). 감독 신호 = 1+2+3단계 판 목표 높이'))
def fig21():
    Z = np.load(CD/'newgroups.npz'); GN = ['건물 아님', '작은 면', '실제 신축·증축']; GC = ['#888780', '#EF9F27', '#7F77DD']; add = json.loads((JR/'cases_added.json').read_text())['added']
    for f in sorted((FG/'아').glob('fig13_newface_groups_*.json')):
        nm = f.stem.replace('fig13_newface_groups_', ''); pr_n, b = nm.split('_', 1); prior = [p for p in PRIORS if PN[p].replace(' ', '') == pr_n][0]; bid = f'DEBY_LOD2_{b}'; scope = 'add' if bid in add else '10'
        fig, axs = plt.subplots(1, 2, figsize=(8, 4)); txt = []
        P = loadz(inp('patches', prior=prior), ['centre', 'building']); pm = P['building'] == bid
        for ax, s in zip(axs, ['설정 0', '설정 1']):
            k = f'{scope}|{prior}|{s}|'; pcs = loadz(JR/'pieces'/f'{prior}__{setplan(s)}.npz', ['c', 'building'])
            ax.scatter(P['centre'][pm, 0], P['centre'][pm, 1], s=.3, c='#E7E5DF', lw=0, rasterized=True)
            if k + 'piece' in Z.files:
                up = Z[k + 'piece']; gr = Z[k + 'group']; m = pcs['building'][up] == bid
                for g_, (gn, gc) in enumerate(zip(GN, GC)): mm = m & (gr == g_); ax.scatter(pcs['c'][up[mm], 0], pcs['c'][up[mm], 1], s=1.2, c=gc, lw=0, label=gn, rasterized=True)
                txt.append(f'{s}: ' + ' · '.join(f'{gn} {float((m & (gr == i)).sum())*.0625:,.1f}' for i, gn in enumerate(GN)) + ' m²')
            ax.set_aspect('equal'); ax.set_title(s, fontsize=9); ax.tick_params(labelsize=5)
        axs[1].legend(fontsize=6, markerscale=5, loc='upper right'); fig.suptitle(f"{b} · {PN[prior]} · 신규 조각 무리(위에서)", fontsize=8); fig.text(.5, -.01, '   '.join(txt), ha='center', fontsize=6)
        save(fig, f'fig21_column_newface_{nm}', dict(source='column/newgroups.npz(t29 와 같은 무리 셈)', buildings='덧붙임 1 fig13 과 같은 건물'))
if __name__ == '__main__': main()
