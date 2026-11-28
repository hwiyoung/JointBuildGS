"""묶음 카 4.5: 시간 표 t33(단계 x 지역 x 판 x 사전 정보, 함께 돌린 프로세스 수)와 151동 어림.
입력: jr/eval_v6/timing_<prior>.json(j33), timing_tables_v6.json(j32), 카/checks_thin.json(j31), 그림 시간(J36_FIG_S), 묶음 차 사슬 기록(logs/c_chain.log·c_j5f_*.log).
151동 어림 = 단계마다 크기 비례: 정확성 = 고유 조각 수(패치 수 비) , 완전성·참값 읽기 = 참값 건물 점 수 비(구역 파일 같음, 건물 점은 건물 수 비로 어림), 표 = 목표 점 수 비.
-> 표 카/t33_timing, 카/t33_timing_summary, 카/t33_estimate_151. 사용: run.sh j36_timing.py"""
from jr_common import *
import pandas as pd, re
SUB = '카'
def main():
    rows = []
    for p in PRIORS:
        f = JR/'eval_v6'/f'timing_{p}.json'
        if f.exists(): rows += [dict(part='채점(j33)', processes=2, **r) for r in json.loads(f.read_text())]
    f = JR/'eval_v6'/'timing_tables_v6.json'; ck = json.loads((TD/SUB/'checks_tables_v6.json').read_text()) if (TD/SUB/'checks_tables_v6.json').exists() else {}
    if f.exists():
        for r in json.loads(f.read_text()):
            rows.append(dict(part='표 셈(j32)', processes=ck.get('processes'), stage='판 읽기', site='-', plan=r['plan'], prior=r['prior'], seconds=r['load_s']))
            rows.append(dict(part='표 셈(j32)', processes=ck.get('processes'), stage='판별 셈(문턱·분류·조각 bincount)' if r['plan'] != '표 만들기' else '표 만들기(합치기·쓰기·대조)', site='-', plan=r['plan'], prior=r['prior'], seconds=r['count_s']))
    if (TD/SUB/'checks_thin.json').exists(): rows.append(dict(part='솎기(j31)', processes=1, stage='솎기·밀도(참값 읽기 포함)', site='모두', plan='-', prior='-', seconds=json.loads((TD/SUB/'checks_thin.json').read_text())['seconds']))
    if os.environ.get('J36_FIG_S'): rows.append(dict(part='그림(j34)', processes=1, stage='그림 만들기', site='-', plan='-', prior='-', seconds=float(os.environ['J36_FIG_S'])))
    d = pd.DataFrame(rows); write(SUB, 't33_timing', d, '4.5 단계별 시간(초). 채점(j33) = 판 넷 x 사전 정보 하나를 한 프로세스로, LoD2·항공 LiDAR 두 프로세스를 함께 돌림(정확성·완전성 민감도 거리 포함). 나무 = jrtool KD 나무 만들기, 찾기 = 기둥 찾기, 파일 오감 = 임시 파일 쓰기·읽기')
    s = d.groupby(['part', 'stage', 'prior'], as_index=False).seconds.sum(); write(SUB, 't33_timing_summary', s, '단계마다 합(초), 사전 정보마다')
    # 묶음 차 기록(비교): j5f 설정 하나 시간, j24 표
    L = Path('/out/logs'); old = []
    if (L/'c_chain.log').exists():
        tt = [(m.group(1), m.group(2)) for m in re.finditer(r'CHAIN DONE (\S+) (\S+)', (L/'c_chain.log').read_text())]
        for (a, ta), (b, tb) in zip(tt[:-1], tt[1:]):
            old.append(dict(step=b, seconds=(dt.datetime.fromisoformat(tb) - dt.datetime.fromisoformat(ta)).total_seconds()))
        for f in sorted(L.glob('c_j5f_*.log')):
            t = f.read_text(); acc = [int(x) for x in re.findall(r'acc_s (\d+)', t)]; pl = [int(x) for x in re.findall(r'판 (\d+) s', t)]; dn = re.findall(r'EVF-DONE (\d+)', t)
            old.append(dict(step=f.stem + ' 안: 정확성 찾기 합', seconds=sum(acc))); old.append(dict(step=f.stem + ' 안: 판마다 완전성 등 합', seconds=sum(pl))); old.append(dict(step=f.stem + ' 안: 전체(EVF-DONE)', seconds=float(dn[0]) if dn else np.nan))
    write(SUB, 't33_timing_차', pd.DataFrame(old), '비교: 묶음 차 사슬 단계 시간(앞 단계 끝 → 이 단계 끝, 초)과 j5f 기록 안 나눔')
    # 151동 어림
    est = []; p10 = {p: len(loadz(Path('/out/jr')/f'judgeC_{p}.npz', ['patch_index'])['patch_index']) for p in PRIORS}
    f151 = Path('/out/jr_full'); p151 = {p: len(loadz(f151/f'judgeC_{p}.npz', ['patch_index'])['patch_index']) if (f151/f'judgeC_{p}.npz').exists() else np.nan for p in PRIORS}
    nb10 = len(buildings('ga3')); nb151 = len(buildings('full'))
    S = d[d.part == '채점(j33)']; import j5_eval as J5
    def tile_reads(stage):
        B = buildings(stage); SBx = {}
        for b, r in B.items(): SBx.setdefault(J5.J4T.site_of(B, b) if stage == 'ga3' else sorted(r['tiles'])[0], []).append(b)
        return sum(len({t for b in bl for t in B[b]['tiles']}) for bl in SBx.values()), len(SBx)
    tr10, ng10 = tile_reads('ga3'); tr151, ng151 = tile_reads('full')
    rd = S[(S.prior == '-')].seconds.sum()/2  # 두 프로세스가 같은 참값을 따로 읽음 -> 하나 몫
    for p in PRIORS:
        rp = p151[p]/p10[p]; rb = nb151/nb10; Sp = S[S.prior == p]
        acc = Sp[Sp.stage.str.startswith('정확성 거리') & ~Sp.stage.str.contains('x 2')].seconds.sum(); comp = Sp[Sp.stage.str.startswith('완전성 거리(반지름 0.125)')].seconds.sum()
        cmpx = Sp[Sp.stage.str.contains('비교용')].seconds.sum(); other = Sp[~Sp.stage.str.contains('거리') & ~Sp.stage.str.contains('비교용')].seconds.sum()
        est.append(dict(prior=PN[p], patches_10=p10[p], patches_151=p151[p], patch_ratio=rp, buildings_10=nb10, buildings_151=nb151, building_ratio=rb, tile_reads_10=tr10, site_groups_10=ng10, tile_reads_151=tr151, site_groups_151=ng151,
                        gt_read_s_10=rd, gt_read_s_151_est=rd/tr10*tr151, acc_s_10_4plans=acc, acc_s_151_per_plan_est=acc/4*rp, comp_s_10_4plans=comp, comp_s_151_per_plan_est=comp/4*rb, compare_only_s_10_4plans=cmpx, other_s_10=other))
    write(SUB, 't33_estimate_151', pd.DataFrame(est), '151동 어림(초): 참값 읽기(구역 파일·점 간격·관측 칸·관측 나무) = 10동 값 ÷ 10동 구역 읽기 수 x 151동 구역 읽기 수(지역 묶음마다 그 건물들의 구역을 읽음, j5 의 묶음 방식), 정확성 = 10동 판 넷 정확성(나무+찾기+파일) ÷ 4 x 패치 수 비(판 하나), 완전성 = 10동 판 넷 ÷ 4 x 건물 수 비(참값 건물 점 ∝ 건물 수로 어림). compare_only = 정의에 쓰지 않는 비교용 셈(3차원 가장 가까운 점·경계). 판단 시간은 보고서에 따로')
    jprogress('묶음 카 t33 시간 표·151동 어림 끝')
if __name__ == '__main__': main()
