"""Directive registry for handler lookup and registration.

The registry maps directive names to their handlers, enabling
extensibility and custom directive support.

Thread Safety:
DirectiveRegistry is immutable after creation. Safe to share.
Use DirectiveRegistryBuilder for mutable construction.

Example:
    >>> builder = DirectiveRegistryBuilder()
    >>> builder.register(NoteDirective())
    >>> builder.register(WarningDirective())
    >>> registry = builder.build()
    >>> handler = registry.get("note")
"""

import threading
from collections.abc import Mapping
from types import MappingProxyType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from patitas.directives.protocol import DirectiveHandler


class DirectiveRegistry:
    """Immutable registry of directive handlers.

    Maps directive names to their handlers for lookup during parsing
    and rendering.

    Thread Safety:
        Truly immutable after creation (uses MappingProxyType).
        Safe to share across threads.
    """

    __slots__ = ("_by_name", "_by_token_type", "_compact_groups", "_handlers")

    _handlers: tuple[DirectiveHandler, ...]
    _by_name: Mapping[str, DirectiveHandler]
    _by_token_type: Mapping[str, DirectiveHandler]

    def __init__(
        self,
        handlers: tuple[DirectiveHandler, ...],
        by_name: dict[str, DirectiveHandler],
        by_token_type: dict[str, DirectiveHandler],
        *,
        compact_groups: frozenset[str] = frozenset(),
    ) -> None:
        """Initialize registry with pre-built mappings.

        Use DirectiveRegistryBuilder to create instances.
        """
        self._handlers = handlers
        self._compact_groups = frozenset(compact_groups)
        # Wrap in MappingProxyType for true immutability
        self._by_name = MappingProxyType(by_name)
        self._by_token_type = MappingProxyType(by_token_type)

    @property
    def compact_groups(self) -> frozenset[str]:
        """Groups that opt into compact syntax with native child handlers."""
        return self._compact_groups

    def get(self, name: str) -> DirectiveHandler | None:
        """Get handler for directive name.

        Args:
            name: Directive name (e.g., "note", "warning")

        Returns:
            Handler if registered, None otherwise
        """
        return self._by_name.get(name)

    def get_by_token_type(self, token_type: str) -> DirectiveHandler | None:
        """Get handler by token type.

        Args:
            token_type: Token type identifier (e.g., "admonition")

        Returns:
            Handler if registered, None otherwise
        """
        return self._by_token_type.get(token_type)

    def has(self, name: str) -> bool:
        """Check if directive name is registered."""
        return name in self._by_name

    @property
    def names(self) -> frozenset[str]:
        """Get all registered directive names."""
        return frozenset(self._by_name.keys())

    @property
    def handlers(self) -> tuple[DirectiveHandler, ...]:
        """Get all registered handlers."""
        return self._handlers

    def __contains__(self, name: str) -> bool:
        """Support 'name in registry' syntax."""
        return self.has(name)

    def __len__(self) -> int:
        """Number of registered directive names."""
        return len(self._by_name)


class DirectiveRegistryBuilder:
    """Mutable builder for DirectiveRegistry.

    Use this to register handlers, then call build() to create
    an immutable registry.

    Example:
        >>> builder = DirectiveRegistryBuilder()
        >>> builder.register(NoteDirective())
        >>> builder.register(WarningDirective())
        >>> registry = builder.build()
    """

    __slots__ = ("_by_name", "_by_token_type", "_handlers")

    def __init__(self) -> None:
        """Initialize empty builder."""
        self._handlers: list[DirectiveHandler] = []
        self._by_name: dict[str, DirectiveHandler] = {}
        self._by_token_type: dict[str, DirectiveHandler] = {}

    def register(self, handler: DirectiveHandler) -> DirectiveRegistryBuilder:
        """Register a directive handler.

        Args:
            handler: Handler implementing DirectiveHandler protocol

        Returns:
            Self for chaining

        Raises:
            ValueError: If handler name conflicts with existing registration
        """
        # Validate handler has required attributes
        if not hasattr(handler, "names"):
            msg = f"Handler {type(handler).__name__} missing 'names' attribute"
            raise TypeError(msg)

        if not hasattr(handler, "token_type"):
            msg = f"Handler {type(handler).__name__} missing 'token_type' attribute"
            raise TypeError(msg)

        # Register by all names
        for name in handler.names:
            if name in self._by_name:
                existing = self._by_name[name]
                msg = f"Directive '{name}' already registered by {type(existing).__name__}"
                raise ValueError(msg)
            self._by_name[name] = handler

        # Register by token type
        token_type = handler.token_type
        if token_type not in self._by_token_type:
            self._by_token_type[token_type] = handler

        self._handlers.append(handler)
        return self

    def register_all(self, handlers: list[DirectiveHandler]) -> DirectiveRegistryBuilder:
        """Register multiple handlers.

        Args:
            handlers: List of handlers to register

        Returns:
            Self for chaining
        """
        for handler in handlers:
            self.register(handler)
        return self

    def build(self, *, compact_groups: tuple[str, ...] = ()) -> DirectiveRegistry:
        """Build immutable registry from registered handlers.

        Pass group names to opt in to linked cards and heading-based steps or tabs.
        Each child must accept parsed blocks and the corresponding directive options.
        Invalid compact input raises DirectiveContractError before parent validation.
        """
        required = {"cards": "card", "steps": "step", "tabs": "tab-item", "tab-set": "tab-item"}
        for name in compact_groups:
            if name not in required:
                raise ValueError(f"Unsupported compact group {name!r}")
            for key in (name, required[name]):
                handler = self._by_name.get(key)
                if handler is None or getattr(handler, "preserves_raw_content", False):
                    raise ValueError(f"Compact {name!r} requires a parsed {key!r} handler")
        return DirectiveRegistry(
            compact_groups=frozenset(compact_groups),
            handlers=tuple(self._handlers),
            by_name=dict(self._by_name),
            by_token_type=dict(self._by_token_type),
        )

    def __len__(self) -> int:
        """Number of registered handlers."""
        return len(self._handlers)


