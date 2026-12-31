"""Regression tests for emphasis delimiter-index opener tracking.

Public Markdown currently emits only ``*``, ``_``, and ``~`` delimiters, which
are pre-seeded in the delimiter index. These tests cover the internal invariant
that unseeded delimiter characters still record openers for later closers.
"""

from typing import cast

from patitas.parsing.inline.emphasis import EmphasisMixin
from patitas.parsing.inline.tokens import DelimiterChar, DelimiterToken, TextToken


class _EmphasisHost(EmphasisMixin):
    """Minimal host for calling ``_process_emphasis`` in isolation."""


def _delim(
    char: str,
    *,
    can_open: bool,
    can_close: bool,
    run_length: int = 1,
) -> DelimiterToken:
    return DelimiterToken(
        char=cast(DelimiterChar, char),
        run_length=run_length,
        can_open=can_open,
        can_close=can_close,
    )


class TestUnseededDelimiterIndex:
    """Unseeded delimiter chars must keep opener stacks across tokens."""

    def test_open_only_then_close_only_matches(self) -> None:
        """An open-only delimiter must remain visible to a later closer."""
        tokens = [
            _delim("+", can_open=True, can_close=False),
            TextToken(content="x"),
            _delim("+", can_open=False, can_close=True),
        ]

        registry = _EmphasisHost()._process_emphasis(tokens)

        assert [(m.opener_idx, m.closer_idx, m.match_count) for m in registry.matches] == [
            (0, 2, 1)
        ]

    def test_both_flanking_delimiters_match(self) -> None:
        """A delimiter that can open and close must be indexed after a failed close."""
        tokens = [
            _delim("+", can_open=True, can_close=True),
            TextToken(content="x"),
            _delim("+", can_open=True, can_close=True),
        ]

        registry = _EmphasisHost()._process_emphasis(tokens)

        assert [(m.opener_idx, m.closer_idx, m.match_count) for m in registry.matches] == [
            (0, 2, 1)
        ]

    def test_seeded_asterisk_still_matches(self) -> None:
        """Pre-seeded CommonMark delimiters keep matching after the index change."""
        tokens = [
            _delim("*", can_open=True, can_close=False),
            TextToken(content="x"),
            _delim("*", can_open=False, can_close=True),
        ]

        registry = _EmphasisHost()._process_emphasis(tokens)

        assert [(m.opener_idx, m.closer_idx, m.match_count) for m in registry.matches] == [
            (0, 2, 1)
        ]
