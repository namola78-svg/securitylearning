<a id="td07-ex1"></a>
# TD07 메타데이터 합성 실습

[본문](lesson.ko.md) · [문제·원본 워크시트 확장](practice.ko.json) · [사례](lab-cases.json) · [모델](model.py) · [실행기](verify_lab.py) · [저장된 관찰](execution.receipt.json)

1. P1~P4의 자료형과 포함 경계를 읽고 기대값을 기록한다. 원본은 AUTHOR_EXPECTATION_NOT_EXECUTED다.
2. 저장소 루트에서 `python content/drafts/sw-weakness/upload-metadata/verify_lab.py`를 실행한다. 표준 출력만 생성하며 기존 receipt를 덮어쓰지 않는다.
3. 원본 기대 / 새 합성 관찰 / 미검증 항목을 세 칸으로 나누어 쓴다. P1 허용은 메타데이터 통과이고 P2 거절은 크기 초과다. 두 결과 모두 악성 여부와 업로드 권한을 판정하지 않는다.
4. 추가 하한·확장자·자료형 사례 및 잘못된 bool 허용·문자열 보정·상한 제외·대문자 보정 대조군의 차이를 설명한다. 대조군 실패는 실제 취약점 재현이 아니다.
5. 실제 바이트·형식·내용 분석 및 신뢰된 주체의 업로드 권한을 확인할 다음 계획을 쓰되 실행한 것으로 적지 않는다.

학습자 답안·수행·점수는 NOT_OBSERVED / null이며 이 실행은 사람의 성취 증거를 쓰지 않는다. 네트워크·실제 파일 업로드·파일 파싱·악성 검사·저장·다운로드·인증/인가를 실행하지 않는다.
