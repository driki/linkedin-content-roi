import pytest
from tracker.core import Tracker

@pytest.fixture
def t(tmp_path):
    return Tracker(db_path=str(tmp_path / "test.db"))

def test_log(t):
    assert t.log("test post") == 1

def test_log_and_update(t):
    pid = t.log("post", fmt="text_image", word_count=120, tags="data,growth")
    r = t.update(pid, impressions=1000, likes=30, comments=8, shares=3)
    assert r["engagement_rate"] == 4.1
    assert r["engagement_score"] > 0

def test_history(t):
    t.log("first"); t.log("second")
    h = t.history()
    assert len(h) == 2
    assert h[0]["topic"] == "second"

def test_insights_empty(t):
    i = t.insights()
    assert i["total_posts"] == 0

def test_insights_with_data(t):
    pid = t.log("topic", tags="startup,growth")
    t.update(pid, impressions=500, likes=20, comments=5)
    i = t.insights()
    assert i["total_posts"] == 1
    assert "startup" in i["by_tag"]

def test_export_csv(t):
    t.log("test")
    csv = t.export_csv()
    assert "topic" in csv

def test_engagement_weights(t):
    pid = t.log("test")
    # 1 comment (5x) should score higher than 5 likes (1x each)
    r1 = t.update(pid, impressions=100, likes=0, comments=1)
    pid2 = t.log("test2")
    r2 = t.update(pid2, impressions=100, likes=5, comments=0)
    assert r1["engagement_score"] >= r2["engagement_score"]

def test_format_tracking(t):
    t.log("text post", fmt="text")
    t.log("image post", fmt="text_image")
    h = t.history()
    formats = {p["format"] for p in h}
    assert "text" in formats and "text_image" in formats

def test_tags_parsing(t):
    pid = t.log("tagged", tags="ai,ml,data")
    t.update(pid, impressions=100, likes=10, comments=2)
    i = t.insights()
    assert "ai" in i["by_tag"]
    assert "ml" in i["by_tag"]
