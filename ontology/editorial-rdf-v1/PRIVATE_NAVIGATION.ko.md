# 비공개 편집 RDF 탐색 색인 — 개념·학습목표·학습 자료

상태: **개발 후보 / 운영 공개 HOLD**. 외부 전문가 승인 대기는 비공개 구현의 선행조건이 아니다(SEC-10). 공식 출처·권리·의미·Canonical Authority·운영 공개는 별도 게이트다.

## 범위

- PR #141의 **검증된 편집 named graph**만 사용해 `concept` → 직접 연결된 `objective`·학습 자료, `objective` → 직접 연결된 `concept`·자료·lesson, `question` → 직접 연결된 해설을 탐색용 JSON으로 구성한다.
- 원본 `usesConcept`, `targetsObjective`, `contains`, `hasExplanation`의 **실제 방향을 변경하지 않는다**. 색인의 역방향 조회 목록은 표시 목적이며 신규 RDF triple, 역관계, 의미 동일성·선수 관계가 아니다.
- 같은 문항이 개념과 학습목표를 모두 가리키더라도 개념 ↔ 학습목표의 **직접 `usesConcept` edge가 없으면 둘을 연결하지 않는다**.
- JOIN의 선언 참조 33건은 **별도 비권위 메타데이터 그래프**의 건수로만 기록한다. `DECLARED_*`를 편집 predicate·공식 매핑·canonical 관계로 변환하지 않는다.
- 노드 ID·종류·한국어 짧은 레이블·원본 경로/JSON Pointer/값 SHA-256만 포함한다. 본문·정답·원문 문서·학습자 기록을 내보내지 않으며, `referenceOnly`를 표시한다.
- **원본 pin → 편집/선언 SHACL → 양쪽 named graph 동일성 → 선언 메타데이터 33건 검증**을 통과한 뒤에만 색인을 생성한다. DB·네트워크·공개 API·운영 projection과 연결하지 않는다. 출력은 저장소 밖의 신규 경로만 허용한다.

## 실행 및 제한

```bash
python scripts/editorial_rdf_navigation.py --output /tmp/securitylearning-private-navigation.json
python -m unittest discover -s tests -p test_editorial_rdf_navigation.py -v
```

Windows에서는 `--output`에 저장소 밖의 새 경로를 지정한다. 기존 PR #138–#141의 승인·RDF·SHACL 코드/테스트/증거를 재작성하거나 완화하지 않는다. 실패 시 출력 상태를 PASS로 기록하지 않는다.

이 변경에서 수행한 검증: 별도 Python 환경에서 **합성 단위 테스트 5/5 PASS**, 모듈 `py_compile` PASS, 동일 Git blob 업로드 확인. **전체 입력을 사용하는 RDF/SHACL 통합 실행 및 새 HEAD 원격 GitHub Actions는 별도 실행 전까지 NOT_RUN**이다. 과거 PR #141의 PASS 기록을 새 기능의 실행 성공으로 승계하지 않는다.

허용 상태: `PROPOSED`, 권리 `UNKNOWN`, `expertApproval=HOLD`, `canonicalApproval=HOLD`, `officialMappingApproval=HOLD`, `semanticEquivalenceApproved=false`, `publicationDecision=HOLD`, `publishable=false`, canonical/learner Evidence 쓰기 0. 사람 승인·권리 허가·PR 병합·운영 공개를 생성하지 않는다.
