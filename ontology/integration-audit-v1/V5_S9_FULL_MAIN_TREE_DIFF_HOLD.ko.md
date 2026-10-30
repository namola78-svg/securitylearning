# SecurityLearning V5-S9 — main 대비 전체 Git Tree 통합 영향 감사

**2026-10-30 KST · 완전한 Git Tree 파일 차이 목록을 이용한 범위 감사 · 병합/공개 HOLD**

## 고정 입력과 관찰 결과

- 관찰 main HEAD: `3d8985622cd61150a8f735eef23e7a58a9a49a4c`
- 검증된 부모 S8 PR #191 HEAD: `4e3bd1b343d1fc25a14b83881804dbce39ff4d2c`
- GitHub recursive Git Tree (둘 다 `truncated=false`): main 240개 엔트리·201개 파일 Blob, PR #191 1,567개 엔트리·1,422개 파일 Blob.
- 따라서 원본 기존 파일은 201개 모두 남아 있으며, **신규 1,221개 / 변경 2개 / 삭제 0개 = 변경 1,223개**.
- GitHub 일반 Compare API가 300개 파일만 보여 준 이전 관찰은 **불완전**했다. 이번 결과는 recursive Tree 전체를 비교한 값이다.

| 경로 영역 | 차이 | 검토 필요성 |
|---|---:|---|
| `content/` | 996개 신규 | 학습·원천·Review 증거, 저작권·공식 범위·발행 승인 별도 검토 |
| `ontology/` | 71개 신규 | RDF·SHACL·Concept/Skill/Mapping 권위 여부 확인 |
| `tests/` | 71개 신규 | 추가된 회귀 기준과 환경별 검증 범위 |
| `scripts/` | 57개 신규 | 실행 정책, 입력/파일시스템 접근·출처 게이트 |
| `.github/workflows/` | 24개 신규 | 병합 시 워크플로 트리거·비용·권한 위험 |
| `web/` | 3개 (신규 1, 수정 2) | lint·잠금 파일·비공개 RDF UI 확인 |
| `.gitattributes` | 1개 신규 | Git 체크아웃 바이트 정책 |
| **합계** | **1,223** | 출시/병합 승인 아님 |

## 기존 파일에서 실제 수정한 2개

1. `web/eslint.config.mjs`: Blob `dcc6a689fa0ee0bcb68b94cfdd5e3edd1b3f3f0f` → `32d688313cd8c4df25c804f3bb0d2dee5c671121`.
2. `web/package-lock.json`: Blob `e278ab3486aaf33faf67293b69b45b2fcd711c10` → `eef3d1ff2242d687d07c6c2f6f11c1a25d859d7d`.

신규 웹 파일은 `web/scripts/verify-private-rdf-preview.mjs` 1개다.

## S8과의 정확한 관계

- 과거 `#179→#189` 여섯 단계 **35개 커밋 / 34개 고유 파일 경로 / content 변경 0개**의 범위 감사와,
- **`main→#191` 전체 1,223개 파일**의 차이는 서로 다른 비교 범위다.
- `#189→#191`에서 감사 파일 4개가 추가됐으므로, main→#189는 1,219개 파일 차이, main→#191은 1,223개다.
- 새 S9 감사용 파일 4개는 #191의 후속으로 추가되지만 이 문서의 숫자는 고정된 `main`과 고정된 #191 HEAD 두 Git Tree에 대한 숫자다. 따라서 S9의 자기 자신까지 1,223개라고 주장하지 않는다.

## 새 검증 계약

- `v5-s9-main-tree-diff.json` — 위 1,223개 요약, 정확한 24개 신규 workflow 경로, 기존 변경 2개 Git Blob, 출시 승인 HOLD.
- `scripts/verify_v5_s9_main_tree_diff.py` — Git commit의 `ls-tree -r -t -z`로 트리 엔트리/파일 바이트 객체를 전체 열거, filename뿐 아니라 Blob SHA+file mode로 비교. 원본/현재 전체 엔트리·Blob 개수, 추가/수정/삭제, 범주, 24개 워크플로 전수 목록, 웹 수정 2개 Blob, 원본 `content/` 비변경, S9 변경 파일 4개 제한을 확인.
- `tests/test_v5_s9_main_tree_diff.py` — 허위 300개 전체 주장, 워크플로 축소, 웹 락 파일 변조, 권리·Canonical·CI·병합 허위 승인 등을 거부하는 17개 검사.

현재 **새 S9 HEAD의 Windows/Docker 실행은 NOT_RUN**. 새 게이트 성공 시 판정 `PASS_SCOPED_V5_S9_EXHAUSTIVE_MAIN_TREE_INVENTORY_MERGE_HOLD`는 메타데이터·바이트 계보 감사 결과로만 읽는다. **파일 내부 의미, 콘텐츠 권리, 외부 공식 출처, 워크플로 안전성, 프로덕션 제품, RLS 또는 최종 운영 승인 전수 검증은 수행하지 않았다.**

## 다음 병합 차단 관문

- 워크플로 24개를 트리거/권한/비밀 접근/외부 실행/과금 위험별로 세부 조사. 사용자가 GitHub Actions 사용 한도 초과를 명시했으므로 어떠한 workflow도 실행·활성화하지 않는다.
- 신규 `content/` 996개에 대해 배포 예정/비공개/원본/증거/임시 학습자료의 권리·정확성·공식 적용기간 판단을 별도 수행.
- 웹 의존성 잠금 변경과 운영 빌드에 대한 독립 검증. 이미 통과한 #154 Windows 검증과 새로운 전체 통합 HEAD 테스트는 별개.
- 승인 전 GitHub main 병합·실행형 PR 트리거·Supabase/Vercel 쓰기·배포를 금지.

**결론: 정확한 변경 목록의 발견은 완료, 출시·병합 준비도는 HOLD.** 권리 UNKNOWN, Canonical Authority HOLD, publication HOLD, publishable=false.
