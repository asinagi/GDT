# JDT Git 훅 공용: 비밀정보 검사에 쓸 Python을 찾는다.
# 찾지 못하면 JDT_PY를 비워 두고, 훅은 안전을 위해 커밋·푸시를 막는다.
JDT_PY=""
if command -v py >/dev/null 2>&1; then
  JDT_PY="py -3"
elif command -v python3 >/dev/null 2>&1 && python3 -c "import sys" >/dev/null 2>&1; then
  JDT_PY="python3"
elif command -v python >/dev/null 2>&1 && python -c "import sys" >/dev/null 2>&1; then
  JDT_PY="python"
fi
