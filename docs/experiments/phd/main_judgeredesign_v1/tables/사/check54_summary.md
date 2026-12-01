5.4 첫째 확인: LoD2 벽 'MVS 점이 없음'(새 판단 = 사전 정보 값) 국소 표면 넓이가 가장 큰 건물 둘. 국소 표면마다 채점(d7 규칙: 조각 25점, 원통 반지름 r_g, 앞뒤 5 m, |법선 cos| ≥ 채점 기준)에서 |t| 가 가장 작은 기준 자료 점을 다시 찾아, 그 점이 같은 건물 점인지·법선·높이 차를 셈. 점마다 = check54_hits_<건물>.csv

| building | surfaces | area_m2 | measured | dist_median_m | hit_same_building_pct | hit_other_building_or_none_pct | hit_normal_cos_median | hit_dz_median_m |
|---|---|---|---|---|---|---|---|---|
| DEBY_LOD2_4906968 | 20,097 | 1,256.06 | 20,097 | 1.19 | 86.24 | 13.76 | 0.9943 | -0.0418 |
| DEBY_LOD2_4959460 | 16,816 | 1,051.00 | 16,816 | 0.0305 | 99.95 | 0.0476 | 0.9982 | 0.0029 |
