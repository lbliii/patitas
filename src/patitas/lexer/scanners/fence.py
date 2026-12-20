"""Fenced code mode scanner mixin."""

from collections.abc import Iterator

from patitas.lexer.modes import LexerMode
from patitas.tokens import Token, TokenType


class FenceScannerMixin:
    """Mixin providing fenced code mode scanning logic.

    Scans content inside fenced code blocks, detecting the closing fence.

    """

    # These will be set by the Lexer class
    _source: str
    _pos: int
    _list_indent: int
    _mode: LexerMode
    _fence_char: str
    _fence_count: int
    _fence_info: str
    _fence_indent: int
    _consumed_newline: bool
    _directive_stack: list[tuple[int, str]]

    def _scan_block(self) -> Iterator[Token]:
        """Scan the first line outside the list. Implemented by BlockScannerMixin."""
        raise NotImplementedError

    def _calc_indent(self, line: str) -> tuple[int, int]:
        """Calculate indentation. Implemented by Lexer."""
        raise NotImplementedError

    def _save_location(self) -> None:
        """Save current location for O(1) token location creation."""
        raise NotImplementedError

    def _find_line_end(self) -> int:
        """Find end of current line."""
        raise NotImplementedError

    def _commit_to(self, line_end: int) -> None:
        """Commit position to line_end."""
        raise NotImplementedError

    def _make_token(
        self,
        token_type: TokenType,
        value: str,
        start_pos: int,
        *,
        start_col: int | None = None,
        end_pos: int | None = None,
        line_indent: int = -1,
    ) -> Token:
        """Create token with raw coordinates. Implemented by Lexer."""
        raise NotImplementedError

    def _is_closing_fence(self, line: str) -> bool:
        """Check if line is a closing fence. Implemented by FenceClassifierMixin."""
        raise NotImplementedError

    def _leave_code_fence(self) -> None:
        self._mode = LexerMode.DIRECTIVE if self._directive_stack else LexerMode.BLOCK
        self._fence_char = ""
        self._fence_count = 0
        self._fence_info = ""
        self._fence_indent = 0

    def _scan_code_fence_content(self) -> Iterator[Token]:
        """Scan content inside fenced code block using window approach.

        Yields:
            FENCED_CODE_CONTENT tokens for each line, or FENCED_CODE_END
            when the closing fence is found.
        """
        # Save location BEFORE scanning (for O(1) location tracking)
        self._save_location()

        line_start = self._pos
        line_end = self._find_line_end()
        line = self._source[line_start:line_end]

        # A nonblank dedent ends the containing list item even when the
        # fence was never closed. Dispatch this line before committing it.
        closing_line = line
        if self._list_indent and not self._directive_stack:
            indent, pos = self._calc_indent(line)
            if indent < self._list_indent and pos < len(line):
                self._leave_code_fence()
                yield from self._scan_block()
                return
            if indent < self._list_indent + 4:
                closing_line = line[pos:]

        if self._is_closing_fence(closing_line):
            self._commit_to(line_end)
            fence_char = self._fence_char
            self._leave_code_fence()
            yield self._make_token(
                TokenType.FENCED_CODE_END,
                fence_char * 3,
                line_start,
                line_indent=0,  # Closing fence indent is handled separately
            )
            return

        # Regular content line
        self._commit_to(line_end)

        # Include newline in content if we consumed one
        content = line
        if self._consumed_newline:
            content = line + "\n"

        yield self._make_token(
            TokenType.FENCED_CODE_CONTENT,
            content,
            line_start,
            line_indent=0,  # Content indent is preserved in value
        )
