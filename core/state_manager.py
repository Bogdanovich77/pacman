"""State manager with push-down stack for game state transitions.

GameState is the base class for all game states (title, playing, paused, etc.).
StateManager maintains a stack of states:
  - draw() is called on ALL stacked states (bottom to top) so underlays remain visible.
  - update() and get_event() are called on the TOP state only.
  - A next_state prefixed with '+' triggers a push (overlay); otherwise it replaces.
"""

from __future__ import annotations


class GameState:
    """Base class for all game states.

    Subclasses override startup(), get_event(), update(), and draw().
    Set ``self.done = True`` and ``self.next_state`` to trigger a transition.
    """

    def __init__(self) -> None:
        self.done: bool = False
        self.next_state: str | None = None
        self.persist: dict = {}

    def startup(self, persistent: dict) -> None:
        """Called when this state becomes the active (top) state.

        Args:
            persistent: Shared data dictionary passed between states.
        """
        self.persist = persistent

    def get_event(self, event) -> None:
        """Handle a single pygame event.

        Args:
            event: A ``pygame.event.Event`` instance.
        """

    def update(self, dt: float) -> None:
        """Advance state logic by one fixed time-step.

        Args:
            dt: Fixed delta-time in seconds.
        """

    def draw(self, surface) -> None:
        """Render this state onto *surface*.

        Args:
            surface: A ``pygame.Surface`` to draw on.
        """


class StateManager:
    """Push-down stack of :class:`GameState` instances.

    States are registered by name, then activated via :meth:`set_state` or
    :meth:`push_state`.  The stack allows overlay states (e.g. pause) to be
    drawn on top of the game while freezing the underlying state's logic.
    """

    def __init__(self) -> None:
        self.state_dict: dict[str, GameState] = {}
        self.stack: list[GameState] = []

    def register_state(self, name: str, state: GameState) -> None:
        """Register a state instance under *name*."""
        self.state_dict[name] = state

    def set_state(self, name: str, persistent: dict | None = None) -> None:
        """Clear the stack and activate the state registered as *name*.

        Args:
            name: Key previously passed to :meth:`register_state`.
            persistent: Optional data dict forwarded to the state's
                :meth:`~GameState.startup`.  Defaults to an empty dict.
        """
        if persistent is None:
            persistent = {}
        self.stack.clear()
        state = self.state_dict[name]
        state.done = False
        state.next_state = None
        state.startup(persistent)
        self.stack.append(state)

    def push_state(self, name: str) -> None:
        """Push a new state on top of the stack (overlay).

        The new state receives the current top state's ``persist`` dict via
        its :meth:`~GameState.startup` call.
        """
        persistent = self.stack[-1].persist if self.stack else {}
        state = self.state_dict[name]
        state.done = False
        state.next_state = None
        state.startup(persistent)
        self.stack.append(state)

    def pop_state(self) -> None:
        """Remove the top state from the stack."""
        if self.stack:
            self.stack.pop()

    def get_state(self) -> GameState | None:
        """Return the current (top-of-stack) state, or ``None`` if empty."""
        return self.stack[-1] if self.stack else None

    def update(self, dt: float) -> None:
        """Update the top state and process any transition it requests.

        If the top state sets ``done = True``:
          - If ``next_state`` starts with ``'+'``, the named state is pushed
            as an overlay (e.g. ``'+paused'`` pushes the ``'paused'`` state).
          - Otherwise the current state is popped and, if ``next_state`` is
            set, that state replaces it.  If ``next_state`` is ``None``, the
            previous state on the stack is simply revealed.
        """
        if not self.stack:
            return

        current = self.stack[-1]
        current.update(dt)

        if current.done:
            current.done = False
            next_name = current.next_state
            current.next_state = None

            if next_name and next_name.startswith("+"):
                # Push overlay — e.g. "+paused" → push "paused"
                self.push_state(next_name[1:])
            else:
                # Pop current state
                persist = current.persist
                self.stack.pop()
                if next_name:
                    # Transition to a new state with the outgoing persist data
                    state = self.state_dict[next_name]
                    state.done = False
                    state.next_state = None
                    state.startup(persist)
                    self.stack.append(state)
                # else: previous state on the stack is revealed

    def draw(self, surface) -> None:
        """Draw every state in the stack from bottom to top.

        This ensures underlays (e.g. the game board) remain visible beneath
        overlay states (e.g. a translucent pause screen).
        """
        for state in self.stack:
            state.draw(surface)

    def get_event(self, event) -> None:
        """Route *event* to the top state only."""
        if self.stack:
            self.stack[-1].get_event(event)
