"""Herní režimy v okně: `GameHost` je jediné, co o hrách ví `MainWindow`.

Nový režim = pravidla v `app/games` a `GameController` zapsaný v `CONTROLLERS`.
Nabídka Zobrazení › Hra, paleta, nastavení i kontextové nabídky ho pak ukážou samy.
"""

from __future__ import annotations

from datetime import date, datetime

from PySide6.QtCore import QSize, QTimer
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QMenu, QVBoxLayout, QWidget

from .. import games
from .ants import AntsController
from .base import GameController
from .block import BlockController

CONTROLLERS: tuple[type[GameController], ...] = (AntsController, BlockController)

OFF_LABEL = "Vypnuto"


class GameHost(QWidget):
    """Místo pod hlavičkou, kde je panel zapnutého režimu (jinak je skryté)."""

    MENU_TITLE = "Hra"
    COMMANDS = tuple(cid for c in CONTROLLERS for cid in c.COMMANDS)
    TREE_COMMANDS = tuple(cid for c in CONTROLLERS for cid in c.TREE_COMMANDS)
    ICONS = {cid: name for c in CONTROLLERS for cid, name in c.ICONS.items()}

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.store: games.GameStore | None = None
        self.controllers = {c.mode.id: c(win, self) for c in CONTROLLERS}
        self._mode_acts: dict[str, QAction] = {}
        self._day = date.today()
        self._startup = True
        self._later = QTimer(self)
        self._later.setSingleShot(True)
        self._later.setInterval(0)
        self._later.timeout.connect(self.refresh)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.setVisible(False)

    # ----- příkazy a nabídka -----
    def make_actions(self) -> None:
        """Založí příkazy všech režimů; viditelné jsou jen ty zapnutého."""
        for ctl in self.controllers.values():
            for cid, method in ctl.COMMANDS.items():
                run = getattr(ctl, method)
                self.win._make(cid, lambda _c=False, r=run: r()).setAutoRepeat(False)
        self._sync_actions()

    def build_menu(self, menu: QMenu) -> QMenu:
        """Podnabídka s výběrem režimu."""
        sub = menu.addMenu(self.MENU_TITLE)
        group = QActionGroup(sub)
        group.setExclusive(True)
        for mode_id, name in self.choices():
            a = QAction(name, sub)
            a.setCheckable(True)
            a.triggered.connect(lambda _c=False, i=mode_id: self.select(i))
            group.addAction(a)
            sub.addAction(a)
            self._mode_acts[mode_id] = a
        self._sync_actions()
        return sub

    @staticmethod
    def choices() -> list[tuple[str, str]]:
        """(id, název) pro výběr hry; první je vypnuto."""
        return [("", OFF_LABEL)] + [(m.id, m.name) for m in games.MODES]

    def _sync_actions(self) -> None:
        for mode_id, ctl in self.controllers.items():
            for cid in ctl.COMMANDS:
                act = self.win.act.get(cid)
                if act is not None:
                    act.setVisible(mode_id == self.mode_id)
                    act.setEnabled(mode_id == self.mode_id)
        for mode_id, act in self._mode_acts.items():
            act.setChecked(mode_id == self.mode_id)

    # ----- stav -----
    def set_workspace(self, root) -> None:
        self.store = games.GameStore(root)
        self._startup = True

    @property
    def mode_id(self) -> str:
        """Zapnutý režim ("" = vypnuto)."""
        m = self.store.mode if self.store is not None else None
        return m.id if m is not None else ""

    @property
    def active(self) -> GameController | None:
        return self.controllers.get(self.mode_id)

    def select(self, mode_id: str) -> None:
        if self.store is None or mode_id == self.mode_id:
            self._sync_actions()
            return
        self.store.select(mode_id, datetime.now())
        self.settle()
        self.refresh()
        self.win.status.showMessage("Hra: " + dict(self.choices())[mode_id].lower()
                                    if not mode_id else f"Hra: {games.BY_ID[mode_id].name}", 2000)

    def settle(self) -> None:
        """Srovná hru se stromem: započítá dokončené, vrátí odvolané."""
        ctl = self.active
        if ctl is None:
            return
        event = self.store.settle(self.win.workspace, datetime.now())
        if event is not None:
            ctl.on_event(event, self._startup)

    def refresh(self) -> None:
        """Překreslí panel (jen když se něco změnilo) a srovná nabídky."""
        self._day = date.today()
        self._startup = False
        self._sync_actions()
        ctl = self.active
        if ctl is not None:
            ctl.refresh()
        for other in self.controllers.values():
            if other._panel is not None:
                other._panel.setVisible(other is ctl)
        self.setVisible(ctl is not None)

    def refresh_later(self) -> None:
        """Změnil se vybraný úkol nebo to, co je vidět; víc změn = jedno překreslení."""
        if self.active is not None:
            self._later.start()

    def tick(self) -> None:
        """Volá se každou sekundu; přes půlnoc se mění „dnes“."""
        if date.today() != self._day:
            self.refresh()
        elif self.active is not None:
            self.active.tick()

    def done_note(self, nodes) -> str:
        ctl = self.active
        return ctl.done_note(nodes) if ctl is not None else ""

    # ----- panel -----
    def add_panel(self, panel: QWidget) -> None:
        self.layout().addWidget(panel)

    @property
    def panel(self) -> QWidget | None:
        ctl = self.active
        return ctl.panel if ctl is not None else None

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        # panel hry nesmí oknu diktovat minimální šířku
        return QSize(0, super().minimumSizeHint().height())
