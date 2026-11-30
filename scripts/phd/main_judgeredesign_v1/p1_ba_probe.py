"""2.1-3 시험: 자세를 푼 번들 조정(카메라 위치 관측 포함) 한 번의 시간·결과, 잡음 넣은 번들 조정 한 번. 결과는 확인용(설정 잠금 전 시험)."""
import json, time, numpy as np, pycolmap
from pathlib import Path
W = Path('/art/phase-payloads/phd/main_widen0_v2/PHD-MAIN-WIDEN0-v2'); OPF = Path('/art/phase-payloads/p0-audit/data/work/opf/opf')
def priors(r):
    cl = {c['id']: Path(c['uri']).name for c in json.loads((OPF/'camera_list.json').read_text())['cameras']}
    pc = {cl[c['id']]: c['geolocation'] for c in json.loads((OPF/'projected_input_cameras.json').read_text())['captures']}
    P, out = [], {}
    for iid, im in r.images.items():
        g = pc[im.name]; pos = np.array(g['position']); sg = np.array(g['sigmas'])
        if np.linalg.norm(im.projection_center() - pos) <= 1.0: out[iid] = (pos, sg)   # 시험: 2 m 넘게 벗어난 3대 뺌
    return out
def ba(r, pri, pos_override=None, threads=8):
    PP = []
    for iid, (pos, sg) in pri.items():
        pp = pycolmap.PosePrior(); pp.corr_data_id = r.image(iid).data_id; pp.position = pos if pos_override is None else pos_override[iid]
        pp.position_covariance = np.diag(sg**2); pp.coordinate_system = pycolmap.PosePriorCoordinateSystem.CARTESIAN; PP.append(pp)
    cfg = pycolmap.BundleAdjustmentConfig()
    for iid in r.images: cfg.add_image(iid)
    o = pycolmap.BundleAdjustmentOptions(); o.print_summary = False; o.ceres.solver_options.num_threads = threads; o.refine_principal_point = False
    po = pycolmap.PosePriorBundleAdjustmentOptions(); po.alignment_ransac.random_seed = 0
    t0 = time.time(); a = pycolmap.create_pose_prior_bundle_adjuster(o, po, cfg, PP, r); s = a.solve(); return s, time.time() - t0
def reproj(r):
    e = []
    for iid, im in r.images.items():
        cam = im.camera
        for p2 in im.points2D:
            if p2.has_point3D():
                X = r.points3D[p2.point3D_id].xyz; cw = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world; uv = cam.img_from_cam(cw * X)
                e.append(uv - p2.xy if uv is not None else [np.nan, np.nan])
    return np.array(e)
r = pycolmap.Reconstruction(str(W/'mvs/full/sparse')); pri = priors(r)
C0 = {i: im.projection_center() for i, im in r.images.items()}; X0 = {k: p.xyz.copy() for k, p in r.points3D.items()}
d = np.array([C0[i] - pri[i][0] for i in pri]); print('centre - prior (m) median abs', np.median(np.abs(d), 0), 'max', np.abs(d).max(0))
t0 = time.time(); e = reproj(r); print('reproj before', e.shape, np.sqrt(np.nanmean(e**2,0)), np.sqrt(np.nanmean((e**2).sum(1))), np.isnan(e[:,0]).sum(), round(time.time()-t0,1))
s, t = ba(r, pri); print('BA ref', t, s.num_iterations if hasattr(s,'num_iterations') else '', s.termination_type, s.initial_cost if hasattr(s,'initial_cost') else '', s.final_cost if hasattr(s,'final_cost') else '')
e = reproj(r); print('reproj after', np.sqrt(np.nanmean(e**2,0)), np.sqrt(np.nanmean((e**2).sum(1))), np.isnan(e[:,0]).sum())
C1 = {i: im.projection_center() for i, im in r.images.items()}; dc = np.array([C1[i] - C0[i] for i in r.images]); print('camera moved median/max', np.median(np.abs(dc), 0), np.abs(dc).max(0))
dx = np.array([r.points3D[k].xyz - X0[k] for k in X0 if k in r.points3D]); print('points moved median/p95', np.median(np.abs(dx), 0), np.percentile(np.abs(dx), 95, 0), len(dx), len(r.points3D))
# 잡음 한 번
rng = np.random.default_rng(0); sig = 0.67; Xr = {k: p.xyz.copy() for k, p in r.points3D.items()}
t0 = time.time()
for iid in r.images:
    im = r.image(iid); pts = im.points2D
    for p2 in pts: p2.xy = p2.xy + rng.normal(0, sig, 2)
print('noise set', round(time.time()-t0,1)); e2 = reproj(r); print('reproj with noise', np.sqrt(np.nanmean(e2**2,0)))
po = {i: pri[i][0] + rng.normal(0, 1, 3)*pri[i][1] for i in pri}
s, t = ba(r, pri, po); print('BA noise', t, getattr(s,'num_iterations',''), s.termination_type)
dx = np.array([r.points3D[k].xyz - Xr[k] for k in Xr]); print('noise point moved std', dx.std(0), np.median(np.abs(dx), 0))
