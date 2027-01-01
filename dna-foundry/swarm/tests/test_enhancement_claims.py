"""Enhancement lanes: reviews/social/pomelli claims, gates, fail-closed."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from enhancement_claims import run_pomelli, run_reviews, run_social  # noqa: E402
from lane_agents import PROFILES, run_lane  # noqa: E402

SCORECARD = {
    "company": "Acme", "slug": "acme", "fetched_at": "2026-12-30",
    "sources": [
        {"source": "TripAdvisor", "rating": 4.6, "count": 843, "url": "https://ta.example/x"},
        {"source": "Booking.com", "rating": 4.55, "count": 404,
         "url": "https://acme.example/", "note": "9.1/10, owner-site reported"},
        {"source": "Hotels.com", "rating": 4.8, "count": 91, "mirror": True,
         "in_average": False, "note": "Expedia pool mirror"},
        {"source": "Yelp", "rating": None, "count": None, "url": None},
    ],
    "weighted_average": 4.58, "simple_average": 4.58,
    "themes_positive": ["staff"], "themes_negative": ["small rooms"],
    "provenance": "test fixture",
}


def _fixture(tmp):
    d = Path(tmp); (d / "scorecard.json").write_text(json.dumps(SCORECARD))
    return str(d / "scorecard.json")


def test_reviews_claims_and_gates(tmp_path):
    res = run_reviews("https://acme.example/", scorecard_path=_fixture(tmp_path))
    by_field = {}
    for c in res["claims"]:
        by_field.setdefault(c["field"], []).append(c)
        assert c["lane"] == "reviews" and c["source_url"] is not None
    assert len(by_field["reviews.source_rating"]) == 3
    nulls = by_field["reviews.source_checked_null"]
    assert len(nulls) == 1 and nulls[0]["value"]["rating"] is None  # null stays null
    # owner-reported + mirror below public gate; direct source public-eligible
    vis = {c["value"]["source"]: c["visibility"]
           for c in by_field["reviews.source_rating"]}
    assert vis == {"TripAdvisor": "public-eligible",
                   "Booking.com": "confirm", "Hotels.com": "confirm"}
    sc = res["scorecard"]
    assert sc["sources_in_average"] == 2 and sc["coverage"] == "3/4"
    assert sc["weighted_average"] == 4.58 and sc["overall_grade"] == "A"
    assert sc["drift"]["spread"] == 0.05
    assert res["drift_vs_card"]["card_rating"] is None
    themes = by_field["reviews.theme_positive"] + by_field["reviews.theme_negative"]
    assert all(c["visibility"] == "confirm" for c in themes)


def test_reviews_fail_closed_unknown_company():
    res = run_lane("reviews", "https://no-such-company-xyz.example/")
    assert res["ok"] is False and "no existing scorecard" in res["error"]


def test_social_public_links_only():
    html = ('<a href="https://www.instagram.com/acme">ig</a>'
             '<a href="https://facebook.com/acme">fb</a>'
             '<a href="/about">about</a>')
    res = run_social("https://acme.example/", html)
    assert res["platforms"] == ["facebook", "instagram"]
    assert all(c["visibility"] == "public-eligible" for c in res["claims"])
    try:
        run_social("https://acme.example/", "<p>none</p>")
        assert False
    except RuntimeError:
        pass


def test_pomelli_claims_always_confirm(tmp_path):
    f = tmp_path / "export.json"
    f.write_text(json.dumps({"business_name": "Acme", "tagline": "Stay",
                             "unknown_key": "x"}))
    res = run_pomelli("https://acme.example/", str(f))
    assert res["claims"] and all(
        c["visibility"] == "confirm" and c["confidence"] <= 0.69
        and c["status"] == "inferred" for c in res["claims"])
    assert "unknown_key" in res["refused_keys"]


def test_profiles_registered_sid_slots_null():
    for lane in ("reviews", "social", "pomelli", "agent-reach"):
        ident = PROFILES[lane]["identity"]
        assert ident["sid_id"] is None and ident["npub"] is None
    assert PROFILES["agent-reach"]["status"] == "blocked"
    assert "cookie auth" in PROFILES["agent-reach"]["reason"]
    res = run_lane("agent-reach", "https://acme.example/")
    assert res["ok"] is False  # blocked lanes never spawn
