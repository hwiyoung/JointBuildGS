"""2.4 확인: 항공 LiDAR LAZ(분류 있음)와 WIDEN0 als_xyz(분류 없음)의 좌표 관계(같은 점인지, 높이 차). 참값 읽지 않음."""
from jd_common import *
import laspy
from scipy.spatial import cKDTree
t = '6910_53360'; A = np.load(WI/'points'/t/'als_xyz.npy').astype(np.float64); x0, x1, y0, y1 = tile_core(t)
L = laspy.read('/art/phase-payloads/p0-audit/data/raw/als/691_5336.laz'); X = np.c_[L.x, L.y, L.z] - np.array([690953, 5336071, 604.]); c = np.asarray(L.classification)
m = (X[:, 0] >= x0) & (X[:, 0] < x1) & (X[:, 1] >= y0) & (X[:, 1] < y1); X = X[m]; c = c[m]; print('laz in tile', len(X), 'als_xyz', len(A))
d, j = cKDTree(X).query(A, workers=24); print('als_xyz -> laz nn dist p50/p95/max', np.percentile(d, [50, 95, 100])); dz = A[:, 2] - X[j, 2]; print('dz p50', np.median(dz), 'classes of matched', dict(zip(*np.unique(c[j], return_counts=True))))
d2, j2 = cKDTree(X[:, :2]).query(A[:, :2], workers=24); print('xy nn p50', np.median(d2), 'dz(xy match) p50/p5/p95', np.percentile(A[:, 2] - X[j2, 2], [50, 5, 95]))
