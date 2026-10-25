# 여섯 패키지 읽기·TA07 재사용 연결 검토

[7개 과정 읽기 안내 V6](../../bridges/handbook-v47/PACKAGES_V6.ko.md) · [기계 판독 색인](../../bridges/handbook-v47/package-extension-v6.json) · [SW 세 개념 재사용 안내](HANDOFF_V6.ko.md) · [검증 결과](validation.json) · [회귀 로그](unittest.log)

PR #121 고정 HEAD `0362674832d2189e08aecb40d8e2d415d77b1c20` 위의 추가 자료다. 기존 파일·패키지·원고·문항·receipt·스키마·V1~V6 현황은 수정하지 않는다. 이 후속은 신규 원고/문항0·새 의미 후보0·새 교육 실행0이다.

내부7과정=6 credential/1 program. 교재 적용 원고14개와 독립 패키지6개는 서로 다른 편집 구성 집계다. TA07은 원형 ID10개를 재사용하므로 두 집계를 합쳐20개 고유 원고나 신규 자산으로 표시하지 않는다. 패키지 합계226엔티티/726내부 관계/19개념 항목, 목표24개의 본문·문항·해설·카드·실습 경로를 확인한다. 정보처리기사 후보17모듈과 전체 완성 과정0을 보존한다.

SW의 세 개념은 교재와 패키지의 같은 편집 ID/정의를 재사용한다. 원형 NOT_REVIEWED와 패키지 연결 PROPOSED를 구분한다. 기존29개 의미 후보/4개 맥락 후보는 다른 고정 검토 자료이며 공식 승인33건으로 합산하지 않는다. 새 개념 동일성·선수 관계·공식 출제 매핑은 추가하지 않는다.

새 검사기는 읽기 전용이며 기존 합성 모델을 실행하거나 기존 receipt를 갱신하지 않는다. 원본 G1~G4와 실제 서비스 재현·동시 철회/캐시 NOT_RUN을 보존한다. 기존22개 SW 회귀나124개 검토 회귀·전체 콘텐츠/제품 검사를 재실행했다는 주장은 하지 않는다. 고정15문서의 Draft202012와 이번 연결 회귀 결과는 별도로 기록한다.

재현(CPython3.12 및 기존 hash lock6개 의존성):

```bash
python scripts/six_package_navigation.py
python -m unittest discover -s tests -p 'test_six_package_navigation.py' -v
```

공식 기준 판·공식 매핑·canonical ID·전문가·권리 확인·운영 공개 HOLD, 권리 UNKNOWN·검토자/판정=null·publishable=false. 자동화 구조 검사로 사람 의미 판정을 대신하지 않는다. main/선행 Draft 병합·배포·운영 DB/계정·수동 CI 재실행·runner/결제/필수 검사 설정은 변경하지 않는다.
