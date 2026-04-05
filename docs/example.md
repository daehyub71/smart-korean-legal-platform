# Module A: 법률 상담 (SSE 스트리밍)
echo "=== Module A: 법률 상담 ==="
curl -s -N -X POST http://localhost:8000/api/counsel \
  -H "Content-Type: application/json" \
  -d '{"question": "보증금을 돌려받으려면 어떻게 해야 하나요?"}' 2>&1 | head -20

echo ""
echo "=== Module B: 판례 검색 ==="
curl -s "http://localhost:8000/api/cases/search?q=보증금" 2>&1 | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'  결과: {d.get(\"total\", len(d.get(\"results\", [])))}건'); [print(f'  - {r[\"case_name\"][:40]}') for r in d.get('results', d if isinstance(d, list) else [])[:3]]" 2>&1

echo ""
echo "=== Module C: 문서 유형 조회 ==="
curl -s http://localhost:8000/api/docs/types 2>&1 | python3 -c "import sys,json; d=json.load(sys.stdin); [print(f'  - {t[\"name\"]}') for t in d]" 2>&1

echo ""
echo "=== Module D: 법령 추적 - 등록 ==="
curl -s -X POST http://localhost:8000/api/tracker/watch \
  -H "Content-Type: application/json" \
  -d '{"law_name": "주택임대차보호법"}' 2>&1 | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'  등록: {d}')" 2>&1

echo ""
echo "=== Module D: 법령 목록 ==="
curl -s http://localhost:8000/api/tracker/list 2>&1 | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'  감시 중: {len(d)}건')" 2>&1

echo ""
echo "=== Module E: 개발 체크 ==="
curl -s -N -X POST http://localhost:8000/api/dev-check/analyze \
  -H "Content-Type: application/json" \
  -d '{"service_description": "위치 기반 음식 배달 앱"}' 2>&1 | head -10