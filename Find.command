#!/bin/sh
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null && python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
    python3 outbound.py find && exit 0
else
    echo 'Python 3.11 이상이 필요합니다. https://www.python.org/downloads/'
fi
printf '안내 내용을 확인한 뒤 Enter를 누르면 종료합니다. '
read -r answer
exit 1
