"""Block mode scanner mixin."""

from collections.abc import Callable, Iterator

from patitas.config import ParseConfig
from patitas.parsing.charsets import (
    FENCE_CHARS,
    THEMATIC_BREAK_CHARS,
)
from patitas.tokens import Token, TokenType


class BlockScannerMixin:
    """Mixin providing block mode scanning logic.

    Scans for block-level elements using window approach:
    1. Find end of current line (window)
    2. Classify the line content (pure logic)
    3. Emit token and commit position (always advances)

    """

    # These will be set by the Lexer class or other mixins
    _source: str
    _config: ParseConfig
    _pos: int
    _list_indent: int
    _consumed_newline: bool
    _text_transformer: Callable[[str], str] | None

    def _save_location(self) -> None:
        """Save current location for O(1) token location creation."""
        raise NotImplementedError

    def _find_line_end(self) -> int:
        """Find end of current line."""
        raise NotImplementedError

    def _calc_indent(self, line: str) -> tuple[int, int]:
        """Calculate indent level and content start position."""
        raise NotImplementedError

    def _chars_for_indent(self, line: str, target_indent: int) -> int:
        """Calculate how many characters to skip to consume target_indent spaces."""
        col = 0
        pos = 0
        line_len = len(line)  # Cache length
        while pos < line_len and col < target_indent:
            char = line[pos]
            if char == " ":
                col += 1
                pos += 1
            elif char == "\t":
                # Tab expands to next multiple of 4
                tab_width = 4 - (col % 4)
                col += tab_width
                pos += 1
            else:
                break
        return pos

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

    # Classifier methods (provided by classifier mixins)
    def _try_classify_fence_start(
        self, content: str, line_start: int, indent: int = 0, *, change_mode: bool = True
    ) -> Token | None:
        raise NotImplementedError

    def _try_classify_html_block_start(
        self, content: str, line_start: int, full_line: str, indent: int = 0
    ) -> Iterator[Token] | None:
        raise NotImplementedError

    def _try_classify_atx_heading(
        self, content: str, line_start: int, indent: int = 0
    ) -> Token | None:
        raise NotImplementedError

    def _classify_block_quote(
        self, content: str, line_start: int, indent: int = 0
    ) -> Iterator[Token]:
        raise NotImplementedError

    def _try_classify_thematic_break(
        self, content: str, line_start: int, indent: int = 0
    ) -> Token | None:
        raise NotImplementedError

    def _try_classify_list_marker(
        self, content: str, line_start: int, indent: int = 0
    ) -> Iterator[Token] | None:
        raise NotImplementedError

    def _try_classify_footnote_def(
        self, content: str, line_start: int, indent: int = 0
    ) -> Token | None:
        raise NotImplementedError

    def _try_classify_link_reference_def(
        self, content: str, line_start: int, indent: int = 0
    ) -> Token | None:
        raise NotImplementedError

    def _try_classify_directive_start(
        self, content: str, line_start: int, indent: int = 0
    ) -> Iterator[Token] | None:
        raise NotImplementedError

    def _indented_code_token(self, line: str, line_start: int, indent: int) -> Token:
        code = line[self._chars_for_indent(line, 4) :]
        return self._make_token(
            TokenType.INDENTED_CODE,
            code + ("\n" if self._consumed_newline else ""),
            line_start,
            line_indent=indent,
        )

    def _scan_block(self) -> Iterator[Token]:
        """Scan for block-level elements using window approach."""
        self._save_location()
        line_start = self._pos
        line_end = self._find_line_end()
        source = self._source  # Cache source reference
        line = source[line_start:line_end]

        indent, content_start = self._calc_indent(line)
        content = line[content_start:]

        if self._text_transformer:
            content = self._text_transformer(content)

        self._commit_to(line_end)

        if not content or content.isspace():
            self._previous_line_blank = True
            yield self._make_token(TokenType.BLANK_LINE, "", line_start, line_indent=0)
            return

        # A fence may be indented up to three spaces relative to its item.
        # Blank lines above do not close the item.
        previous_item_indent = self._list_indent
        if indent < previous_item_indent:
            self._list_indent = 0
        first_char = content[0]
        if first_char in FENCE_CHARS and indent < self._list_indent + 4:
            token = self._try_classify_fence_start(content, line_start, indent)
            if token:
                self._previous_line_blank = False
                yield token
                return

        if indent >= 4:
            yield self._indented_code_token(line, line_start, indent)
            self._previous_line_blank = False
            return

        if first_char == "<":
            html_result = self._try_classify_html_block_start(content, line_start, line, indent)
            if html_result:
                self._previous_line_blank = False
                yield from html_result
                return

        if first_char == "#":
            token = self._try_classify_atx_heading(content, line_start, indent)
            if token:
                self._previous_line_blank = False
                yield token
                return

        if first_char == ">":
            yield from self._classify_block_quote(content, line_start, indent)
            return

        if first_char in THEMATIC_BREAK_CHARS:
            token = self._try_classify_thematic_break(content, line_start, indent)
            if token:
                yield token
                return

        list_tokens = self._try_classify_list_marker(content, line_start, indent)
        if list_tokens is not None:
            marker = next(list_tokens)
            # Ordered markers other than 1 cannot interrupt a paragraph.
            if (
                previous_item_indent
                or self._previous_line_blank
                or not first_char.isdigit()
                or (marker.value.strip()[:-1].lstrip("0") == "1")
            ):
                self._list_indent = _item_content_indent(line, marker)
            self._previous_line_blank = False
            yield marker
            yield from list_tokens
            return

        if (
            first_char == "["
            and content.startswith("[^")
            and (self._config.profile is None or self._config.footnotes_enabled)
        ):
            footnote_token = self._try_classify_footnote_def(content, line_start, indent)
            if footnote_token is not None:
                self._previous_line_blank = False
                yield footnote_token
                return

        elif first_char == "[":
            link_ref_token = self._try_classify_link_reference_def(content, line_start, indent)
            if link_ref_token is not None:
                self._previous_line_blank = False
                yield link_ref_token
                return

        if first_char == ":" and self._config.profile != "commonmark":
            directive_tokens = self._try_classify_directive_start(content, line_start, indent)
            if directive_tokens is not None:
                self._previous_line_blank = False
                yield from directive_tokens
                return

        indented_content = " " * indent + content.rstrip("\n")
        self._previous_line_blank = False
        yield self._make_token(
            TokenType.PARAGRAPH_LINE,
            indented_content,
            line_start,
            line_indent=indent,
        )


def _item_content_indent(line: str, marker: Token) -> int:
    """Return the content column for a nonempty list item (CommonMark 5.2)."""
    width = len(marker.value.rstrip())
    column = width
    for index in range(width, len(line)):
        char = line[index]
        if char == " ":
            column += 1
        elif char == "\t":
            column += 4 - column % 4
        else:
            return column if column - width <= 4 else width + 1
    return 0
