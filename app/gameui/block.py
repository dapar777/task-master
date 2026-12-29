"""Panel režimu „Špalek“ (nad stromem i kartami) a jeho dialogy.

Panel jen kreslí `BlockView` a posílá signály; pravidla jsou v `app/games/block.py`,
změny úkolů dělá `BlockController`.
"""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .. import theme
from ..games import block as game
from ..widgets import PrimaryButton
from .base import ElideLabel, GameController, link_button


class BlockScene(QWidget):
    """Kresba: špalek (se sekerou, nebo s poleny nedokončených kroků) a hranice.

    Hotové kroky rozdělaného úkolu leží u hranice jen čárkovaně – započítají se,
    až bude hotový celý úkol.
    """

    WIDTH, HEIGHT = 300, 104       # px bez zoomu
    PER_ROW, MAX_LOGS = 7, 21

    def __init__(self, parent=None):
        super().__init__(parent)
        self._view = game.BlockView(0)
        self.retheme()

    def retheme(self) -> None:
        self.setFixedSize(theme.px(self.WIDTH), theme.px(self.HEIGHT))
        self.update()

    def set_view(self, view: game.BlockView) -> None:
        self._view = view
        self.setAccessibleName(
            f"{game.stock_text(view.stock)}, "
            + (f"na špalku {game.steps_text(view.pieces)}" if view.busy else "špalek je prázdný"))
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        w = theme.wood()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(theme.zoom(), theme.zoom())  # dál se kreslí v pixelech bez zoomu
        base = self.HEIGHT - 2
        bark, face = QColor(w.bark), QColor(w.face)

        # zem a špalek
        p.setPen(QPen(bark, 2))
        p.drawLine(QPointF(0, base), QPointF(self.WIDTH, base))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(bark)
        p.drawRect(QRectF(4, base - 32, 112, 32))
        p.setPen(QPen(bark, 2))
        p.setBrush(face)
        p.drawEllipse(QRectF(5, base - 41, 110, 18))

        if self._view.busy:
            self._paint_pieces(p, w, base - 32)
        else:
            self._paint_axe(p, w, base - 32)
        self._paint_pile(p, w, base - 1)
        p.end()

    def _paint_pieces(self, p: QPainter, w, bottom: float) -> None:
        total, left = max(1, self._view.total), self._view.pieces
        gap, room, height = 3.0, 76.0, 58.0
        width = max(5.0, min(40.0, (room - (total - 1) * gap) / total))
        x = 22.0
        for _ in range(left):
            if x + width > 22.0 + room + 1:
                break
            p.setPen(QPen(QColor(w.bark), 1.6))
            p.setBrush(QColor(w.body))
            p.drawRoundedRect(QRectF(x, bottom - height, width, height), 2, 2)
            p.setBrush(QColor(w.face))
            p.drawRoundedRect(QRectF(x, bottom - height, width, 8), 2, 2)
            x += width + gap

    def _paint_axe(self, p: QPainter, w, top: float) -> None:
        p.setPen(QPen(QColor(w.body), 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(62, top - 14), QPointF(106, top - 58))
        p.setPen(QPen(QColor(w.edge), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                      Qt.PenJoinStyle.RoundJoin))
        p.setBrush(QColor(w.steel))
        p.drawPolygon(QPolygonF([QPointF(56, top - 26), QPointF(74, top - 8), QPointF(60, top + 2),
                                 QPointF(44, top + 1), QPointF(45, top - 14)]))

    def _paint_pile(self, p: QPainter, w, bottom: float) -> None:
        d, gap, x0 = 22.0, 2.0, 132.0
        solid = min(self._view.stock, self.MAX_LOGS)
        dashed = min(self._view.pending, self.MAX_LOGS + self.PER_ROW - solid)
        for i in range(solid + dashed):
            row, col = divmod(i, self.PER_ROW)
            r = QRectF(x0 + col * (d + gap) + 1.5, bottom - (row + 1) * (d + gap) + gap, d - 3, d - 3)
            if i < solid:
                p.setPen(QPen(QColor(w.bark), 2.6))
                p.setBrush(QColor(w.face))
                p.drawEllipse(r)
                p.setPen(QPen(QColor(w.ring), 1.3))
                p.drawEllipse(r.center(), 3.6, 3.6)
            else:
                p.setPen(QPen(QColor(theme.current().accent), 1.8, Qt.PenStyle.DashLine))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(r)


class BlockPanel(QFrame):
    """Špalek: co se právě dělá, kroky k odškrtnutí a zásoba polínek."""

    putRequested = Signal(str)          # _id úkolu ("" = právě vybraný)
    stepToggled = Signal(str, bool)     # _id kroku nebo úkolu, nový stav
    splitRequested = Signal(str)        # _id kroku nebo úkolu
    returnRequested = Signal()

    NARROW_BELOW = 640  # px bez zoomu: užší panel je bez kresby

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("gamePanel")
        self._view: game.BlockView | None = None
        self._layout = QHBoxLayout(self)

        self.scene = BlockScene()
        self.stock_label = QLabel("")
        self.stock_label.setObjectName("gameStock")
        self.pending_label = QLabel("")
        self.pending_label.setObjectName("hint")
        stock_row = QHBoxLayout()
        stock_row.setContentsMargins(0, 0, 0, 0)
        stock_row.addStretch(1)
        stock_row.addWidget(self.stock_label)
        stock_row.addWidget(self.pending_label)
        self.scene_box = QWidget()
        sl = QVBoxLayout(self.scene_box)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.addWidget(self.scene)
        sl.addLayout(stock_row)
        sl.addStretch(1)
        self._scene_layout = sl
        self._layout.addWidget(self.scene_box)

        right = QVBoxLayout()
        self._right = right
        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        self.title = ElideLabel()
        head.addWidget(self.title, 1)
        self.narrow_stock = QLabel("")
        self.narrow_stock.setObjectName("gameStock")
        head.addWidget(self.narrow_stock)
        self.back_btn = QPushButton("Vrátit nedokončený")
        self.back_btn.setProperty("quiet", "true")
        self.back_btn.clicked.connect(self.returnRequested)
        head.addWidget(self.back_btn)
        right.addLayout(head)
        self.body = QWidget()
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        right.addWidget(self.body)
        right.addStretch(1)
        self._layout.addLayout(right, 1)
        self.checks: dict[str, QCheckBox] = {}   # _id -> zaškrtávátko (i pro testy)
        self.retheme()

    # ----- vzhled -----
    def retheme(self) -> None:
        px = theme.px
        self._layout.setContentsMargins(px(16), px(10), px(16), px(10))
        self._layout.setSpacing(px(20))
        self._scene_layout.setSpacing(px(4))
        self._right.setSpacing(px(4))
        self.body_layout.setSpacing(px(2))
        self.title.setFont(theme.title_font(13))
        self._apply_width()
        if self._view is not None:
            view, self._view = self._view, None
            self.set_view(view)

    def _apply_width(self) -> None:
        narrow = self.width() < theme.px(self.NARROW_BELOW)
        self.scene_box.setVisible(not narrow)
        self.narrow_stock.setVisible(narrow)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        # kresba (při dost širokém okně) nesmí oknu diktovat minimální šířku
        return QSize(theme.px(200), super().minimumSizeHint().height())

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._apply_width()

    # ----- obsah -----
    def set_view(self, view: game.BlockView) -> None:
        if view == self._view:
            return
        self._view = view
        self.scene.set_view(view)
        self.stock_label.setText(game.stock_text(view.stock))
        self.narrow_stock.setText(game.stock_text(view.stock))
        self.pending_label.setText(f"+{view.pending} po dokončení" if view.pending else "")
        self.pending_label.setVisible(bool(view.pending))
        self.back_btn.setVisible(view.busy)
        self.title.set_full(view.title if view.busy else "Špalek je prázdný")
        self._clear_body()
        if view.busy:
            self._fill_steps(view)
        else:
            self._fill_empty(view)

    def _clear_body(self) -> None:
        self.checks = {}
        while self.body_layout.count():
            w = self.body_layout.takeAt(0).widget()
            if w is not None:
                w.hide()
                w.deleteLater()

    def _fill_empty(self, view: game.BlockView) -> None:
        if view.hint_id:
            text = f"Nejdéle čeká: {view.hint_title}"
        else:
            text = "Není tu nic, na čem by se dalo pracovat."
        hint = ElideLabel(text, self.body)
        hint.setObjectName("hint")
        self.body_layout.addWidget(hint)
        row = QWidget(self.body)
        rl = QHBoxLayout(row)
        rl.setContentsMargins(0, theme.px(4), 0, 0)
        if view.hint_id:
            put = PrimaryButton("Dát ho na špalek", parent=row)
            put.clicked.connect(lambda _=False, i=view.hint_id: self.putRequested.emit(i))
            rl.addWidget(put)
        pick = QPushButton("Dát vybraný úkol", row)
        pick.clicked.connect(lambda _=False: self.putRequested.emit(""))
        rl.addWidget(pick)
        rl.addStretch(1)
        self.body_layout.addWidget(row)

    def _fill_steps(self, view: game.BlockView) -> None:
        if view.before:
            self._note(f"Hotovo předtím: {game.steps_text(view.before)}")
        for s in view.rows:
            row = QWidget(self.body)
            rl = QHBoxLayout(row)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(theme.px(8))
            check = QCheckBox(row)
            check.setChecked(s.done)
            check.setAccessibleName(s.title)
            # clicked, ne toggled: reaguje jen na uživatele, ne na setChecked výše
            check.clicked.connect(lambda on, i=s.task_id: self.stepToggled.emit(i, bool(on)))
            self.checks[s.task_id] = check
            rl.addWidget(check)
            label = ElideLabel(s.title, row)
            f = theme.ui_font(10)
            f.setBold(s.now)
            f.setStrikeOut(s.done)
            label.setFont(f)
            if s.done:
                label.setObjectName("hint")
            rl.addWidget(label, 1)
            if s.now and not (s.whole and view.pending):
                split = link_button("Rozštípnout")
                split.setToolTip("Krok je moc velký: rozdělit ho na menší")
                split.clicked.connect(lambda _=False, i=s.task_id: self.splitRequested.emit(i))
                rl.addWidget(split)
            self.body_layout.addWidget(row)
        if view.after:
            self._note(f"A potom ještě {game.steps_text(view.after)}")

    def _note(self, text: str) -> None:
        lbl = ElideLabel(text, self.body)
        lbl.setObjectName("hint")
        self.body_layout.addWidget(lbl)


# ----------------------------------------------------------------------------
# Dialogy
# ----------------------------------------------------------------------------
class SplitDialog(QDialog):
    """Naštípat úkol: 2 až 5 kroků, z každého bude podúkol."""

    HINTS = ("Třeba: najít, napsat, zavolat", "Co přijde potom?", "A dál?",
             "Ještě něco?", "Poslední krok")

    def __init__(self, title: str, why: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Naštípat na kroky")
        self.setMinimumWidth(theme.px(440))
        lay = QVBoxLayout(self)
        lay.setSpacing(theme.px(8))
        name = QLabel(title)
        name.setTextFormat(Qt.TextFormat.PlainText)
        name.setFont(theme.title_font(13))
        name.setWordWrap(True)
        lay.addWidget(name)
        hint = QLabel((why + " " if why else "")
                      + f"Každý krok do {game.STEP_MINUTES} minut a tak, aby bylo jasné, kdy je hotový.")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        lay.addWidget(hint)
        self.edits: list[QLineEdit] = []
        for i, text in enumerate(self.HINTS[:game.MAX_STEPS]):
            e = QLineEdit()
            e.setPlaceholderText(text)
            e.setAccessibleName(f"{i + 1}. krok")
            e.textChanged.connect(self._sync)
            self.edits.append(e)
            lay.addWidget(e)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.ok = self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Zrušit")
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        lay.addWidget(self.buttons)
        self._sync()
        self.edits[0].setFocus()

    def titles(self) -> list[str]:
        return [t for t in (e.text().strip() for e in self.edits) if t]

    def _sync(self) -> None:
        n = len(self.titles())
        ready = n >= game.MIN_STEPS
        self.ok.setEnabled(ready)
        self.ok.setText(f"Naštípat na {game.steps_text(n)}" if ready
                        else f"Napiš aspoň {game.MIN_STEPS} kroky")

    @staticmethod
    def get(parent, title: str, why: str = "") -> list[str] | None:
        dlg = SplitDialog(title, why, parent)
        return dlg.titles() if dlg.exec() == QDialog.DialogCode.Accepted else None


def ask_size(parent, title: str) -> str | None:
    """„Zvládneš to do 15 minut?“ -> "whole" / "split" / None (zrušeno)."""
    box = QMessageBox(parent)
    box.setWindowTitle("Dát na špalek")
    box.setIcon(QMessageBox.Icon.Question)
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText(f"Zvládneš to do {game.STEP_MINUTES} minut?")
    box.setInformativeText(title)
    split = box.addButton("Ne, naštípat", QMessageBox.ButtonRole.AcceptRole)
    whole = box.addButton("Ano, jdu na to", QMessageBox.ButtonRole.YesRole)
    box.addButton("Zrušit", QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(split)
    box.exec()
    clicked = box.clickedButton()
    return "split" if clicked is split else "whole" if clicked is whole else None


def confirm_return(parent, title: str, remaining: int, stock: int) -> bool:
    """Vrácení nedokončeného úkolu ze špalku."""
    box = QMessageBox(parent)
    box.setWindowTitle("Vrátit nedokončený?")
    box.setIcon(QMessageBox.Icon.Question)
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText(title)
    text = ""
    if remaining:
        text = (f"{game.remaining_text(remaining)}. Hotové kroky zůstanou odškrtnuté, "
                "ale počítat se začnou, až úkol dokončíš.")
    box.setInformativeText(text)
    keep = box.addButton("Dodělám ho", QMessageBox.ButtonRole.RejectRole)
    back = box.addButton("Vrátit za jedno polínko" if stock else "Vrátit",
                         QMessageBox.ButtonRole.AcceptRole)
    box.setDefaultButton(keep)
    box.exec()
    return box.clickedButton() is back


# ----------------------------------------------------------------------------
# Příkazy
# ----------------------------------------------------------------------------
class BlockController(GameController):
    mode = game.MODE
    COMMANDS = {"game.put": "put", "game.split": "split", "game.back": "give_back"}
    TREE_COMMANDS = ("game.put",)
    ICONS = {"game.put": "axe", "game.split": "scissors", "game.back": "reply"}

    def build_panel(self) -> BlockPanel:
        panel = BlockPanel()
        panel.putRequested.connect(self.put)
        panel.stepToggled.connect(self.step)
        panel.splitRequested.connect(self.split)
        panel.returnRequested.connect(self.give_back)
        return panel

    def refresh(self) -> None:
        ws = self.win.workspace
        self.panel.set_view(game.build_view(self.state, ws.roots, ws.node_by_id, datetime.now()))

    def on_event(self, event, startup: bool) -> None:
        stock = self.state.stock_on(datetime.now().date())
        self.say(game.finished_text(event.logs, stock), 6000)

    def done_note(self, nodes) -> str:
        """Dokončuje se něco, co není na špalku ani jeho krok?"""
        task = self.win.workspace.node_by_id(self.state.current)
        off = all(n is not task and not (task is not None and task.is_ancestor_of(n)) for n in nodes)
        return "Hotovo mimo špalek, polínka se za to nepočítají" if off else ""

    def task(self):
        """Úkol na špalku (None = prázdný nebo zmizelý úkol)."""
        node = self.win.workspace.node_by_id(self.state.current)
        return node if node is not None and node.meta.get("_status") != "done" else None

    def put(self, task_id: str = "") -> None:
        """Dá úkol na špalek; velký nebo dlouho ležící se nejdřív naštípe."""
        node = self.node_or_current(task_id)
        if node is None:
            return
        busy = self.task()
        if busy is not None:
            self.say(f"Na špalku už je „{busy.title}“. Nejdřív ho dokonči, nebo vrať", 5000)
            return
        now = datetime.now()
        how = game.how_to_put(node, now)
        if how == game.PUT_DONE:
            self.say("Úkol už je hotový", 3000)
            return
        if how == game.PUT_TOO_BIG:
            self.say(f"„{node.title}“ je na špalek moc velký (nedokončených kroků: "
                     f"{len(game.open_steps(node))}). Vyber některý z podúkolů", 6000)
            return
        if how == game.PUT_ASK:
            size = ask_size(self.win, node.title)
            if size is None:
                return
            how = game.PUT_SPLIT if size == "split" else game.PUT_READY
            why = ""
        else:
            why = f"{game.age_text(node, now)}, takže je nejspíš moc velký."
        if how == game.PUT_SPLIT:
            titles = SplitDialog.get(self.win, node.title, why)
            if not titles:
                return
            self.create_subtasks(node, titles)
        self.save(game.put(self.state, node.task_id))
        self.repopulate()

    def split(self, step_id: str = "") -> None:
        """Rozštípne krok, který se ukázal moc velký (bez id ten právě dělaný)."""
        task = self.task()
        if task is None:
            self.say("Špalek je prázdný", 3000)
            return
        if step_id:
            step = self.win.workspace.node_by_id(step_id)
        else:
            step = next(iter(game.open_steps(task)), None if task.children else task)
        if step is None or step.children or step.meta.get("_status") == "done":
            self.say("Není co štípat, všechny kroky jsou hotové", 3000)
            return
        titles = SplitDialog.get(self.win, step.title, "Tenhle krok je moc velký.")
        if not titles:
            return
        self.create_subtasks(step, titles)
        self.repopulate()

    def step(self, node_id: str, done: bool) -> None:
        """Odškrtnutí kroku na špalku; poslední krok dokončí celý úkol."""
        task = self.task()
        node = self.win.workspace.node_by_id(node_id) if task is not None else None
        if node is None:
            self.refresh()
        elif done:
            self.finish(game.nodes_to_finish(node, task))
        else:
            self.win._apply_status_to(game.opening_chain(node, task), "todo")

    def give_back(self) -> None:
        """Vrátí nedokončený úkol ze špalku (stojí jedno polínko)."""
        task = self.task()
        if task is None:
            self.say("Špalek je prázdný", 3000)
            return
        today = datetime.now().date()
        if not confirm_return(self.win, task.title, len(game.open_steps(task)), self.state.stock_on(today)):
            return
        self.save(game.given_back(self.state, today))
        self.refresh()
