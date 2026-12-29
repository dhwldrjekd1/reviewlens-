"""recommend_live.recommend()가 item 테이블엔 없는데 aspect_sentiment엔 남아있는
item_id(재적재 등으로 상품이 items 딕셔너리에서 빠진 뒤에도 이전 감성 데이터가 남는 경우)를
만나도 KeyError 없이 나머지 상품으로 정상 추천하는지 검증.
"""
from store import db
from recommend import recommend_live


def test_recommend_skips_item_missing_from_item_table(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB", str(tmp_path / "t.db"))
    d = db.get_db()
    d.execute("insert into item(item_id, name) values(?,?)", ("P1", "이어폰"))
    # P2는 item 테이블엔 없지만 aspect_sentiment엔 남아있는 상황(상품 목록에서 빠진 뒤 재적재 안 됨)
    d.execute("insert into aspect_sentiment(review_id,item_id,aspect,sentiment,confidence,evidence)"
              " values(1,'P1','배송','positive',0.9,'x')")
    d.execute("insert into aspect_sentiment(review_id,item_id,aspect,sentiment,confidence,evidence)"
              " values(2,'P2','배송','positive',0.9,'x')")
    d.commit()

    out = recommend_live.recommend(d, {"배송": 1})   # KeyError 없이 끝나야 함

    assert [name for _, name, _ in out] == ["이어폰"]   # P2는 건너뛰고 P1만 추천됨


def test_recommend_includes_zero_review_item_as_neutral(tmp_path, monkeypatch):
    """리뷰가 0건인 신상품(aspect_sentiment에 한 줄도 없음)도 후보에서 빠지지 않고
    '없는 속성은 0.5 중립'으로 점수가 매겨져야 한다(다른 방향에서 버그를 찾다가 발견 —
    예전엔 aspect_sentiment 기준으로 순회해 신상품이 아예 후보에서 통째로 제외됐었음)."""
    monkeypatch.setattr(db, "DB", str(tmp_path / "t.db"))
    d = db.get_db()
    d.execute("insert into item(item_id, name) values(?,?)", ("P1", "배송별로상품"))
    d.execute("insert into item(item_id, name) values(?,?)", ("P2", "신상품"))
    # P1은 배송 만족도가 0%(부정 1건), P2는 리뷰 자체가 0건(aspect_sentiment에 행 없음)
    d.execute("insert into aspect_sentiment(review_id,item_id,aspect,sentiment,confidence,evidence)"
              " values(1,'P1','배송','negative',0.9,'x')")
    d.commit()

    out = recommend_live.recommend(d, {"배송": 1})

    names = [name for _, name, _ in out]
    assert "신상품" in names   # 0건 신상품도 후보에 포함돼야 함
    scores = {name: score for score, name, _ in out}
    assert scores["신상품"] > scores["배송별로상품"]  # 중립(0.5)이 만족도 0%보다 높게 평가돼야 함
