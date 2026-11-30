"""묶음 하3 4절 점검: _v2 그림과 하2 그림의 픽셀 차이가 범례 상자(앞·뒤 합, 4 px 여유(범례 테두리 선이 계산 상자보다 3 px 위에 그려짐)) 안에만 있는지. -> /docs/full/tables/하3/checks_legend_v2.json"""
from jr_common import *
from PIL import Image
G = FG/'하3'; R = []
for j in sorted(G.glob('*_v2.json')):
    m = json.loads(j.read_text()); a = np.asarray(Image.open(FG/'하2'/(j.stem[:-3] + '.png')).convert('RGB')).astype(int); b = np.asarray(Image.open(j.with_suffix('.png')).convert('RGB')).astype(int)
    r = dict(figure=j.stem, same_size=a.shape == b.shape)
    if a.shape == b.shape:
        d = (a != b).any(2); box = np.zeros_like(d)
        for e in (m['legend_old_px'], m['legend_new_px']):
            x0, y0, x1, y1 = e; box[max(int(np.floor(y0)) - 4, 0):int(np.ceil(y1)) + 4, max(int(np.floor(x0)) - 4, 0):int(np.ceil(x1)) + 4] = True
        r.update(diff_px=int(d.sum()), diff_outside_legend_px=int((d & ~box).sum()), legend_box_px=[m['legend_old_px'], m['legend_new_px']], labels_new=m['legend_labels_new'])
    R.append(r); print(r['figure'], r.get('diff_px'), r.get('diff_outside_legend_px'), r['same_size'])
(TD/'하3').mkdir(parents=True, exist_ok=True); dump(TD/'하3'/'checks_legend_v2.json', dict(at=now(), rows=R, margin_px=4, all_zero_outside=all(r.get('diff_outside_legend_px', 1) == 0 for r in R), scientific_verdict=None))
