"""3.4 정밀도 지도(James 외 2017 몬테카를로): 자세를 푼 번들 조정(카메라 위치 관측 포함)을 잡음을 넣어 되풀이해 접합점 X·Y·Z 표준편차를 구한다.
참값 읽지 않음. 결과: /out/precision/
  ref/            오차를 넣지 않은 기준 번들 조정 모형(COLMAP 이진), ref.json(재투영 RMS = 영상 관측 잡음, 시간, 수렴)
  blocks/b<번호>.npz  되풀이 묶음(25회)마다 접합점 (x − x_ref) 합·제곱합, 되풀이마다 수렴·반복 수·시간
사용: run.sh d1_precision.py ref | run.sh d1_precision.py mc <작업자 수> <되풀이 끝(500, 1000, ...)> [스레드]"""
import os, sys, json, time
import numpy as np, pycolmap
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from jd_common import cfg, V, now, dump, savez, loadz, progress, PMD, sha, CFG
C = cfg(); PM = C['precision_map']; BLK = 25
REF = PMD/'ref'; BD = PMD/'blocks'; BD.mkdir(parents=True, exist_ok=True)
OPF = Path(V(C, 'inputs', 'camera_position_observations')).parent
def priors(r):
    cl = {c['id']: Path(c['uri']).name for c in json.loads((OPF/'camera_list.json').read_text())['cameras']}
    pc = {cl[c['id']]: c['geolocation'] for c in json.loads((OPF/'projected_input_cameras.json').read_text())['captures']}
    out, excl = {}, {}
    for iid, im in r.images.items():
        pos = np.array(pc[im.name]['position'], float); sg = np.array(pc[im.name]['sigmas'], float); gap = float(np.linalg.norm(im.projection_center() - pos))
        if gap > 1.0: excl[im.name] = gap      # 설정 excluded_position_observations([제안])
        else: out[iid] = (pos, sg)
    return out, excl
def options(threads, max_it):
    o = pycolmap.BundleAdjustmentOptions(); o.print_summary = False; o.refine_focal_length = True; o.refine_principal_point = False; o.refine_extra_params = True
    so = o.ceres.solver_options; so.num_threads = threads; so.max_num_iterations = max_it
    so.function_tolerance = 1e-6; so.gradient_tolerance = 1e-10; so.parameter_tolerance = 1e-8   # Ceres 기본 수렴 조건([제안]; COLMAP 은 함수 허용치 0)
    return o
def ba(r, pri, pos, threads, max_it):
    PP = []
    for iid, (p0, sg) in pri.items():
        pp = pycolmap.PosePrior(); pp.corr_data_id = r.image(iid).data_id; pp.position = pos[iid]; pp.position_covariance = np.diag(sg**2); pp.coordinate_system = pycolmap.PosePriorCoordinateSystem.CARTESIAN; PP.append(pp)
    cfg_ = pycolmap.BundleAdjustmentConfig()
    for iid in r.images: cfg_.add_image(iid)
    po = pycolmap.PosePriorBundleAdjustmentOptions(); po.alignment_ransac.random_seed = 0
    t0 = time.time(); s = pycolmap.create_pose_prior_bundle_adjuster(options(threads, max_it), po, cfg_, PP, r).solve(); txt = s.summary() if callable(getattr(s, 'summary', None)) else str(s)
    it = None
    for ln in str(txt).splitlines():
        if 'Iterations' in ln or 'iterations' in ln:
            try: it = int(ln.split()[-1])
            except Exception: pass
    return dict(seconds=time.time() - t0, termination=str(s.termination_type).split('.')[-1], iterations=it)
def residuals(r):
    e = []
    for im in r.images.values():
        cam = im.camera; cw = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
        for p2 in im.points2D:
            if p2.has_point3D():
                uv = cam.img_from_cam(cw*r.points3D[p2.point3D_id].xyz); e.append(uv - p2.xy if uv is not None else [np.nan, np.nan])
    return np.array(e)
