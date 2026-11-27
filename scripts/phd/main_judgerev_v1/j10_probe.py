"""묶음 아 사전 점검(값 안 바꿈): 저장된 평가 파일 열, 드론 LiDAR 분류 값."""
from jr_common import *
z = np.load('/out/jr/eval_v2/LoD2__판 4 v2.npz', mmap_mode='r')
for k in z.files: a = z[k]; print(k, a.dtype, a.shape)
p = np.load('/out/jr/pieces/LoD2__새 판.npz'); print('pieces', {k: (p[k].dtype, p[k].shape) for k in p.files})
DT = np.dtype([('x','<f8'),('y','<f8'),('z','<f8'),('cls','u1'),('multi','u1')])
a = np.memmap('/art/phase-payloads/phd/main_widen0_v2/PHD-MAIN-WIDEN0-v2/inputs/points/6909_53360/uls.bin', mode='r', dtype=DT)
u, c = np.unique(np.asarray(a['cls'][::50]), return_counts=True); print('uls cls', dict(zip(u.tolist(), c.tolist())))
