import pytest
import requests

from prayer_calendar.fetch import fetch_page, widget_url


class FakeResponse:
    def __init__(self, status, body=b""):
        self.status_code, self.content = status, body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FakeSession:
    def __init__(self, *outcomes):
        self.outcomes, self.calls = list(outcomes), []

    def get(self, url, headers, timeout):
        self.calls.append({"url": url, "headers": headers, "timeout": timeout})
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def test_retries_then_succeeds():
    session, sleeps = FakeSession(requests.ConnectionError("coupé"), FakeResponse(200, "Mosquée".encode())), []
    assert fetch_page("https://mawaqit.net/fr/x", session, sleeps.append) == "Mosquée"
    assert len(session.calls) == 2 and sleeps == [5]
    call = session.calls[0]
    assert call["timeout"] == 30
    assert call["headers"]["User-Agent"].startswith("Mozilla/5.0")
    assert call["headers"]["Accept-Language"].startswith("fr-FR")


@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://mawaqit.net/fr/grande-mosquee-de-paris", "https://mawaqit.net/fr/w/grande-mosquee-de-paris"),
        ("https://mawaqit.net/en/x/", "https://mawaqit.net/en/w/x"),
        ("https://www.mawaqit.net/fr/x", "https://www.mawaqit.net/fr/w/x"),
        ("https://mawaqit.net/fr/w/x", "https://mawaqit.net/fr/w/x"),
        ("https://mawaqit.net/fr/m/x", "https://mawaqit.net/fr/m/x"),
        ("https://example.org/fr/x", "https://example.org/fr/x"),
    ],
)
def test_widget_url(url, expected):
    assert widget_url(url) == expected


def test_fetches_the_widget_of_the_configured_page():
    session = FakeSession(FakeResponse(200, b"ok"))
    fetch_page("https://mawaqit.net/fr/grande-mosquee-de-paris", session, lambda _: None)
    assert session.calls[0]["url"] == "https://mawaqit.net/fr/w/grande-mosquee-de-paris"


def test_gives_up_after_two_retries():
    session, sleeps = FakeSession(FakeResponse(503), FakeResponse(503), FakeResponse(503), FakeResponse(200)), []
    with pytest.raises(requests.HTTPError):
        fetch_page("https://mawaqit.net/fr/x", session, sleeps.append)
    assert len(session.calls) == 3 and sleeps == [5, 10]
