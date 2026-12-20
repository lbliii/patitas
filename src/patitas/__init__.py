"""
Patitas — Modern Markdown Parser for Python 3.14t

A CommonMark-compliant Markdown parser designed for free-threaded Python.
Features O(n) guaranteed parsing, typed AST, and minimal dependencies (PyYAML for frontmatter).

Quick Start:
    >>> from patitas import parse, render
    >>> doc = parse("# Hello, World!")
    >>> html = render(doc)
    >>> print(html)
    <h1 id="hello-world">Hello, World!</h1>

    >>> # Or use the high-level Markdown class
    >>> from patitas import Markdown
    >>> md = Markdown()
    >>> html = md("# Hello **World**")

Custom Directives:
    >>> from patitas import Markdown, create_registry_with_defaults
    >>>
    >>> # Extend defaults with your own directives
    >>> builder = create_registry_with_defaults()
    >>> builder.register(MyCustomDirective())
    >>> md = Markdown(directive_registry=builder.build())
    >>> html = md(":::{my-directive}\\nContent\\n:::")

Installation:
    pip install patitas              # Core parser + frontmatter (PyYAML)
    pip install patitas[syntax]      # + Syntax highlighting via Rosettes
"""

from collections.abc import Iterable

from patitas.cache import DictParseCache, ParseCache, hash_config, hash_content
from patitas.config import (
    ParseConfig,
    _ParseSettings,
    _validate_profile,
    get_parse_config,
    parse_config_context,
    reset_parse_config,
    set_parse_config,
)
from patitas.context import CONTENT_CONTEXT_MAP, context_paths_for
from patitas.differ import ASTChange, diff_documents
from patitas.directives.decorator import directive
from patitas.directives.registry import (
    DirectiveRegistry,
    DirectiveRegistryBuilder,
    _registry_for_profile,
    create_default_registry,
    create_registry_with_defaults,
)
from patitas.excerpt import extract_excerpt, extract_meta_description
from patitas.frontmatter import extract_body, parse_frontmatter
from patitas.icons import has_icon_resolver
from patitas.incremental import parse_incremental
from patitas.lexer import Lexer
from patitas.linting import Diagnostic, LintRule, Severity, lint
from patitas.location import SourceLocation
from patitas.nodes import (
    Block,
    BlockQuote,
    CodeSpan,
    Directive,
    Document,
    Emphasis,
    FencedCode,
    FootnoteDef,
    FootnoteRef,
    Heading,
    HtmlBlock,
    HtmlInline,
    Image,
    IndentedCode,
    Inline,
    LineBreak,
    Link,
    List,
    ListItem,
    Math,
    MathBlock,
    Paragraph,
    Role,
    SoftBreak,
    Strikethrough,
    Strong,
    Table,
    TableCell,
    TableRow,
    Text,
    ThematicBreak,
)
from patitas.notebook import parse_notebook
from patitas.parser import Parser
from patitas.preview import Preview
from patitas.profiling import ParseAccumulator, get_parse_accumulator, profiled_parse
from patitas.renderers.html import HtmlRenderer, RenderContext, _RenderedFence
from patitas.renderers.llm import LlmRenderer, render_llm
from patitas.renderers.protocol import ASTRenderer
from patitas.roles import (
    RoleHandler,
    RoleRegistry,
    RoleRegistryBuilder,
)
from patitas.roles import (
    create_default_registry as create_default_role_registry,
)
from patitas.sanitize import Policy, sanitize
from patitas.serialization import from_dict, from_json, to_dict, to_json
from patitas.text import extract_text
from patitas.tokens import Token, TokenType
from patitas.visitor import BaseVisitor, transform

__version__ = "0.6.0"


