# PHD-MAIN-JUDGEREDESIGN-v1 문제·결정 기록

scientific_verdict: null

- 2026-12-01 02:05: COLMAP 명령줄 bundle_adjuster(4.0.4)는 카메라 위치 관측을 넣을 수 없음 → pycolmap 4.0.4(같은 COLMAP 판) create_pose_prior_bundle_adjuster 사용. 작업 이미지 jointbuildgs:judgeredesign-v1 = jointbuildgs:dev + pycolmap 4.0.4(Dockerfile 같은 폴더).
- 2026-12-01 02:08: OPF 카메라 위치 관측 819개 가운데 3개(DJI_20241217093731_0002·0003·0004)가 모형 카메라 중심에서 약 9.7 m 떨어짐(나머지 816개는 0.09 m 안). 기준 관측에서 뺌 [제안]. 설정 문구 '2.4~8.6 m'는 축별 최대값이며 3차원 거리는 9.75~9.78 m(ref.json).
- 2026-12-01 02:10: COLMAP 기본 수렴 조건(함수 허용치 0, 반복 100)으로 한 번에 약 180 s·수렴 안 함 → Ceres 기본 수렴 조건(1e-6, 1e-10, 1e-8)·반복 최대 1000 [제안]. 기준 번들 조정 31 s 수렴.
- 2026-12-01 02:12: 항공 LiDAR 지름 0.36 m 원통 안 점 수 중앙값 2개(1 m² 당 약 24점) → m_사전은 4개 이상이면 평균, 미만이면 TIN 면(핵심점) [제안]. 법선 = 지름 2 m 공 안 점 주성분 [제안].
- 2026-12-01 02:12: Rusu 외 2008 원문을 구하지 못함(유료 학술지) → PCL 설명서 예시 값 k = 50, α = 1.0, '공개 구현의 예시 값, 원문 확인 불가'.
- 2026-12-01 02:13: CloudCompare 우분투 꾸러미(2.11.3)에는 M3C2·CANUPO 플러그인이 없음 → 소스 v2.13.2 를 M3C2 플러그인과 빌드(jointbuildgs:judgeredesign-cc-v1, Dockerfile cloudcompare/). CANUPO 학습은 화면에서만 되어 2단계는 원문대로 직접 구현.
- 2026-12-01 02:14: CloudCompare M3C2-PM 은 σ 를 원통 안 점 무게중심에 가장 가까운 점에서 읽음(ComputePMUncertainty) → 이 작업도 같은 고름(발주문 '평균 자리').
- 2026-12-01 02:20: 항공 LiDAR LAZ(분류 있음)의 높이는 WIDEN0 규칙대로 +45.7 m(z_bridge_als_lod2_m) 해야 지역 좌표와 맞음(2단계 건물이 아닌 점 표본에만 씀).
- 2026-12-01 02:29: 두 번째 계산(앞뒤 37.2 m) 원통에서 칸 고르기를 바깥 상자 대신 축을 따라 걷도록 고침(값 같음, 속도만).
