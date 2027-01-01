import json, urllib.request

MODEL = "qwen2.5:3b"
ASPECTS = ["배송", "품질", "가격", "포장", "디자인", "CS"]

# LLM에게 JSON 스키마 강제 (Ollama format)
SCHEMA = {
    "type": "object",
    "properties": {"results": {"type": "array", "items": {
        "type": "object",
        "properties": {"aspect": {"type": "string"},
                       "sentiment": {"type": "string"},
                       "evidence": {"type": "string"}},
        "required": ["aspect", "sentiment", "evidence"]}}},
    "required": ["results"],
}

PROMPT = """다음 상품 리뷰에서 언급된 속성별 감성을 빠짐없이 분석해줘. 아래 속성 중에서만 고르고, 정의를 지켜.
- 배송: 도착 속도, 배송 과정
- 품질: 성능·내구성·음질·연결·마감·보온 등 제품 자체
- 가격: 가격, 가성비
- 포장: 박스, 포장 상태
- 디자인: 색상·외관·예쁨
- CS: 문의·응대·교환·환불
감성은 positive 또는 negative, 근거(evidence)는 원문에서 그대로 뽑아.

리뷰: {text}"""

def analyze(text):
    body = json.dumps({
        "model": MODEL,
        "prompt": PROMPT.format(text=text),
        "stream": False, "format": SCHEMA,
        "options": {"temperature": 0},
    }).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", body,
                                 {"Content-Type": "application/json"})
    res = json.loads(urllib.request.urlopen(req, timeout=180).read())
    out = []
    # res가 dict가 아니거나(Ollama가 최상위로 배열 등을 반환) "response" 키가 없거나
    # (예: {"error": "..."}) 값이 None이거나 JSON이 아닐 수 있다. 이 raw_response를
    # try 진입 "전에" 한 번만 뽑아두는 게 중요하다 — 예전엔 실패한 값에 except 블록
    # 안에서 다시 접근(res.get("response") 재호출)해 에러 메시지를 만들었는데, res 자체가
    # dict가 아닌 경우 그 재호출이 또 같은 종류의 예외를 던져 의도한 RuntimeError 메시지를
    # 덮어써버렸다(교차검증에서 발견, 여러 차례 같은 패턴으로 재발). raw_response를 먼저
    # 고정해두면 except 블록은 이미 안전한 값만 쓰므로 이 재발 패턴 자체가 원천 차단된다.
    raw_response = res.get("response") if isinstance(res, dict) else None
    # format=SCHEMA로 JSON 스키마를 강제해도 모델/Ollama 버전에 따라 빈 응답이나
    # 스키마를 어긴 응답이 나올 수 있어, 원인을 알 수 있는 메시지로 바꿔서 올린다
    # (호출부인 pipeline.py/eval.py가 리뷰 단위로 이 예외를 잡아 건너뛴다)
    try:
        parsed = json.loads(raw_response).get("results", [])
    except (json.JSONDecodeError, AttributeError, TypeError) as e:
        raise RuntimeError(f"LLM 응답이 JSON 스키마를 따르지 않음: {str(raw_response or '')[:200]!r}") from e
    for it in parsed:
        a, s = it.get("aspect"), it.get("sentiment")
        if a in ASPECTS and s in ("positive", "negative"):  # neutral은 노이즈라 버림
            out.append((a, s, None, it.get("evidence", "")))
    return out