def parse(
    source: str,
    *,
    profile: str | None = None,
    plugins: list[str] | None = None,
    max_nesting_depth: int = 100,
    source_file: str | None = None,
    directive_registry: DirectiveRegistry | None = None,
    cache: ParseCache | None = None,
) -> Document:
    """Parse Markdown source into a typed AST.

    Args:
        source: Markdown source text
        profile: Omit for compatibility, or choose "commonmark" or "patitas".
        plugins: Optional syntax plugins for this parse.
        max_nesting_depth: Limit on block and inline nesting.
        source_file: Optional source file path for error messages
        directive_registry: Custom directive registry (uses defaults if None)
        cache: Optional content-addressed parse cache. When provided, checks cache
            before parsing; on miss, parses and stores result. Cache is bypassed
            when config has text_transformer set. For parallel parsing, use a
            thread-safe cache implementation.

    Returns:
        Document AST root node

    Example:
        >>> doc = parse("# Hello **World**")
        >>> doc.children[0]
        Heading(level=1, ...)

        >>> # With parse cache
        >>> from patitas import DictParseCache
        >>> cache = DictParseCache()
        >>> doc = parse("# Hello", cache=cache)
    """
    md = Markdown(
        profile=profile,
        plugins=plugins,
        directive_registry=directive_registry,
        max_nesting_depth=max_nesting_depth,
    )
    with parse_config_context(md._config):
        return md._parse(source, source_file, cache, profile_metrics=True)


def render(
    doc: Document,
    *,
    profile: str | None = None,
    source: str = "",
    highlight: bool = False,
    directive_registry: DirectiveRegistry | None = None,
    role_registry: RoleRegistry | None = None,
) -> str:
    """Render an AST Document to HTML.

    Args:
        doc: Document AST to render
        profile: Use the same selection as parse().
        source: Original source (needed for zero-copy code block extraction)
        highlight: Enable syntax highlighting for code blocks
        directive_registry: Custom directive registry for rendering
        role_registry: Custom role registry for rendering inline roles
            (e.g. ``{kbd}`Ctrl` ``). Uses the built-in roles if None.

    Returns:
        HTML string

    Example:
        >>> doc = parse("# Hello")
        >>> html = render(doc)
        >>> print(html)
        <h1 id="hello">Hello</h1>
    """
    return Markdown(
        profile=profile,
        highlight=highlight,
        directive_registry=directive_registry,
        role_registry=role_registry,
    ).render(doc, source=source)


