"""속성 추출 규칙 (절 분리·속성 감지·연결어미 제거). 순수 텍스트 처리."""
from absa.aspect_rules import detect, clauses, strip_conj


def test_detect_basic():
    assert "배송" in detect("배송이 정말 빨라요")
    assert "디자인" in detect("색상이 예뻐요")


def test_detect_synonyms_map_to_aspect():
    # 서로 다른 표현이 같은 속성으로 ("택배"·"도착" → 배송)
    assert "배송" in detect("택배 일찍 도착했어요")


def test_detect_multiple_aspects():
    got = detect("가성비 좋고 디자인도 예뻐요")
    assert "가격" in got and "디자인" in got


def test_detect_none():
    assert detect("그냥 평범한 문장입니다") == []


def test_clauses_split_on_connective():
    # '지만'에서 절이 끊겨 속성별 감성이 안 섞이게
    cs = clauses("맛은 좋지만 가격이 비싸요")
    assert len(cs) >= 2
    assert any("좋" in c for c in cs) and any("비싸" in c for c in cs)


def test_strip_conj():
    assert strip_conj("좋지만") == "좋"
    assert strip_conj("빠르고") == "빠르"
    assert strip_conj("좋아요") == "좋아요"   # 연결어미 아니면 그대로


# "는데"는 받침 ㄴ+데의 한 사례일 뿐 — "빠른데"(형용사+ㄴ데)·"좋은데"(은데)·"비싼데"(ㄴ데)·
# "인데"도 전부 같은 패턴인데, 한글에선 그 받침이 리터럴 "는데"와 다른 글자로 적혀서(예:
# "른"=ㄹ+ㅡ+ㄴ) 옛 구현("는데"만 리터럴 매칭)은 이 대조문들을 전혀 못 쪼개 양쪽 속성의 감성이
# 섞이는 버그가 있었다(다른 방향에서 버그를 찾다가 발견). 한국어 리뷰에서 형용사 서술어가
# 압도적으로 많아 사실상 주력 케이스였다.
def test_clauses_split_on_adjective_ㄴ데_variants():
    cs = clauses("배송은 빠른데 품질은 별로예요")
    assert len(cs) >= 2
    assert any("빠른데" in c for c in cs) and any("품질" in c for c in cs)

    cs = clauses("디자인은 예쁜데 가격이 비싼 편이에요")
    assert len(cs) >= 2
    assert any("예쁜데" in c for c in cs) and any("가격" in c for c in cs)

    cs = clauses("성능은 좋은데 가격이 비싼 편이에요")
    assert len(cs) >= 2
    assert any("좋은데" in c for c in cs) and any("가격" in c for c in cs)


def test_clauses_split_result_has_single_aspect_each():
    # 쪼개지지 않으면 한 절에 상반된 속성(배송/품질)이 같이 잡혀 감성이 섞인다
    cs = clauses("배송은 빠른데 품질은 별로예요")
    per_clause_aspects = [detect(c) for c in cs]
    assert ["배송"] in per_clause_aspects or ["배송", "품질"] not in per_clause_aspects
    assert all(len(a) <= 1 for a in per_clause_aspects)


def test_strip_conj_handles_ㄴ데_variants():
    assert strip_conj("빠른데") == "빠"      # 빠르다(ㄹ 탈락) — 기존 "는데" 처리와 동일한 한계
    assert strip_conj("좋은데") == "좋"
    assert strip_conj("비싼데") == "비"
    assert strip_conj("있는데") == "있"       # 기존(동사형) 동작은 그대로 유지
