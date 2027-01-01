"""absa_llm.analyze()가 Ollama 응답에 "response" 키가 아예 없는 경우(예: 모델 오류로
{"error": "..."} 형태의 200 응답)에도 원인을 알 수 있는 RuntimeError로 통일해 던지는지 검증.
이전엔 res["response"]라 이 경우 bare KeyError가 그대로 새어나가, 호출부(pipeline.py/eval.py)
로그에 의도한 "LLM 응답이 JSON 스키마를 따르지 않음: ..." 대신 'response' 한 단어만 남았다.
"""
import json
from unittest import mock

from absa import absa_llm


def _fake_response(body: dict):
    return _fake_response_raw(json.dumps(body).encode())


def _fake_response_raw(raw: bytes):
    m = mock.Mock()
    m.read.return_value = raw
    m.__enter__ = lambda s: s
    m.__exit__ = lambda s, *a: None
    return m


def test_analyze_raises_readable_error_when_response_key_missing():
    with mock.patch.object(absa_llm.urllib.request, "urlopen",
                           return_value=_fake_response({"error": "model not found"})):
        try:
            absa_llm.analyze("테스트 리뷰")
            assert False, "RuntimeError가 나야 한다"
        except RuntimeError as e:
            assert "LLM 응답이 JSON 스키마를 따르지 않음" in str(e)


def test_analyze_raises_readable_error_when_response_value_is_null():
    with mock.patch.object(absa_llm.urllib.request, "urlopen",
                           return_value=_fake_response({"response": None})):
        try:
            absa_llm.analyze("테스트 리뷰")
            assert False, "RuntimeError가 나야 한다"
        except RuntimeError as e:
            assert "LLM 응답이 JSON 스키마를 따르지 않음" in str(e)


def test_analyze_raises_readable_error_when_top_level_response_is_not_a_dict():
    with mock.patch.object(absa_llm.urllib.request, "urlopen",
                           return_value=_fake_response_raw(b"[1, 2, 3]")):
        try:
            absa_llm.analyze("테스트 리뷰")
            assert False, "RuntimeError가 나야 한다"
        except RuntimeError as e:
            assert "LLM 응답이 JSON 스키마를 따르지 않음" in str(e)


def test_analyze_raises_readable_error_when_response_is_not_valid_json():
    with mock.patch.object(absa_llm.urllib.request, "urlopen",
                           return_value=_fake_response({"response": "이건 JSON이 아님"})):
        try:
            absa_llm.analyze("테스트 리뷰")
            assert False, "RuntimeError가 나야 한다"
        except RuntimeError as e:
            assert "LLM 응답이 JSON 스키마를 따르지 않음" in str(e)


def test_analyze_raises_readable_error_when_response_value_is_not_a_string():
    with mock.patch.object(absa_llm.urllib.request, "urlopen",
                           return_value=_fake_response({"response": 42})):
        try:
            absa_llm.analyze("테스트 리뷰")
            assert False, "RuntimeError가 나야 한다"
        except RuntimeError as e:
            assert "LLM 응답이 JSON 스키마를 따르지 않음" in str(e)


def test_analyze_parses_valid_response_normally():
    body = {"response": json.dumps({"results": [
        {"aspect": "배송", "sentiment": "positive", "evidence": "빨라요"},
    ]})}
    with mock.patch.object(absa_llm.urllib.request, "urlopen", return_value=_fake_response(body)):
        out = absa_llm.analyze("배송 빨라요")
    assert out == [("배송", "positive", None, "빨라요")]
