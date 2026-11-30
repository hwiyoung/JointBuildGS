"""2.4·2.5 사전 확인(참값 읽지 않음): 한 구역(6910_53360)의 MVS 점 간격, 항공 LiDAR 밀도."""
from jd_common import *
from scipy.spatial import cKDTree
t = '6910_53360'; X = np.load(WI/'points'/t/'mvs_a_xyz.npy', mmap_mode='r'); print('mvs points', len(X), X.dtype)
rng = np.random.default_rng(0); s = np.sort(rng.choice(len(X), 2_000_000, replace=False)); Xs = np.asarray(X[s], np.float64)
x0, x1, y0, y1 = tile_core(t); m = (np.asarray(X[:, 0]) >= x0 + 40) & (np.asarray(X[:, 0]) < x0 + 60) & (np.asarray(X[:, 1]) >= y0 + 40) & (np.asarray(X[:, 1]) < y0 + 60); Xc = np.asarray(X[m], np.float64)
d, _ = cKDTree(Xc).query(Xc[rng.choice(len(Xc), 100000, replace=False)], k=2, workers=24); print('mvs 20x20 m block points', len(Xc), 'per m2(평면)', len(Xc)/400, 'nn spacing median', np.median(d[:, 1]), 'p90', np.percentile(d[:, 1], 90))
A = np.load(WI/'points'/t/'als_xyz.npy'); print('als points', len(A), 'per m2(평면, 구역 100x100)', len(A)/1e4)
d, _ = cKDTree(A).query(A[rng.choice(len(A), 50000, replace=False)], k=2, workers=24); print('als nn spacing median', np.median(d[:, 1]))
tr = cKDTree(A[:, :2]); c = A[rng.choice(len(A), 20000, replace=False), :2]
for r in [.18, .5, 1., 1.5, 2.]: n = tr.query_ball_point(c, r, return_length=True, workers=24); print('als points in xy disk r', r, 'median', np.median(n), 'p10', np.percentile(n, 10))
