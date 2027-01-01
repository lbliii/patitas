"""Highlighter protocol checks belong at configuration time, not per code block."""

import builtins
from collections.abc import Iterator

import pytest

from patitas import Markdown, highlighting
from patitas.highlighting import Highlighter, highlight, set_highlighter


class ProtocolHighlighter:
    def highlight(
        self,
        code: str,
        language: str,
        *,
        hl_lines: list[int] | None = None,
        show_linenos: bool = False,
    ) -> str:
        suffix = ":linenos" if show_linenos else ""
        return f'<pre class="protocol-{language}{suffix}"><code>{code}</code></pre>'

    def supports_language(self, language: str) -> bool:
        return True


class CallableAndProtocol(ProtocolHighlighter):
    def __call__(self, code: str, language: str) -> str:
        return f'<pre class="callable-{language}"><code>{code}</code></pre>'


@pytest.fixture
def restore_highlighter() -> Iterator[None]:
    previous = highlighting.get_highlighter()
    tried = highlighting._tried_rosettes
    try:
        yield
    finally:
        set_highlighter(previous)
        highlighting._tried_rosettes = tried


def _count_protocol_checks(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    checks = [0]
    real_isinstance = builtins.isinstance

    def counting_isinstance(obj: object, cls: object) -> bool:
        if cls is Highlighter:
            checks[0] += 1
        return real_isinstance(obj, cls)

    monkeypatch.setattr(builtins, "isinstance", counting_isinstance)
    return checks


def test_protocol_checks_stay_constant_across_code_blocks(
    monkeypatch: pytest.MonkeyPatch, restore_highlighter: None
) -> None:
    set_highlighter(ProtocolHighlighter())
    checks = _count_protocol_checks(monkeypatch)

    outputs = [highlight(f"x = {i}", "python") for i in range(12)]

    assert checks[0] == 0
    assert outputs[0] == '<pre class="protocol-python"><code>x = 0</code></pre>'
    assert len(set(outputs)) == 12


def test_set_highlighter_classifies_protocol_once(
    monkeypatch: pytest.MonkeyPatch, restore_highlighter: None
) -> None:
    checks = _count_protocol_checks(monkeypatch)
    set_highlighter(ProtocolHighlighter())
    assert checks[0] == 1
    highlight("print(1)", "python")
    highlight("print(2)", "python")
    assert checks[0] == 1


def test_callable_highlighter_still_used(
    restore_highlighter: None,
) -> None:
    def simple(code: str, language: str) -> str:
        return f'<pre class="simple-{language}"><code>{code}</code></pre>'

    set_highlighter(simple)
    assert highlight("a", "js") == '<pre class="simple-js"><code>a</code></pre>'


def test_protocol_path_wins_when_object_is_also_callable(
    restore_highlighter: None,
) -> None:
    set_highlighter(CallableAndProtocol())
    assert highlight("a", "js", show_linenos=True) == (
        '<pre class="protocol-js:linenos"><code>a</code></pre>'
    )


def test_markdown_highlight_uses_configured_protocol(
    restore_highlighter: None,
) -> None:
    set_highlighter(ProtocolHighlighter())
    html = Markdown(highlight=True)("```python\nprint(1)\n```\n")
    assert 'class="protocol-python"' in html
