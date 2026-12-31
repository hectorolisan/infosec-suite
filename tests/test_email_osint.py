import pytest

from src import email_osint


def result(domain, exists=False, rate_limit=False, **extra):
    return {"domain": domain, "exists": exists, "rateLimit": rate_limit, **extra}


def test_summarize_separates_unreliable_answers():
    results = [
        result("spotify.com", exists=True),
        result("github.com"),
        result("ebay.com", exists=True, rate_limit=True),
        result("adobe.com", error=True),
        result("strava.com", error=True),
        result("strava.com", error=True),
    ]
    assert email_osint.summarize(results) == {
        "checked": 6,
        "found": ["spotify.com"],
        "inconclusive": ["adobe.com", "ebay.com", "strava.com"],
    }


@pytest.mark.parametrize("email", ["", "ana", "ana@example", "ana@example.com\n", "a b@example.com"])
def test_validate_email_rejects_invalid(email):
    with pytest.raises(ValueError):
        email_osint.validate_email(email)


@pytest.mark.parametrize("username", ["", "--csv", "../ana", "ana b", "ana{?}"])
def test_validate_username_rejects_options_and_paths(username):
    with pytest.raises(ValueError):
        email_osint.validate_username(username)


def test_parse_sherlock_keeps_claimed_profiles_with_web_links(tmp_path):
    report = tmp_path / "report.csv"
    report.write_text(
        "username,name,url_main,url_user,exists,http_status,response_time_s\n"
        "ana,GitHub,https://github.com,https://github.com/ana,Claimed,200,0.1\n"
        "ana,GitLab,https://gitlab.com,https://gitlab.com/ana,Available,404,0.1\n"
        "ana,Malo,https://malo.example,javascript:alert(1),Claimed,200,0.1\n",
        encoding="utf-8",
    )
    assert email_osint.parse_sherlock(report) == [{"site": "GitHub", "url": "https://github.com/ana"}]


def test_username_without_sherlock_fails_before_checking_the_email(monkeypatch):
    monkeypatch.setattr(email_osint, "find_spec", lambda _: None)
    monkeypatch.setattr(email_osint, "check_email", lambda _: pytest.fail("no debe ejecutarse"))
    with pytest.raises(RuntimeError, match="sherlock"):
        email_osint.investigate("ana@example.com", "ana")
