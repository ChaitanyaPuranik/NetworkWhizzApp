import pytest

from app.recommendation.queries import build_queries
from app.schemas import Profile


def profile(**changes):
    values = {
        "region": "Toronto",
        "province": "Ontario",
        "country": "canada",
        "career_field": "Software",
        "career_stage": "early",
        "topics": ["Cloud", "Payments"],
        "interested_companies": ["Shopify", "Dayforce", "Hatch", "Google", "IBM"],
        "goals": "secret goal",
        "full_name": "Ada",
        **changes,
    }
    return Profile(**values)


def texts(p, turn=0):
    return [q.text for q in build_queries(p, turn)]


def test_builds_topic_and_company_queries():
    assert texts(profile()) == [
        "cloud networking meetup in toronto, ontario",
        "payments hackathon in toronto, ontario",
        "software career fair in toronto, ontario",
        "shopify events in toronto, ontario",
        "dayforce events in toronto, ontario",
    ]
    assert {q.country for q in build_queries(profile())} == {"canada"}


def test_career_field_stands_in_for_topics():
    assert texts(profile(topics=[]))[0] == "software networking meetup in toronto, ontario"


def test_turn_moves_on_to_other_companies():
    assert texts(profile(), turn=1)[-2:] == [
        "hatch events in toronto, ontario",
        "google events in toronto, ontario",
    ]


def test_online_drops_city_and_country():
    queries = build_queries(profile(event_format="online"))
    assert all(q.text.endswith(" online") and q.country is None for q in queries)


def test_country_tavily_does_not_know_is_left_out():
    assert build_queries(profile(country="atlantis"))[0].country is None


def test_free_text_and_name_are_never_searched():
    joined = " ".join(texts(profile()))
    assert "secret" not in joined and "ada" not in joined.split()


def test_incomplete_profile_gives_nothing():
    assert build_queries(profile(region=None)) == []
    assert build_queries(profile(career_field=None)) == []


@pytest.mark.parametrize("stage", ["student", "early", "mid", "senior", None])
def test_every_topic_is_searched_at_every_career_stage(stage):
    topics = ["cloud", "payments", "ai", "security"]
    profile = Profile(
        region="Toronto", career_field="Software", career_stage=stage, topics=topics
    )

    texts = [q.text for q in build_queries(profile)]

    for topic in topics:
        assert any(t.startswith(f"{topic} ") for t in texts), topic
    fairs = [t for t in texts if "career fair" in t]
    assert fairs == (["software career fair in toronto"] if stage in ("student", "early") else [])
