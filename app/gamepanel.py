"""Panel herního módu „Špalek“ (nad stromem i kartami) a jeho dialogy.

Panel jen kreslí `game.GameView` a posílá signály; pravidla jsou v `app/game.py`,
změny úkolů dělá `MainWindow`.
"""

from __future__ import annotations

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
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import game, theme
from .widgets import PrimaryButton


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


class GameScene(QWidget):
    """Kresba: špalek (se sekerou, nebo s poleny nedokončených kroků) a hranice.

    Hotové kroky rozdělaného úkolu leží u hranice jen čárkovaně – započítají se,
    až bude hotový celý úkol.
    """

    WIDTH, HEIGHT = 300, 104       # px bez zoomu
    PER_ROW, MAX_LOGS = 7, 21

    def __init__(self, parent=None):
        super().__init__(parent)
        self._view = game.GameView(0)
        self.retheme()

    def retheme(self) -> None:
        self.setFixedSize(theme.px(self.WIDTH), theme.px(self.HEIGHT))
        self.update()

    def set_view(self, view: game.GameView) -> None:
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


def _link(text: str) -> QToolButton:
    b = QToolButton()
    b.setText(text)
    b.setProperty("link", "true")
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


class GamePanel(QFrame):
    """Špalek: co se právě dělá, kroky k odškrtnutí a zásoba polínek."""

    putRequested = Signal(str)          # _id úkolu ("" = právě vybraný)
    stepToggled = Signal(str, bool)     # _id kroku nebo úkolu, nový stav
    splitRequested = Signal(str)        # _id kroku nebo úkolu
    returnRequested = Signal()

    NARROW_BELOW = 640  # px bez zoomu: užší panel je bez kresby

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("gamePanel")
        self._view: game.GameView | None = None
        self._layout = QHBoxLayout(self)

        self.scene = GameScene()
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
    def set_view(self, view: game.GameView) -> None:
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

    def _fill_empty(self, view: game.GameView) -> None:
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

    def _fill_steps(self, view: game.GameView) -> None:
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
                split = _link("Rozštípnout")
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
