"""덧붙임 1 묶음 마 그림: 3.2 지역마다 위에서 본 CSF 분류, 4.3 탐지 결과 넷의 정확성 곡선(상한 옅게), 4.3 정성 그림 두 동(탐지 결과 지도·거리 지도·단면).
기준 자료는 거리 색칠·단면 겹치기에만. 영상 조각은 하지 않음(카메라 투영·영상 읽기 필요). 사용: run.sh e9_figs.py [csf curves cases]"""
import jd_common as _J
_J.JD = _J.OUT/'jdcc'
from jd_common import *
import pandas as pd
import d7_score as D7
import d3_stage1 as D3
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
fm.fontManager.addfont('/fonts/NotoSansCJK-Regular.ttc'); plt.rcParams['font.family'] = fm.FontProperties(fname='/fonts/NotoSansCJK-Regular.ttc').get_name(); plt.rcParams['font.size'] = 7
SUB = '마'; FD = FG/SUB; FD.mkdir(parents=True, exist_ok=True); DETS = ['유의한 변화 없음', '유의한 변화 있음', 'MVS 점이 없음', '사전 정보가 없음']; DC = {DETS[0]: '#4C72B0', DETS[1]: '#DD8452', DETS[2]: '#55A868', DETS[3]: '#8172B3'}
TAU2 = [round(0.05*i, 2) for i in range(1, 21)]
def tkey(t, l): return t.astype(np.int64)*(1 << 32) + l.astype(np.int64)
def csf():
    for f in sorted((OUT/'cc'/'csf').glob('*/prep.json')):
        pj = json.loads(f.read_text()); g = pj['site']; lo = np.array(pj['box_lo']); hi = np.array(pj['box_hi']); z = loadz(OUT/'jdcc'/'csf'/f'{g}_ground.npz'); gk = np.sort(tkey(z['tile'], z['local']))
        X, Tt, Ll = D3.load_region(pj['tiles'], lambda q: ((q[:, :2] >= lo[:2]) & (q[:, :2] <= hi[:2])).all(1)); st = max(1, len(X)//3_000_000); X, Tt, Ll = X[::st], Tt[::st], Ll[::st]; gm = np.isin(tkey(Tt, Ll), gk)
        fig, ax = plt.subplots(figsize=(6, 6)); ax.scatter(X[~gm, 0], X[~gm, 1], s=.05, c='#BBBBBB', lw=0, rasterized=True, label='지면 아님'); ax.scatter(X[gm, 0], X[gm, 1], s=.4 if gm.sum() > 1000 else 6, c='#8C564B', lw=0, rasterized=True, label='지면')
        ax.set_aspect('equal'); ax.set_title(f'{g}: CSF(기본값) 위에서 본 분류'); ax.legend(fontsize=6, markerscale=8)
        rec = json.loads((OUT/'jdcc'/'csf'/'csf_records.json').read_text()).get(g, {}); note = f"전체 {pj['points']:,}점, 지면 {rec.get('ground', 0):,}점, 지면 아님 {rec.get('offground', 0):,}점(그림은 {st}점마다 하나)"
        fig.text(.01, .01, note, fontsize=6); fn = f'csf_{g.replace(" ", "_")}'; fig.savefig(FD/f'{fn}.png', dpi=200); plt.close(fig); dump(FD/f'{fn}.json', dict(at=now(), site=g, note=note, stride=st)); print('FIG', fn, flush=True)
def curves():
    for prior in PRIORS:
        S = pd.read_csv(OUT/'surfaces'/SUB/f'surfaces_{prior}.csv.gz', usecols=['surface', 'detection', 'surface_kind']); Dz = loadz(OUT/'jd'/f'detect_{prior}.npz', ['patch']); N = len(Dz['patch'])
        det_row = S.detection.to_numpy(); out = {}
        for cnd in ['1~3단계', '상한']:
            pc = loadz(JD/'pieces'/f'{prior}__{cnd}.npz', ['surf', 'kind']); z = loadz(D7.ED/f'{prior}__{cnd}.npz', ['t_dist', 't_obs05', 't_case', 't_piece', 't_kind'])
            sp = pc['surf']; row = np.where(sp >= 0, sp, N + (-1 - sp)); pdet = det_row[row]; tdet = pdet[z['t_piece']]; mA = z['t_obs05'] & (z['t_case'] != 5) & np.isfinite(z['t_dist']); out[cnd] = (tdet, z['t_dist'], mA, z['t_kind'])
        for kv, kn in [(1, '지붕'), (2, '벽')]:
            fig, ax = plt.subplots(figsize=(5, 3.4)); meta = {}
            for dn in DETS:
                for cnd, alpha, ls in [('1~3단계', 1, '-'), ('상한', .3, '-')]:
                    tdet, d, mA, tk = out[cnd]; m = mA & (tdet == dn) & (tk == kv)
                    if m.sum() < 400: continue
                    y = [100*(d[m] <= t).mean() for t in TAU2]; ax.plot(TAU2, y, ls, c=DC[dn], alpha=alpha, lw=1.4 if alpha == 1 else 3, label=dn if cnd == '1~3단계' else None); meta[f'{cnd}|{dn}'] = dict(area_m2=m.sum()/400, accuracy_pct=y)
            for t in (0.15, 0.30): ax.axvline(t, ls=':', c='k', lw=.6)
            ax.set_xlabel('허용 오차 (m)'); ax.set_ylabel('정확성 (%)'); ax.set_ylim(0, 100); ax.legend(fontsize=6); ax.set_title(f'{PN[prior]} {kn}: 탐지 결과마다 정확성(진한 선 1~3단계, 옅은 굵은 선 상한)')
            fn = f'e5_curves_{prior}_{kv}'; fig.tight_layout(); fig.savefig(FD/f'{fn}.png', dpi=200); plt.close(fig); dump(FD/f'{fn}.json', dict(at=now(), rule='넓이 400 점(1 m²) 미만 묶음은 그리지 않음', **jsafe(meta))); print('FIG', fn, flush=True)
def cases():
    SB, B = D7.sites_of_scope(); site_of = {b: s for s, bl in SB.items() for b in bl}
    e1 = pd.read_csv(TD/SUB/'e5_by_building.csv'); S = pd.read_csv(OUT/'surfaces'/SUB/'surfaces_LoD2.csv.gz'); Dz = loadz(OUT/'jd'/'detect_LoD2.npz', ['core', 'patch']); N = len(Dz['patch'])
    # 1~3단계 F 가 10동 가운데 중앙인 건물: 건물마다 F 는 e1 셈과 같은 규칙으로(조각 점)
    z = loadz(D7.ED/'LoD2__1~3단계.npz'); pc = loadz(JD/'pieces'/'LoD2__1~3단계.npz', ['building']); th = loadz(D7.PREV/'eval_v6'/'thin_10.npz', ['keep_0050']); gb = loadz(D7.PREV/'eval_v6'/'thin_10.npz', ['kind'])
    mA = z['t_obs05'] & (z['t_case'] != 5) & np.isfinite(z['t_dist']); tb = pc['building'][z['t_piece']]; Fb = {}
    for b in sorted(set(S.building)):
        m = mA & (tb == b); Fb[b] = 100*(z['t_dist'][m] <= .15).mean() if m.any() else np.nan
    order = sorted([b for b in Fb if np.isfinite(Fb[b])], key=lambda b: Fb[b]); bmed = order[len(order)//2]
    ch = e1[(e1.det == '유의한 변화 있음') & e1.data.str.startswith('LoD2')].groupby('building').apply(lambda g: (g.d_mean_m*g.measured_area_m2).sum()/max(g.measured_area_m2.sum(), 1e-9)); bmax = ch.drop(bmed, errors='ignore').idxmax()
    why = {bmed: f'1~3단계 정확성(0.15 m, 건물 목표 점)이 10동 가운데 중앙({Fb[bmed]:.1f} %)', bmax: f"'유의한 변화 있음'의 거리 평균이 가장 큼({ch[bmax]:.3f} m)"}
    for b, reason in why.items():
        s = S[(S.building == b) & (S.source == '사전 정보 국소 표면')].copy(); rows = s.index.to_numpy(); xy = Dz['core'][rows, :2]
        fig = plt.figure(figsize=(11, 7)); a1 = fig.add_subplot(2, 2, 1); a2 = fig.add_subplot(2, 2, 2); a3 = fig.add_subplot(2, 1, 2)
        for dn in DETS[:3]:
            m = (s.detection == dn).to_numpy(); a1.scatter(xy[m, 0], xy[m, 1], s=.3, c=DC[dn], lw=0, label=dn, rasterized=True)
        a1.set_aspect('equal'); a1.legend(fontsize=6, markerscale=10); a1.set_title('탐지 결과(사전 정보 국소 표면)')
        d = s['target_dist_m|1~3단계'].to_numpy(); sc = a2.scatter(xy[:, 0], xy[:, 1], s=.3, c=np.clip(d, 0, 1), cmap='magma_r', vmin=0, vmax=1, lw=0, rasterized=True); plt.colorbar(sc, ax=a2, label='깊이 목표의 거리 (m, 1 m 에서 자름)'); a2.set_aspect('equal'); a2.set_title('1~3단계 깊이 목표의 거리')
        k = np.nanargmax(np.where(np.isfinite(d), d, -1)); y0 = Dz['core'][rows[k], 1]; sel = np.abs(Dz['core'][rows, 1] - y0) <= .125
        x0, x1 = xy[sel, 0].min() - 3, xy[sel, 0].max() + 3; cz = Dz['core'][rows[sel], 2]
        X, _, _ = D3.load_region(B[b]['tiles'], lambda q: (np.abs(q[:, 1] - y0) <= .25) & (q[:, 0] >= x0) & (q[:, 0] <= x1)); G = np.concatenate([np.load(WI/'points'/t/'gt_xyz.npy') for t in B[b]['tiles']]).astype(np.float64); G = G[(np.abs(G[:, 1] - y0) <= .25) & (G[:, 0] >= x0) & (G[:, 0] <= x1)]
        pcs = loadz(JD/'pieces'/'LoD2__1~3단계.npz', ['c', 'surf']); pm = np.isin(pcs['surf'], rows[sel])
        a3.scatter(X[:, 0], X[:, 2], s=.2, c='#999999', lw=0, label='MVS 점', rasterized=True); a3.scatter(G[:, 0], G[:, 2], s=.2, c='k', lw=0, label='기준 자료', rasterized=True)
        a3.scatter(Dz['core'][rows[sel], 0], cz, s=3, c='#55A868', label='사전 정보(국소 표면 핵심점)'); a3.scatter(pcs['c'][pm, 0], pcs['c'][pm, 2], s=3, c='#A8202E', label='깊이 목표(1~3단계)')
        a3.set_xlim(x0, x1); a3.set_ylim(cz.min() - 5, cz.max() + 5); a3.set_aspect('equal'); a3.legend(fontsize=6, markerscale=4, loc='upper left', bbox_to_anchor=(1.01, 1)); a3.set_title(f'단면 y = {y0:.2f} ± 0.25 m(이 건물 거리가 가장 큰 국소 표면을 지남)'); a3.set_xlabel('x (m)'); a3.set_ylabel('높이 z (m)')
        fig.suptitle(f'LoD2 {b}: {reason}'); fig.text(.01, .005, '영상 조각은 하지 않음(카메라 투영·영상 읽기 필요). 기준 자료는 색칠·겹치기에만.', fontsize=6); fig.tight_layout(rect=(0, .02, 1, .97))
        fn = f'case_{b}'; fig.savefig(FD/f'{fn}.png', dpi=200); plt.close(fig); dump(FD/f'{fn}.json', dict(at=now(), building=b, reason=reason, section_y=float(y0), building_accuracy_015=Fb)); print('FIG', fn, flush=True)
if __name__ == '__main__':
    for a in (sys.argv[1:] or ['csf', 'curves', 'cases']): {'csf': csf, 'curves': curves, 'cases': cases}[a]()
