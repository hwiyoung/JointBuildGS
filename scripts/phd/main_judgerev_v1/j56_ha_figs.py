"""묶음 하(덧붙임 6) 정량 표 짝 그림: fig30_strength_box(t43), fig31_wall_loss_bar(t44), fig32_step3_hist(t45). 그림 안 글 짧게, 숫자는 그림 아래 한 줄. 151동.
-> /docs/full/figures/하/. 사용: JR_STAGE=full run.sh j56_ha_figs.py [fig30 fig31 fig32]"""
from jr_common import *
import pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7, 'axes.linewidth': .5})
SUB = '하'; FT = FG/SUB; FT.mkdir(parents=True, exist_ok=True); TT = TD/SUB; HD = JR/'ha'
DATA = ['LoD2 지붕', 'LoD2 벽', '항공 LiDAR 지붕', '항공 LiDAR 벽']
def save(fig, name, meta):
    fig.savefig(FT/f'{name}.png', dpi=200, bbox_inches='tight', pad_inches=.06); plt.close(fig); dump(FT/f'{name}.json', dict(at=now(), figure=name, **meta, scientific_verdict=None)); print('FIG', name, flush=True)
def fig30():
    d = pd.read_csv(TT/'t43_strength.csv'); d = d[(d.case == '전체')]; fig, axs = plt.subplots(1, 2, figsize=(9, 3), sharey=True); txt = []
    for ax, tau in zip(axs, [.15, .30]):
        st = []; pos = []
        for i, dn in enumerate(DATA):
            r = d[(d.data == dn) & np.isclose(d.tau, tau)]
            if not len(r): continue
            r = r.iloc[0]
            for j, (k, col) in enumerate([('right', '#1D9E75'), ('wrong', '#D85A30')]):
                st.append(dict(whislo=r[f'{k}_p05'], q1=r[f'{k}_p25'], med=r[f'{k}_p50'], q3=r[f'{k}_p75'], whishi=r[f'{k}_p95'], fliers=[], label=('맞음' if k == 'right' else '틀림'))); pos.append(i*3 + j)
            if tau == .15: txt.append(f'{dn} {r.p_wrong_weaker:.2f}')
        b = ax.bxp(st, positions=pos, widths=.7, showfliers=False, patch_artist=True)
        for p_, (pa) in zip(pos, b['boxes']): pa.set_facecolor('#1D9E75' if p_ % 3 == 0 else '#D85A30'); pa.set_alpha(.6)
        ax.set_xticks([i*3 + .5 for i in range(len(DATA))]); ax.set_xticklabels(DATA, fontsize=6); ax.set_yscale('log'); ax.set_title(f'τ {tau:.2f} m · 초록 맞음 · 주황 틀림', fontsize=7); ax.grid(axis='y', alpha=.2)
    axs[0].set_ylabel('σ (m, 클수록 약함) · 상자 25–75, 수염 5–95 %')
    fig.text(.5, -.05, '151동 판단 판 · 틀린 쪽이 더 약할 확률(τ 0.15): ' + ' / '.join(txt), ha='center', fontsize=6)
    save(fig, 'fig30_strength_box', dict(table='t43_strength'))
def fig31():
    d = pd.read_csv(TT/'t44_wall_loss.csv'); d = d[np.isclose(d.tau, .15)]; fig, axs = plt.subplots(1, 4, figsize=(13, 3.2)); txt = []
    order = list(dict.fromkeys(d.stage)); cm = plt.get_cmap('tab20')
    for ax, (pr, sn) in zip(axs, [('LoD2', '벽'), ('항공 LiDAR', '벽'), ('LoD2', '지붕'), ('항공 LiDAR', '지붕')]):
        g = d[(d.prior == pr) & (d.surface == sn)]
        ax.barh(range(len(g)), g.area_m2, color=[cm(order.index(s) % 20) for s in g.stage]); ax.set_yticks(range(len(g))); ax.set_yticklabels(g.stage, fontsize=5); ax.invert_yaxis(); ax.set_xlabel('잃은 넓이 m²')
        ax.set_title(f'{pr} {sn}' + (' (비교용)' if sn == '지붕' else ''), fontsize=7); ax.grid(axis='x', alpha=.2)
        if len(g): txt.append(f'{pr} {sn} {g.lost_m2.iloc[0]:,.0f} m² ({g.lost_pct_of_truth.iloc[0]:.1f} %)')
    fig.text(.5, -.06, '151동, τ 0.15, 영상 단독으로 덮이나 판단으로 안 덮이는 참값 점 · 잃은 넓이(참값 대비): ' + ' / '.join(txt), ha='center', fontsize=6)
    fig.tight_layout(); save(fig, 'fig31_wall_loss_bar', dict(table='t44_wall_loss', tau=.15))
def fig32():
    z = json.loads((HD/'t45_hist.json').read_text()); b = np.array(z['bins']); c = (b[:-1] + b[1:])/2; w = b[1] - b[0]; txt = []
    d = pd.read_csv(TT/'t45_step3_change_dist.csv'); pan = [(pr, sn) for pr, sn in [('LoD2', '지붕'), ('LoD2', '벽'), ('항공 LiDAR', '지붕'), ('항공 LiDAR', '벽')] if any(k.startswith(f'{pr}|{sn}|') for k in z['hist'])]
    fig, axs = plt.subplots(1, len(pan), figsize=(3*len(pan), 2.6))
    for ax, (pr, sn) in zip(axs, pan):
        for case, col in [('변화', '#378ADD'), ('오관측', '#D85A30')]:
            h = z['hist'].get(f'{pr}|{sn}|{case}')
            if h is None: continue
            h = np.array(h, float)*.0625; ax.bar(c, h, w*.95, color=col, alpha=.55, label=case)
        ax.axvline(.5, c='k', lw=.6); ax.set_title(f'{pr} {sn}', fontsize=7); ax.set_xlabel('일관된 점 비율'); ax.grid(axis='y', alpha=.2)
        for case in ['변화', '오관측']:
            r = d[(d.prior == pr) & (d.surface == sn) & (d.case == case)]
            if len(r): txt.append(f'{pr} {sn} {case} 중앙 {r.ratio_p50.iloc[0]:.2f}')
    axs[0].set_ylabel('넓이 m²'); axs[0].legend(fontsize=5)
    fig.text(.5, -.08, '151동 판단 판, ③으로 간 패치(창 영상 점 4개 이상; 항공 LiDAR 벽은 사전 정보 패치 없음) · ' + ' / '.join(txt), ha='center', fontsize=6)
    save(fig, 'fig32_step3_hist', dict(table='t45_step3_change_dist', source='jr_full/ha/t45_hist.json'))
if __name__ == '__main__':
    for n in sys.argv[1:] or ['fig30', 'fig31', 'fig32']: globals()[n]()