class Markdown:
    """High-level Markdown processor combining parser and renderer.

    Usage:
        >>> md = Markdown()
        >>> html = md("# Hello **World**")
        '<h1 id="hello-world">Hello <strong>World</strong></h1>\\n'

        >>> # Access the AST
        >>> doc = md.parse("# Heading")
        >>> print(doc.children[0].level)
        1

        >>> # Custom directives
        >>> from patitas import DirectiveRegistryBuilder
        >>> builder = DirectiveRegistryBuilder()
        >>> builder.register(MyDirective())
        >>> md = Markdown(directive_registry=builder.build())

    Thread Safety:
        Uses ContextVar for thread-local configuration. Safe to use multiple
        Markdown instances concurrently from different threads.

    """

    __slots__ = (
        "_config",
        "_custom_roles",
        "_directive_registry",
        "_highlight",
        "_plugins",
        "_role_registry",
        "_settings",
    )

    def __init__(
        self,
        *,
        profile: str | None = None,
        highlight: bool = False,
        plugins: list[str] | None = None,
        directive_registry: DirectiveRegistry | None = None,
        role_registry: RoleRegistry | None = None,
        max_nesting_depth: int = 100,
    ) -> None:
        """Initialize Markdown processor.

        Args:
            profile: None keeps existing defaults. Choose "commonmark" for strict syntax
                or "patitas" for documentation extensions.
            highlight: Enable syntax highlighting for code blocks
            plugins: List of plugin names to enable (e.g., ["table", "math"]).
                Use ["all"] to enable all built-in plugins.
            directive_registry: Custom directive registry (uses defaults if None)
            role_registry: Custom role registry for inline roles such as
                ``{kbd}`Ctrl` `` and ``{ref}`target` `` (uses the built-in
                roles if None)
            max_nesting_depth: Maximum nesting depth, bounding BOTH deep
                block-container nesting (block quotes, lists, directives) AND deep
                inline emphasis/strong nesting. Adversarially deep input of either
                kind raises a catchable ``ParseError`` instead of crashing with an
                uncaught ``RecursionError``. Default (100) is far above any
                realistic document.
        """
        _validate_profile(
            profile,
            plugins=plugins,
            highlight=highlight,
            directive_registry=directive_registry is not None,
            role_registry=role_registry is not None,
        )
        self._highlight = highlight
        self._custom_roles = role_registry is not None
        if profile != "commonmark":
            # Preserve the historical empty-registry fallback only for omitted profiles.
            if directive_registry is None or (profile is None and not directive_registry):
                directive_registry = _registry_for_profile(profile)
            if role_registry is None or (profile is None and not role_registry):
                role_registry = create_default_role_registry()
        self._directive_registry = directive_registry
        self._role_registry = role_registry

        raw_plugins = plugins or []
        if "all" in raw_plugins or (profile == "patitas" and raw_plugins):
            from patitas.plugins import BUILTIN_PLUGINS

            if profile == "patitas":
                for name in raw_plugins:
                    if name != "all" and name not in BUILTIN_PLUGINS:
                        raise ValueError(f"Unknown plugin {name!r} for profile='patitas'")
            if "all" in raw_plugins:
                raw_plugins = list(BUILTIN_PLUGINS)
        self._plugins = tuple(raw_plugins)
        self._settings = _ParseSettings(
            profile,
            self._plugins,
            max_nesting_depth,
            directive_registry is not None
            and directive_registry is not _registry_for_profile(profile),
        )

        # Build immutable config once (thread-safe, reused across calls)
        self._config = ParseConfig(
            profile=profile,
            tables_enabled="table" in self._plugins,
            strikethrough_enabled="strikethrough" in self._plugins,
            task_lists_enabled="task_lists" in self._plugins,
            footnotes_enabled="footnotes" in self._plugins,
            math_enabled="math" in self._plugins,
            autolinks_enabled="autolinks" in self._plugins,
            directive_registry=self._directive_registry,
            max_nesting_depth=max_nesting_depth,
        )

    def __call__(self, source: str) -> str:
        """Parse and render Markdown in one call.

        Args:
            source: Markdown source text

        Returns:
            HTML string

        Thread Safety:
            Sets config via ContextVar (thread-local). Safe for concurrent use.

        """
        return self.render(self.parse(source), source=source)

    @property
    def profile(self) -> str | None:
        """Explicit syntax selection, or None for existing defaults."""
        return self._config.profile

    def _parse(
        self,
        source: str,
        source_file: str | None,
        cache: ParseCache | None,
        *,
        profile_metrics: bool = False,
    ) -> Document:
        """Parse under the caller's active configuration, including on cache hits."""
        content_key = ""
        config_key = hash_config(self._config) if cache is not None else ""
        if cache is not None and config_key:
            if source_file is not None:
                config_key = hash_content(config_key + ":" + source_file)
            content_key = hash_content(source)
            cached = cache.get(content_key, config_key)
            if cached is not None:
                return cached

        blocks = Parser(source, source_file=source_file).parse()
        doc = Document(
            location=SourceLocation(1, 1, 0, len(source), source_file=source_file),
            children=tuple(blocks),
            _settings=self._settings,
        )
        if cache is not None and config_key:
            cache.put(content_key, config_key, doc)

        if profile_metrics and (acc := get_parse_accumulator()) is not None:
            acc.record_parse(source_length=len(source), node_count=len(blocks))
        return doc

    def parse(
        self,
        source: str,
        *,
        source_file: str | None = None,
        cache: ParseCache | None = None,
    ) -> Document:
        """Parse Markdown source into AST.

        Args:
            source: Markdown source text
            source_file: Optional source file path for error messages
            cache: Optional content-addressed parse cache. For parallel parsing,
                use a thread-safe cache implementation.

        Returns:
            Document AST root node

        Thread Safety:
            Sets config via ContextVar (thread-local). Safe for concurrent use.

        """
        with parse_config_context(self._config):
            return self._parse(source, source_file, cache)

    def parse_incremental(
        self,
        new_source: str,
        previous: Document,
        edit_start: int,
        edit_end: int,
        new_length: int,
        *,
        source_file: str | None = None,
    ) -> Document:
        """Apply one edit with this instance's syntax, plugins, registry and depth limit."""
        from patitas.incremental import _parse_incremental

        return _parse_incremental(
            new_source,
            previous,
            edit_start,
            edit_end,
            new_length,
            source_file,
            self._settings,
            lambda source: self.parse(source, source_file=source_file),
        )

    def parse_many(
        self,
        sources: Iterable[str],
        *,
        source_file: str | None = None,
        cache: ParseCache | None = None,
    ) -> list[Document]:
        """Parse multiple Markdown sources into AST documents.

        Use for batch parsing; avoids per-doc config set/reset.
        Sets config once, parses all, resets once. When cache is provided,
        duplicate sources within the batch hit cache.

        Args:
            sources: Iterable of Markdown source strings
            source_file: Optional source file path for error messages (applies to all)
            cache: Optional content-addressed parse cache. For parallel parsing,
                use a thread-safe cache implementation.

        Returns:
            List of Document AST nodes

        Example:
            >>> md = Markdown()
            >>> docs = md.parse_many(["# Doc 1", "# Doc 2", "# Doc 3"])
        """
        with parse_config_context(self._config):
            return [self._parse(source, source_file, cache) for source in sources]

    def render(self, doc: Document, *, source: str = "") -> str:
        """Render AST to HTML.

        Args:
            doc: Document AST to render
            source: Original source (for zero-copy code extraction)

        Returns:
            HTML string
        """
        return self._renderer(source).render(doc)

    def _renderer(self, source: str) -> HtmlRenderer:
        return HtmlRenderer(
            profile=self.profile,
            source=source,
            highlight=self._highlight,
            directive_registry=self._directive_registry,
            role_registry=self._role_registry,
        )

    def preview(self, source: str, *, source_file: str | None = None) -> Preview:
        """Parse and render a new immutable editor snapshot with these settings."""
        doc = self.parse(source, source_file=source_file)
        # External callbacks can change output even in untouched blocks.
        reusable = not (
            self._highlight
            or self._custom_roles
            or self._settings.custom_registry
            or has_icon_resolver()
        )
        fences: list[_RenderedFence] = []
        html = self._renderer(source)._render_document(
            doc, RenderContext(), fences if reusable else None
        )
        return Preview(source, doc, html, self, tuple(fences))


