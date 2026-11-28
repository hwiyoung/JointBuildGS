"""묶음 카 3절 민감도 t32: 설정 0·1 판단 판과 두 단독 판(10동), 정확성 r_g x 2, 완전성 반지름 0.0625·0.25 m, 솎기 간격 2.5·10 cm. τ = 0.15 m.
거리 = j33_score 결과(jr/eval_v6/sens), 분류·면 = 평가 파일(jr/eval_v2), 솎기 = jr/eval_v6/thin_10.npz. 참값은 채점에만. -> 표 카/t32_eval_sensitivity. 사용: run.sh j35_sens.py"""
from jr_common import *
import pandas as pd
import j11_tables as J11
E6 = json.loads((CJ/'judgerev_v1_eval_v1.json').read_text()); assert sha(CJ/'judgerev_v1_eval_v1.json') == json.loads((CJ/'judgerev_v1_eval_v1.lock.json').read_text())['config_sha256'], 'eval v1 config changed after lock'
SUB = '카'; TAU = E6['sensitivity']['tau_m'][0]; PN2 = {'새 판': '설정 0 판단', '설정 1 판단': '설정 1 판단', '영상 단독': '영상 단독', '사전 정보 단독': '사전 정보 단독'}
DATA = [('LoD2', 'LoD2 지붕', 1), ('LoD2', 'LoD2 벽', 2), ('ALS', '항공 LiDAR 지붕', 1), ('ALS', '항공 LiDAR 벽', 2)]
def main():
    T = Timer(); rows = []; th = np.load(JR/'eval_v6'/'thin_10.npz'); chk = dict(at=now(), scientific_verdict=None)
    for prior, dn, kk in DATA:
        for pl, pn in PN2.items():
            f = JR/'eval_v6'/'sens'/f'{prior}__{pl}.npz'
            if not f.exists(): rows.append(dict(data=dn, plan=pn, variant='확인 불가(거리 파일 없음)')); continue
            s = np.load(f); z = np.load(JR/'eval_v2'/f'{prior}__{pl}.npz', mmap_mode='r'); case = np.asarray(z['t_case']); kind = np.asarray(z['t_kind']); gk = np.asarray(z['g_kind'])
            assert np.array_equal(np.asarray(z['t_piece']), s['t_piece']) and np.array_equal(gk, th['kind'])
            base_m = s['t_obs05'] & (case != 5) & (kind == kk)
            def Pc(d): d = np.nan_to_num(d, nan=np.inf); m = base_m & np.isfinite(d); return 100*float((d[m] <= TAU).mean()) if m.any() else np.nan, 100*float((base_m & ~np.isfinite(d)).sum())/max(base_m.sum(), 1)
            def Rc(d, keep): d = np.nan_to_num(d, nan=np.inf); m = keep & (gk == kk); return 100*float((d[m] <= TAU).mean()) if m.any() else np.nan
            p0, dr0 = Pc(s['t_dist']); r0 = Rc(s['g_dist'], th['keep_0050']); f0 = J11.F_(p0, r0)
            V = [('본(r_g, 반지름 0.125 m, 5 cm)', s['t_dist'], s['g_dist'], 'keep_0050'), ('정확성 r_g x 2', s['t_dist_rg2'], s['g_dist'], 'keep_0050'),
                 ('완전성 반지름 0.0625 m', s['t_dist'], s['g_dist_r00625'], 'keep_0050'), ('완전성 반지름 0.25 m', s['t_dist'], s['g_dist_r025'], 'keep_0050'),
                 ('솎기 2.5 cm', s['t_dist'], s['g_dist'], 'keep_0025'), ('솎기 10 cm', s['t_dist'], s['g_dist'], 'keep_0100'), ('참고: 겹친 점만 뺌(솎지 않음)', s['t_dist'], s['g_dist'], 'keep_dedup')]
            for vn, td, gd, kp in V:
                p, dr = Pc(td); r = Rc(gd, th[kp]); F = J11.F_(p, r)
                rows.append(dict(data=dn, plan=pn, variant=vn, P_015=p, R_015=r, F_015=F, dP_pp=p - p0, dR_pp=r - r0, dF_pp=F - f0, dropped_pct=dr, truth_points=int((th[kp] & (gk == kk)).sum())))
            chk[f'{dn}|{pn}'] = dict(base_P=p0, base_R=r0)
    write(SUB, 't32_eval_sensitivity', pd.DataFrame(rows), f'3절 민감도(10동, τ = {TAU} m): 정확성 P(규칙 B-점), 완전성 R(솎은 점), F. d*_pp = 본과의 차이(%p). 정확성 r_g x 2 = 지붕·벽 면별 r_g 두 배(관측 판정 그대로). 완전성 반지름 = 참값 점 법선 원통 반지름. 솎기 = 정육면체 칸 간격. dropped_pct = 잴 수 없어 뺀 목표 점 %')
    chk['seconds'] = T.s(); dump(TD/SUB/'checks_sens.json', chk); jprogress(f'묶음 카 t32 민감도 표 끝, {T.s():.0f} s')
if __name__ == '__main__': main()