def _build_default_registry() -> DirectiveRegistry:
    """Build the default registry (internal, not cached)."""
    from patitas.directives.builtins.admonition import AdmonitionDirective
    from patitas.directives.builtins.container import ContainerDirective
    from patitas.directives.builtins.dropdown import DropdownDirective
    from patitas.directives.builtins.tabs import TabItemDirective, TabSetDirective

    builder = DirectiveRegistryBuilder()

    # Core directives
    builder.register(AdmonitionDirective())
    builder.register(ContainerDirective())
    builder.register(DropdownDirective())

    # Tabs
    builder.register(TabSetDirective())
    builder.register(TabItemDirective())

    return builder.build()


# Cached singleton — thread-safe since DirectiveRegistry is immutable
_DEFAULT_REGISTRY: DirectiveRegistry | None = None
_REGISTRY_LOCK = threading.Lock()


def create_default_registry() -> DirectiveRegistry:
    """Get the default directive registry (cached singleton).

    Returns:
        Registry with portable directives:
        - Admonitions: note, warning, tip, danger, etc.
        - Tabs: tab-set, tab-item
        - Dropdown: collapsible content
        - Container: generic wrapper

    Thread Safety:
        Returns a cached immutable registry. Safe for concurrent access.
        Uses lock-protected initialization to prevent import deadlocks
        in free-threaded Python (3.14t+).

    Note:
        Bengal-specific directives (cards, code-tabs, navigation, etc.)
        are registered separately via patitas[bengal].
    """
    global _DEFAULT_REGISTRY
    # Fast path: already initialized
    if _DEFAULT_REGISTRY is not None:
        return _DEFAULT_REGISTRY
    # Slow path: acquire lock to initialize
    # This prevents import deadlocks when multiple threads try to
    # create Markdown instances concurrently in free-threaded Python
    with _REGISTRY_LOCK:
        # Double-check after acquiring lock
        if _DEFAULT_REGISTRY is None:
            _DEFAULT_REGISTRY = _build_default_registry()
        return _DEFAULT_REGISTRY


def create_registry_with_defaults() -> DirectiveRegistryBuilder:
    """Create a builder pre-populated with default directives.

    Use this to extend the default set with custom directives:

        >>> builder = create_registry_with_defaults()
        >>> builder.register(MyCustomDirective())
        >>> registry = builder.build()

    Returns:
        DirectiveRegistryBuilder with defaults already registered
    """
    from patitas.directives.builtins.admonition import AdmonitionDirective
    from patitas.directives.builtins.container import ContainerDirective
    from patitas.directives.builtins.dropdown import DropdownDirective
    from patitas.directives.builtins.tabs import TabItemDirective, TabSetDirective

    builder = DirectiveRegistryBuilder()

    # Core directives
    builder.register(AdmonitionDirective())
    builder.register(ContainerDirective())
    builder.register(DropdownDirective())

    # Tabs
    builder.register(TabSetDirective())
    builder.register(TabItemDirective())

    return builder


def _registry_for_profile(profile: str | None) -> DirectiveRegistry:
    return _documentation_registry() if profile == "patitas" else create_default_registry()


_DOC_REGISTRY: DirectiveRegistry | None = None


def _documentation_registry() -> DirectiveRegistry:
    """Extend only the opt-in registry, leaving existing consumers and overrides alone."""
    global _DOC_REGISTRY
    if _DOC_REGISTRY is not None:
        return _DOC_REGISTRY
    from patitas.directives.builtins.cards import Card, Cards
    from patitas.directives.builtins.grouping import CodeTabs, Step, Steps

    with _REGISTRY_LOCK:
        if _DOC_REGISTRY is None:
            builder = create_registry_with_defaults()
            builder.register_all([Card(), Cards(), Steps(), Step(), CodeTabs()])
            _DOC_REGISTRY = builder.build()
        return _DOC_REGISTRY