__all__ = [  # noqa: RUF022 — grouped by category for maintainability
    # Version
    "__version__",
    # Core API
    "parse",
    "parse_notebook",
    "render",
    # Parse cache
    "DictParseCache",
    "ParseCache",
    "hash_config",
    "hash_content",
    # Block nodes
    "Block",
    "BlockQuote",
    "Document",
    "FencedCode",
    "FootnoteDef",
    "Heading",
    "HtmlBlock",
    "IndentedCode",
    "List",
    "ListItem",
    "MathBlock",
    "Paragraph",
    "Table",
    "TableCell",
    "TableRow",
    "ThematicBreak",
    # Inline nodes
    "Inline",
    "CodeSpan",
    "Emphasis",
    "FootnoteRef",
    "HtmlInline",
    "Image",
    "LineBreak",
    "Link",
    "Math",
    "Role",
    "SoftBreak",
    "Strikethrough",
    "Strong",
    "Text",
    # Directive extensibility
    "Directive",
    "DirectiveRegistry",
    "DirectiveRegistryBuilder",
    "create_default_registry",
    "create_registry_with_defaults",
    "directive",
    # Roles
    "RoleHandler",
    "RoleRegistry",
    "RoleRegistryBuilder",
    "create_default_role_registry",
    # Parser components
    "Lexer",
    "Parser",
    # Renderer
    "HtmlRenderer",
    "LlmRenderer",
    "ASTRenderer",
    "render_llm",
    # Text extraction
    "extract_text",
    # Linting
    "lint",
    "Diagnostic",
    "LintRule",
    "Severity",
    # Sanitization
    "sanitize",
    "Policy",
    # Visitor + Transform
    "BaseVisitor",
    "transform",
    # Differ
    "ASTChange",
    "diff_documents",
    # Excerpt
    "extract_excerpt",
    "extract_meta_description",
    # Frontmatter
    "parse_frontmatter",
    "extract_body",
    # Incremental
    "parse_incremental",
    # Context mapping
    "CONTENT_CONTEXT_MAP",
    "context_paths_for",
    # Profiling
    "ParseAccumulator",
    "profiled_parse",
    "get_parse_accumulator",
    # Serialization
    "to_dict",
    "from_dict",
    "to_json",
    "from_json",
    # Configuration (ContextVar-based)
    "ParseConfig",
    "get_parse_config",
    "set_parse_config",
    "reset_parse_config",
    "parse_config_context",
    # Location
    "SourceLocation",
    # Tokens
    "Token",
    "TokenType",
    # High-level
    "Markdown",
    "Preview",
]
