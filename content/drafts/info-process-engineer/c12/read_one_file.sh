#!/bin/sh
# Original teaching contract: one regular-file operand; read without modifying it.
if [ "$#" -ne 1 ]; then
    printf '%s\n' 'ONE_FILE_ARGUMENT_REQUIRED' >&2
    exit 64
fi
if [ ! -f "$1" ]; then
    printf '%s\n' 'REGULAR_FILE_REQUIRED' >&2
    exit 66
fi
if cat < "$1"; then
    exit 0
else
    printf '%s\n' 'READ_FAILED' >&2
    exit 74
fi
