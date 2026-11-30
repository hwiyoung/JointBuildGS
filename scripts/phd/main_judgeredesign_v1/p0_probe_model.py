"""2.1 확인: COLMAP 모형 크기·좌표계, OPF 카메라 위치 관측과의 대응. 읽기만."""
import json, sys, numpy as np, pycolmap
from pathlib import Path
W = Path('/art/phase-payloads/phd/main_widen0_v2/PHD-MAIN-WIDEN0-v2'); OPF = Path('/art/phase-payloads/p0-audit/data/work/opf/opf')
for nm, p in [('widen0_full', W/'mvs/full/sparse'), ('p0_global', Path('/art/phase-payloads/p0-audit/data/work/mvs/colmap_dense/sparse'))]:
    r = pycolmap.Reconstruction(str(p)); print(nm, r.summary())
    obs = sum(len(pt.track.elements) for pt in r.points3D.values()); print(' obs', obs)
    cams = list(r.cameras.values()); print(' cams', [ (c.model, c.width, c.height, list(c.params)) for c in cams])
    names = {im.name: im for im in r.images.values()}; first = sorted(names)[:2]; 
    for n in first: im = names[n]; print(' ', n, im.projection_center(), im.num_points2D(), im.has_pose)
cl = json.loads((OPF/'camera_list.json').read_text()); pc = json.loads((OPF/'projected_input_cameras.json').read_text())
print(list(cl.keys()), cl['cameras'][0] if 'cameras' in cl else None)
print(pc['captures'][0])
