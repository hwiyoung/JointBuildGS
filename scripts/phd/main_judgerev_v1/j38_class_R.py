"""묶음 카 빠진 것 채우기: 1.3 분류별 완전성(참값 점 분류 = 저장 g_case 그대로, 5 cm 솎은 점과 솎기 전), 6절 점검 '판단 결과·목표 점 수·패치 분류가 묶음 차와 같다', t35 순서 표의 짝 그림.
-> 표 카/t21_column_completeness_v6, 카/checks_same_as_차.json, 그림 figures/카/tfig_t35_order_check. 사용: run.sh j38_class_R.py"""
from jc_col import *
import pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm
import j11_tables as J11
import j32_tables_v6 as K32
for f in ['/fonts/NotoSansCJK-Regular.ttc']: fm.fontManager.addfont(f)
plt.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 7, 'axes.linewidth': .5})
SUB = '카'
def main():
    T = Timer(); rows = []; chk = dict(at=now(), scientific_verdict=None); v3 = json.loads((TD/'아'/'checks_v3_main.json').read_text())['target_points_same_as_사']; PS = loadz(JR/'column'/'patchscore.npz')
    for scope in J11.SC:
        th = np.load(JR/'eval_v6'/f'thin_{scope}.npz'); keep = th['keep_0050']
        for prior in PRIORS:
            R = {}
            for col_, plan in K32.COLS:
                f = J11.SC[scope]/f'{prior}__{plan}.npz'
                if not f.exists(): continue
                z = np.load(f, mmap_mode='r'); d = np.nan_to_num(np.asarray(z['g_dist']), nan=np.inf); gk = np.asarray(z['g_kind']); gc = np.asarray(z['g_case']); R[col_] = (d, gk, gc)
                key = f'{scope}|{prior}|{plan}'; npt = int(np.asarray(z['t_piece']).shape[0])
                if key in v3: chk.setdefault('target_points_equal_아', {})[key] = bool(v3[key] == npt)
                pcs = loadz(PD := JR/'pieces'/f'{prior}__{plan}.npz', ['judg', 'case', 'kind']); pc = np.asarray(z['t_piece']); jj = np.asarray(z['t_judg']); cc = np.asarray(z['t_case'])
                chk.setdefault('point_judg_case_equal_pieces', {})[key] = bool(np.array_equal(pcs['judg'][pc], jj) and np.array_equal(pcs['case'][pc], cc))
            for (pr, dn, kk) in [x for x in K32.DATA if x[0] == prior]:
                for tau in K32.TAUS:
                    for c, cn in K32.CASES + [(None, '전체'), (-2, '사전 정보 없음')]:
                        r = dict(scope=J11.SCN[scope], data=dn, case=cn, tau=tau)
                        for col_, _ in K32.COLS:
                            if col_ not in R: r[col_] = np.nan; continue
                            d, gk, gc = R[col_]; m = (gk == kk) & ((gc == c) if c is not None else True)
                            r[col_] = J11.pct(d <= tau, m & keep); r[col_ + '_솎기전'] = J11.pct(d <= tau, m)
                        rows.append(r)
            print('R', scope, prior, round(T.s()), flush=True)
    # 판단 결과(판정 코드)·패치 분류: 설정 1 판단 판의 조각 판정이 묶음 차 patchscore 와 같은 조각 수인지
    for prior in PRIORS:
        for s in SETS:
            if f'{prior}|{s}|patch' in PS:
                pcs = loadz(JR/'pieces'/f"{prior}__{'새 판' if s == '설정 0' else s + ' 판단'}.npz", ['patch', 'branch']); chk.setdefault('judgment_pieces_equal_차_patchscore', {})[f'{PN[prior]} {s}'] = bool(np.array_equal(pcs['patch'], PS[f'{prior}|{s}|patch']) and np.array_equal(pcs['branch'], PS[f'{prior}|{s}|branch']))
    d = pd.DataFrame(rows); cols = [c for c in d.columns if c not in ('scope', 'data', 'case', 'tau')]
    write(SUB, 't21_column_completeness_v6', d, '1.3 분류별 완전성 %: 참값 건물 점의 저장 분류(g_case, 지금 그대로) 마다, 5 cm 솎은 점(본, 열 이름 그대로)과 솎기 전(_솎기전, 묶음 차). 분류 = 참값 점이 속한 사전 정보 패치의 정답 분류(사전 정보 없음 = 패치 없음)')
    for k in ['target_points_equal_아', 'point_judg_case_equal_pieces', 'judgment_pieces_equal_차_patchscore']: chk[k + '_all'] = all(chk.get(k, {}).values()) if chk.get(k) else None
    dump(TD/SUB/'checks_same_as_차.json', chk)
    # t35 순서 표 짝 그림
    o = pd.read_csv(TD/SUB/'t35_order_check.csv'); o = o[o.scope == '10동']; fig, axs = plt.subplots(1, 2, figsize=(10, 2.6), sharey=True)
    for ax, tt in zip(axs, [15, 30]):
        g = o[o.tau == tt]; keys = list(dict.fromkeys(g.data)); x = np.arange(len(keys))
        for i, (m, col) in enumerate([('F', '#2C2C2A'), ('완전성', '#993C1D'), ('정확성 B-점 → B-패치(참고)', '#85B7EB')]):
            ax.bar(x + (i - 1)*.27, [g[(g.data == k) & (g.measure == m)].flipped.sum() for k in keys], .27, color=col, label=m)
        ax.set_xticks(x); ax.set_xticklabels(keys, fontsize=6); ax.set_title(f'τ = 0.{tt} m', fontsize=7); ax.grid(axis='y', alpha=.2)
    axs[0].set_ylabel('뒤집힌 판 짝 수'); axs[0].legend(fontsize=5); fig.text(.5, -.12, f"10동, 판 짝 {int(o.pairs.max())}개 가운데 · 뒤집힌 짝의 차이는 F 0.64 %p, 완전성 0.33 %p 안(t35_order_flips)", ha='center', fontsize=6)
    fig.savefig(FG/SUB/'tfig_t35_order_check.png', dpi=200, bbox_inches='tight', pad_inches=.06); plt.close(fig); dump(FG/SUB/'tfig_t35_order_check.json', dict(at=now(), figure='tfig_t35_order_check', table='t35_order_check', scientific_verdict=None))
    jprogress(f"묶음 카 빠진 것 채움: 분류별 완전성 t21_column_completeness_v6, 점검 목표 점 수 {chk['target_points_equal_아_all']} 점 판정·분류 = 조각 {chk['point_judg_case_equal_pieces_all']} 판단 조각 = 차 {chk['judgment_pieces_equal_차_patchscore_all']}, t35 그림, {T.s():.0f} s"); print(json.dumps(jsafe({k: v for k, v in chk.items() if k.endswith('_all')}), ensure_ascii=False))
if __name__ == '__main__': main()
