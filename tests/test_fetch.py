"""Fetcher behaviour that a contributor could silently break."""

from jobs_in.fetch import _parse_robots, _robots_allows


def test_parses_a_star_group() -> None:
    rules = _parse_robots(
        """
        User-agent: *
        Disallow: /private/
        Allow: /
        """
    )
    assert ("/private/", False) in rules
    assert ("/", True) in rules


def test_ignores_other_agents_groups() -> None:
    rules = _parse_robots(
        """
        User-agent: Googlebot
        Disallow: /

        User-agent: *
        Disallow: /only-for-all/
        """
    )
    assert ("/", False) not in rules
    assert ("/only-for-all/", False) in rules


def test_strips_comments_and_blank_lines() -> None:
    rules = _parse_robots(
        """
        # a comment
        User-agent: *   # inline comment
        Disallow: /x/
        """
    )
    assert rules == [("/x/", False)]


def test_longest_rule_wins() -> None:
    """The usual convention: a specific Allow beats a broad Disallow."""
    rules = [("/", False), ("/jobs/", True)]
    assert _robots_allows(rules, "/jobs/thing") is True
    assert _robots_allows(rules, "/other/thing") is False


def test_empty_rules_allow_everything() -> None:
    assert _robots_allows([], "/anything") is True


def test_wildcard_rule_is_treated_as_prefix() -> None:
    rules = [("/wp-content/uploads/*", False)]
    assert _robots_allows(rules, "/wp-content/uploads/a/b.pdf") is False
    assert _robots_allows(rules, "/articles/x") is True


def test_crawl_delay_from_a_real_site_shape() -> None:
    """freejobalert publishes an allow-everything group with a few exceptions."""
    rules = _parse_robots(
        """
        User-agent: *
        Allow: /
        Disallow: /*?utm_
        Disallow: /*?replytocom
        """
    )
    assert _robots_allows(rules, "/2026/test/") is True
    assert _robots_allows(rules, "/articles/x?utm_source=feed") is False
