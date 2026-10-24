#!/bin/sh
# 자체 작성 입문 예제: 정확히 하나의 비어 있지 않은 인자를 받는다.
if [ "$#" -ne 1 ] || [ -z "$1" ]; then
    printf '%s\n' '사용법: sh lesson.sh NAME' >&2
    exit 2
fi

printf '안녕하세요, %s\n' "$1"
exit 0
