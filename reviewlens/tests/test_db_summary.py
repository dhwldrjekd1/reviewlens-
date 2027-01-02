"""db.summary()가 item_id(고유키)가 아니라 item.name으로 group by 해, 이름이 같은 서로
다른 상품의 통계가 합쳐졌던 문제 검증(다른 방향에서 버그를 찾다가 발견).
"""
from store import db


def test_summary_keeps_same_named_items_separate(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB", str(tmp_path / "t.db"))
    d = db.get_db()
    # 이름이 똑같은 서로 다른 두 상품 — 하나는 전부 긍정, 하나는 전부 부정
    d.execute("insert into item(item_id, name) values(?,?)", ("P1", "무선이어폰"))
    d.execute("insert into item(item_id, name) values(?,?)", ("P2", "무선이어폰"))
    for i in range(5):
        d.execute("insert into aspect_sentiment(review_id,item_id,aspect,sentiment,confidence,evidence)"
                  " values(?,?,?,?,?,?)", (i, "P1", "배송", "positive", 0.9, "x"))
        d.execute("insert into aspect_sentiment(review_id,item_id,aspect,sentiment,confidence,evidence)"
                  " values(?,?,?,?,?,?)", (100 + i, "P2", "배송", "negative", 0.9, "x"))
    d.commit()

    rows = db.summary(d)
    by_item = {iid: (pos, neg) for iid, name, aspect, pos, neg in rows}

    assert by_item["P1"] == (5, 0)   # P1은 전부 긍정으로 따로 집계돼야 함
    assert by_item["P2"] == (0, 5)   # P2는 전부 부정으로 따로 집계돼야 함(예전엔 합쳐져 5/5로 나왔음)
