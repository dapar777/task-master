"""Základ panelů a příkazů herních režimů.

Každý režim má `GameController`: staví panel pod hlavičkou okna, dodává svoje
příkazy a dělá změny úkolů. Hlavní okno o jednotlivých hrách neví nic, mluví
jen s `GameHost` (`gameui/__init__.py`).
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QSizePolicy, QToolButton, QWidget

from ..games import GameMode


class ElideLabel(QLabel):
    """Jednořádkový popisek, který se zkrátí třemi tečkami (nezamyká šířku okna)."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(parent)
        self._full = ""
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.set_full(text)

    def set_full(self, text: str) -> None:
        self._full = text
        self._elide()

    def full(self) -> str:
        return self._full

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._elide()

    def _elide(self) -> None:
        short = self.fontMetrics().elidedText(self._full, Qt.TextElideMode.ElideRight,
                                              max(0, self.width()))
        if short != self.text():
            self.setText(short)
        self.setToolTip(self._full if short != self._full else "")


def link_button(text: str) -> QToolButton:
    b = QToolButton()
    b.setText(text)
    b.setProperty("link", "true")
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


class GameController:
    """Panel a příkazy jednoho režimu. Metody se volají, jen když je zapnutý."""

    mode: GameMode
    COMMANDS: dict[str, str] = {}          # id příkazu (shortcuts.COMMAND_DEFS) -> metoda
    TREE_COMMANDS: tuple[str, ...] = ()    # z toho v kontextové nabídce úkolu
    ICONS: dict[str, str] = {}

    def __init__(self, win, host):
        self.win = win
        self.host = host
        self._panel: QWidget | None = None

    # ----- co dodává režim -----
    def build_panel(self) -> QWidget:
        raise NotImplementedError

    def refresh(self) -> None:
        """Promítne stav hry a strom do panelu."""

    def tick(self) -> None:
        """Volá se každou sekundu, když je režim zapnutý."""

    def on_event(self, event, startup: bool) -> None:
        """Událost ze `settle`; `startup` = prostor se teprve otevírá."""

    def done_note(self, nodes) -> str:
        """Hláška k právě dokončovaným úkolům ("" = žádná)."""
        return ""

    # ----- pomůcky -----
    @property
    def panel(self) -> QWidget:
        if self._panel is None:
            self._panel = self.build_panel()
            self.host.add_panel(self._panel)
        return self._panel

    @property
    def state(self):
        return self.host.store.state

    def save(self, state) -> None:
        self.host.store.save(state)

    def say(self, text: str, ms: int = 4000) -> None:
        self.win.status.showMessage(text, ms)

    def node_or_current(self, task_id: str = ""):
        """Úkol podle id, bez něj ten vybraný (a rada, když žádný není)."""
        node = self.win.workspace.node_by_id(task_id) if task_id else self.win._current_node
        if node is None:
            self.say("Nejprve vyber úkol", 3000)
        return node

    def create_subtasks(self, node, titles: list[str]) -> list:
        """Obyčejné podúkoly s děděním po rodiči; jdou vrátit jedním Ctrl+Z."""
        self.win.detail.commit()
        inherited = self.win._inherit_defaults(node)
        out = []
        for title in titles:
            child = self.win.workspace.create_child_of(node, title)
            for key in ("priority", "category", "flag"):
                if key in inherited:
                    child.meta[f"_{key}"] = inherited[key]
            child.save_meta()
            out.append(child)
        self.win.undo.push_created([c.task_id for c in out])
        return out

    def chosen(self):
        """Úkol, který si uživatel vybral (None = žádný, nebo ho vybrala změna filtru)."""
        return None if self.win._current_auto else self.win._current_node

    def shown(self) -> list:
        """Úkoly odshora tak, jak jsou vidět v aktuálním zobrazení."""
        return self.win._shown_nodes()

    def focus(self, node) -> None:
        """Vybere úkol v zobrazení (a tím i na kartě)."""
        self.win._focus_task(node)

    def finish(self, nodes: list) -> None:
        self.win._apply_status_to(nodes, "done", confirm=False)

    def repopulate(self) -> None:
        """Přestaví pohled a zachová výběr."""
        self.win._populate()
        if self.win._current_node is not None:
            self.win._select_in_view(self.win._current_node)
