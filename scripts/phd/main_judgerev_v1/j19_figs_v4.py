"""묶음 자 fig12_pair_v2: viewer_v4 갈무리 png 넷(판단 분류·평가 x 방위 45°·225°)을 한 장으로, 넓이는 그림 아래 한 줄. 사용: run.sh j19_figs_v4.py"""
from jr_common import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7})
F4 = FG/'자'; VD = F4/'viewer_v4'; SH = VD/'shots'
for e in json.loads((VD/'index.json').read_text())['files']:
    if not e.get('picked'): continue
    nm = e['file'][:-5]; ims = {(v, l): SH/f'{nm}__{l}__{v}.png' for v in (45, 225) for l in ('judg', 'eval')}
    if not all(f.exists() for f in ims.values()): print('SKIP', nm, flush=True); continue
    fig, axs = plt.subplots(2, 2, figsize=(12, 9.5))
    for i, v in enumerate((45, 225)):
        for j, l in enumerate(('judg', 'eval')): axs[i, j].imshow(plt.imread(ims[(v, l)])); axs[i, j].axis('off'); axs[i, j].set_title(f"{dict(judg='판단 분류', eval='평가(패치, 규칙 B)')[l]} · 방위 {v}°", fontsize=9)
    meta = json.loads((VD/f'{nm}.json').read_text()); a = meta['areas']
    fig.text(.5, .03, meta['title'], ha='center', fontsize=8)
    fig.text(.5, .01, '평가 m²: 맞음 {:.1f} · 틀림 {:.1f} · 잴 수 없음 {:.1f}   판단 m²: '.format(*a['eval']) + ' · '.join(f"{x} {v:.1f}" for x, v in zip(['일치', '변화', '신규', '미관측', '오관측'], a['judg'])), ha='center', fontsize=8)
    fig.subplots_adjust(wspace=.02, hspace=.08, bottom=.05)
    fig.savefig(F4/f'fig12_pair_v2_{nm}.png', dpi=200, bbox_inches='tight', pad_inches=.06); plt.close(fig)
    dump(F4/f'fig12_pair_v2_{nm}.json', dict(at=now(), figure=f'fig12_pair_v2_{nm}', source=f'viewer_v4/{nm}.html 갈무리(헤드리스 크롬, 같은 층·시점, 1100 x 850 창, 화면 배율 2)', areas=a, why=meta['why'], marks=meta['marks'], scientific_verdict=None)); print('FIG', nm, flush=True)
