"""2.1-2 확인: OPF 카메라 위치 관측(GNSS, projected_input_cameras)과 모형 카메라 중심(Pix4D 보정 결과)의 차이 분포. 읽기만."""
import json, numpy as np, pycolmap
from pathlib import Path
W = Path('/art/phase-payloads/phd/main_widen0_v2/PHD-MAIN-WIDEN0-v2'); OPF = Path('/art/phase-payloads/p0-audit/data/work/opf/opf')
r = pycolmap.Reconstruction(str(W/'mvs/full/sparse'))
cl = {c['id']: Path(c['uri']).name for c in json.loads((OPF/'camera_list.json').read_text())['cameras']}
pc = {cl[c['id']]: c['geolocation'] for c in json.loads((OPF/'projected_input_cameras.json').read_text())['captures']}
cal = json.loads((OPF/'calibrated_cameras.json').read_text()); print(list(cal.keys())); print({k: (v if not isinstance(v, list) else v[:1]) for k, v in cal.items() if k != 'cameras'} if 'cameras' in cal else '')
if 'cameras' in cal: print(json.dumps(cal['cameras'][0])[:600])
d = []; sg = []
for im in r.images.values():
    g = pc[im.name]; d.append(im.projection_center() - np.array(g['position'])); sg.append(g['sigmas'])
d = np.array(d); sg = np.array(sg); a = np.linalg.norm(d, axis=1)
print('n', len(d), 'sigma median', np.median(sg, 0), 'p95', np.percentile(sg, 95, 0), 'max', sg.max(0))
for t in [.05, .1, .2, .5, 1, 2]: print('gap >', t, int((a > t).sum()))
print('normalised |d/sigma| median', np.median(np.abs(d/sg), 0), 'p99', np.percentile(np.abs(d/sg), 99, 0))
