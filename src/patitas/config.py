"""ContextVar-based parse configuration for Patitas.

Provides thread-local configuration using Python's ContextVars (PEP 567).
Config is set once per Markdown instance, read by all parsers in the context.

Thread Safety:
    ContextVars are thread-local by design. Each thread has independent storage,
    so no locks are needed and race conditions are impossible.

Usage:
    # In Markdown class
    md = Markdown(plugins=["table", "math"])
    html = md("# Hello")  # Sets config internally via ContextVar

    # Direct parser usage (advanced)
    from patitas.config import set_parse_config, reset_parse_config, ParseConfig

    set_parse_config(ParseConfig(tables_enabled=True))
    try:
        parser = Parser(source)
        result = parser.parse()
    finally:
        reset_parse_config()

    # Or use the context manager
    with parse_config_context(ParseConfig(tables_enabled=True)):
        parser = Parser(source)
        result = parser.parse()

"""

from collections.abc import Callable, Generator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from patitas.directives.registry import DirectiveRegistry


def _validate_profile(profile: str | None, **options: object) -> None:
    if profile not in (None, "commonmark", "patitas"):
        raise ValueError(f"Unknown profile {profile!r}. Choose 'commonmark' or 'patitas'.")
    if profile == "commonmark":
        for name, value in options.items():
            if value:
                raise ValueError(f"{name} is incompatible with profile='commonmark'")


@dataclass(frozen=True, slots=True)
class _ParseSettings:
    """Non-executable edit provenance. Never retain registries or callbacks on an AST."""

    profile: str | None
    plugins: tuple[str, ...]
    max_nesting_depth: int
    custom_registry: bool


@dataclass(frozen=True, slots=True)
class ParseConfig:
    """Immutable parse configuration.

    Set once per Markdown instance, read by all parsers in the context.
    Frozen dataclass ensures thread-safety (immutable after creation).

    Note: source_file is intentionally excluded—it's per-call state,
    not configuration. It remains on the Parser instance.

    Attributes:
        profile: None for compatibility, "commonmark" or "patitas" for explicit syntax
        tables_enabled: Enable GFM table parsing
        strikethrough_enabled: Enable ~~strikethrough~~ syntax
        task_lists_enabled: Enable - [ ] task list items
        footnotes_enabled: Enable `[^ref]` footnote references
        math_enabled: Enable $inline$ and $$block$$ math
        autolinks_enabled: Enable automatic URL linking
        directive_registry: Registry for directive handlers
        strict_contracts: Raise errors on directive contract violations
        text_transformer: Optional callback to transform plain text lines
        max_nesting_depth: Maximum nesting depth, bounding BOTH deep
            block-container nesting (block quotes, lists, directives) AND deep
            inline emphasis/strong nesting. Adversarially deep input of either
            kind raises a catchable ``ParseError`` instead of crashing the
            interpreter with an uncaught ``RecursionError``. Real documents nest
            only a handful of levels; the default (100) is far above any
            legitimate content.

    """

    tables_enabled: bool = False
    strikethrough_enabled: bool = False
    task_lists_enabled: bool = False
    footnotes_enabled: bool = False
    math_enabled: bool = False
    autolinks_enabled: bool = False
    directive_registry: DirectiveRegistry | None = None
    strict_contracts: bool = False
    text_transformer: Callable[[str], str] | None = None
    max_nesting_depth: int = 100
    profile: str | None = None

    def __post_init__(self) -> None:
        if self.profile is not None:
            _validate_profile(
                self.profile,
                directive_registry=self.directive_registry is not None,
                plugins=any(
                    (
                        self.tables_enabled,
                        self.strikethrough_enabled,
                        self.task_lists_enabled,
                        self.footnotes_enabled,
                        self.math_enabled,
                        self.autolinks_enabled,
                    )
                ),
                text_transformer=self.text_transformer is not None,
            )

    @classmethod
    def from_dict(cls, config_dict: dict) -> ParseConfig:
        """Create ParseConfig from dictionary.

        Useful for framework integration where config may come from external
        sources (e.g., Bengal's own ParseConfig, YAML files, etc.).

        Only includes keys that are valid ParseConfig fields; unknown keys
        are silently ignored.

        Args:
            config_dict: Dictionary with config values. Keys should match
                ParseConfig attribute names.

        Returns:
            New ParseConfig instance with values from dict.

        Example:
            >>> config = ParseConfig.from_dict({
            ...     "tables_enabled": True,
            ...     "math_enabled": True,
            ...     "unknown_key": "ignored",
            ... })
            >>> config.tables_enabled
            True

        """
        # Get valid field names from dataclass
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        # Filter to only valid fields
        filtered = {k: v for k, v in config_dict.items() if k in valid_fields}
        return cls(**filtered)


# Module-level default config (reused, never recreated)
_DEFAULT_CONFIG: ParseConfig = ParseConfig()

# Thread-local configuration via ContextVar
_parse_config: ContextVar[ParseConfig] = ContextVar(
    "parse_config",
    default=_DEFAULT_CONFIG,
)


def get_parse_config() -> ParseConfig:
    """Get current parse configuration (thread-local).

    Returns:
        The active ParseConfig for this thread/context.

    Thread Safety:
        ContextVars are thread-local by design. Safe to call from any thread.

    """
    return _parse_config.get()


def set_parse_config(config: ParseConfig) -> None:
    """Set parse configuration for current context.

    Args:
        config: ParseConfig instance to use for this context.

    Thread Safety:
        Only affects the current thread's context. Other threads are unaffected.

    """
    _parse_config.set(config)


def reset_parse_config() -> None:
    """Reset to default configuration.

    Reuses the module-level _DEFAULT_CONFIG singleton, avoiding allocation.

    Thread Safety:
        Only affects the current thread's context. Other threads are unaffected.

    """
    _parse_config.set(_DEFAULT_CONFIG)


@contextmanager
def parse_config_context(config: ParseConfig) -> Generator[None]:
    """Context manager for temporary config changes.

    Useful for tests and isolated parsing operations.

    Args:
        config: ParseConfig to use within the context.

    Yields:
        None

    Example:
        >>> with parse_config_context(ParseConfig(tables_enabled=True)):
        ...     parser = Parser("| a | b |")
        ...     result = parser.parse()
        ...     # tables_enabled is True here
        >>> # Automatically reset to previous config

    Thread Safety:
        Only affects the current thread's context. Properly restores previous
        config even if an exception is raised.

    """
    previous = _parse_config.get()
    _parse_config.set(config)
    try:
        yield
    finally:
        _parse_config.set(previous)


__all__ = [
    "ParseConfig",
    "get_parse_config",
    "parse_config_context",
    "reset_parse_config",
    "set_parse_config",
]