def ref():
    r = pycolmap.Reconstruction(V(C, 'inputs', 'colmap_model')); pri, excl = priors(r); e0 = residuals(r)
    info = ba(r, pri, {i: v[0] for i, v in pri.items()}, int(os.environ.get('JD_THREADS', 32)), 1000)
    e = residuals(r); REF.mkdir(parents=True, exist_ok=True); r.write(str(REF))
    ids = np.array(sorted(r.points3D)); X = np.array([r.points3D[k].xyz for k in ids]); tl = np.array([r.points3D[k].track.length() for k in ids])
    savez(PMD/'ref_points.npz', ids=ids, xyz=X, track_length=tl)
    rms = np.sqrt(np.nanmean(e**2, 0)); out = dict(at=now(), config_sha256=sha(CFG), scientific_verdict=None, ba=info, excluded_position_observations=excl, priors_used=len(pri), images=len(r.images), points3D=len(ids),
               observations=int(len(e)), reproj_rms_before_xy_px=np.sqrt(np.nanmean(e0**2, 0)).tolist(), reproj_rms_xy_px=rms.tolist(), reproj_rms_2d_px=float(np.sqrt(np.nanmean((e**2).sum(1)))),
               image_noise_px=rms.tolist(), image_noise_rule=PM['image_noise_px'][0], focal_px=list(next(iter(r.cameras.values())).params))
    dump(PMD/'ref.json', out); progress(f"3.4 기준 번들 조정 끝: {info}, 재투영 RMS x·y {rms.round(4).tolist()} px, 위치 관측 {len(pri)}대(뺀 것 {len(excl)})"); print(json.dumps(out, ensure_ascii=False)[:1500])
_W = {}
def _init(threads):
    r = pycolmap.Reconstruction(str(REF)); pri, _ = priors(r); R = json.loads((PMD/'ref.json').read_text()); z = loadz(PMD/'ref_points.npz')
    obs = []  # (image_id, point2D_idx, x, y)
    for iid, im in r.images.items():
        for k, p2 in enumerate(im.points2D): obs.append((iid, k, p2.xy[0], p2.xy[1]))
    poses = {iid: im.frame.rig_from_world if hasattr(im.frame, 'rig_from_world') else None for iid, im in r.images.items()}
    cams = {cid: np.array(c.params) for cid, c in r.cameras.items()}
    _W.update(r=r, pri=pri, sig=np.array(R['image_noise_px']), ids=z['ids'], X0=z['xyz'], obs=obs, poses={i: pycolmap.Rigid3d(p.rotation, p.translation) for i, p in poses.items()}, cams=cams, threads=threads)
def _reset():
    r = _W['r']
    for k, x in zip(_W['ids'], _W['X0']): r.points3D[int(k)].xyz = x
    for iid, p in _W['poses'].items(): r.image(iid).frame.rig_from_world = pycolmap.Rigid3d(p.rotation, p.translation)
    for cid, pr in _W['cams'].items(): r.cameras[cid].params = pr
def run_block(b):
    f = BD/f'b{b:04d}.npz'
    if f.exists(): return b, 'done'
    r = _W['r']; S = np.zeros_like(_W['X0']); S2 = np.zeros_like(_W['X0']); recs = []; seed0 = V(C, 'precision_map', 'seed')
    for it in range(b*BLK, (b + 1)*BLK):
        _reset(); rng = np.random.default_rng(seed0 + it); sig = _W['sig']
        nz = rng.normal(0, 1, (len(_W['obs']), 2))*sig[None, :]
        for (iid, k, x, y), dv in zip(_W['obs'], nz): r.image(iid).points2D[k].xy = np.array([x + dv[0], y + dv[1]])
        pos = {i: p0 + rng.normal(0, 1, 3)*sg for i, (p0, sg) in _W['pri'].items()}
        info = ba(r, _W['pri'], pos, _W['threads'], 1000); X = np.array([r.points3D[int(k)].xyz for k in _W['ids']]); D = X - _W['X0']; S += D; S2 += D*D; info['iteration'] = it; recs.append(info)
    # 2차원 관측 되돌림(다음 묶음 _reset 은 3차원·자세만 되돌리므로)
    for (iid, k, x, y) in _W['obs']: r.image(iid).points2D[k].xy = np.array([x, y])
    savez(f, S=S, S2=S2, n=np.array(BLK), rec=np.array(json.dumps(recs))); return b, recs
def mc(workers, end, threads):
    blocks = [b for b in range(end // BLK) if not (BD/f'b{b:04d}.npz').exists()]; t0 = time.time(); progress(f'3.4 되풀이 시작: 묶음 {len(blocks)}개(되풀이 {len(blocks)*BLK}), 작업자 {workers} x 스레드 {threads}')
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(threads,)) as ex:
        for b, recs in ex.map(run_block, blocks):
            print('BLOCK', b, round(time.time() - t0), recs if isinstance(recs, str) else [(x['seconds'], x['iterations'], x['termination']) for x in recs[:3]], flush=True)
    progress(f'3.4 되풀이 {end}회까지 끝: {time.time() - t0:.0f} s')
if __name__ == '__main__':
    if sys.argv[1] == 'ref': ref()
    elif sys.argv[1] == 'mc': mc(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 8)
