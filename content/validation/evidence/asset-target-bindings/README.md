# 자산 역할·파일 연결 검증 기록

Base Draft #97 `42ab9212a98aa315b3a24494c505946eabad9dc4`.

- `before-probes.json`: 기존 코드에서 6종 변조가 모두 필수 5개 PASS였던 재현.
- `after-probes.json`: 최종 코드의 같은 6종 거부. 각 변조의 정식 엔진 71문서와 입력 안정성은 별도 PASS.
- `combined.json`: 최종 코드의 정상 입력 필수 5개 결과.
- `full-schema.json`: 실제 hash-lock 의존성의 Draft202012Validator 71문서 결과.
- `full-regressions.txt`, `regression-summary.json`: subprocess 완료 후 메모리의 stderr와 전체 test ID·exit code를 저장한 최종 결과.
- `preservation.json`: 원고·권리·편집 ID 보존 범위.
- `probe_asset_targets.py`, `run_regressions.py`: 재현/검증 실행 보조 도구. 예제·제품·DB 실행 도구가 아니다.

`preliminary-*`는 최종 통과 근거에서 제외한다. 로컬 복원 시 `content/evidence/`를 빠뜨려
489개 실행 중 폴더에 파일을 쓰는 테스트 2개가 FileNotFoundError로 실패했다. 실패를 PASS로 표시하지 않는다.
경로 alias 검사 2개를 추가한 491개 실행도 폴더 복원 전에 시작되어 같은 두 오류를 기록했다.
`preliminary-final-code-*`에 보존하며 이 결과도 최종 PASS 근거에서 제외한다.
원격의 기존 증거 12파일을 Git blob SHA로 대조하여 복원하고 관련 입력 안정성 21개를 재확인했다.
초기 결과에는 경로 alias의 pointer 우회 검사 2개가 아직 없었다. 최종 test ID 집합과 구분한다.

원격 CI는 이 로컬 JSON의 PASS로 판정하지 않는다. 새 PR HEAD의 run/job/runner/steps 관찰은 PR 본문에 별도 기록한다.
미캡처 출처 7건의 NOT_RUN/HOLD와 원격 CI NOT_RUN은 서로 다른 범위다.
제품·브라우저·앱/API·운영 DB 검사는 NOT_RUN. 전문가/권리 승인·공개는 HOLD, publishable=false.
