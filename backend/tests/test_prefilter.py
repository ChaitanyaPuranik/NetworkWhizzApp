from datetime import date

import pytest

from app.recommendation.prefilter import old_link, old_page

TODAY = date(2026, 6, 15)


@pytest.mark.parametrize(
    "text",
    [
        "Join us on September 17, 2025.",
        "Held May 7-9, 2026 in Toronto",
        "Date: 3rd March 2026",
        "Starts 2026-06-14",
        "Our 2018 conference was a hit. See you in 2019.",
        "The 2024 recap ![photo](https://x.test/uploads/2027/a.png)",
    ],
)
def test_skips_pages_about_the_past(text):
    assert old_page(text, TODAY)


@pytest.mark.parametrize(
    "text",
    [
        "Join us on June 15, 2026.",
        "Held June 14-16, 2026",
        "Posted January 5, 2026. Also on Oct. 2, 2026.",
        "Posted January 5, 2026. The 2027 summit is coming.",
        "Meet us next Thursday, March 5.",
        "Copyright 2026. Our 2019 meetup.",
        "",
    ],
)
def test_keeps_pages_that_may_be_upcoming(text):
    assert old_page(text, TODAY) is None


@pytest.mark.parametrize(
    "url, title, old",
    [
        ("https://x.test/2024-summit", "Summit", True),
        ("https://x.test/summit", "The 2025 Summit", True),
        ("https://x.test/2025-recap", "Summit 2027", False),
        ("https://x.test/events/100202025", "Tech Job Fair", False),
    ],
)
def test_old_links(url, title, old):
    assert bool(old_link(url, title, TODAY)) is old
