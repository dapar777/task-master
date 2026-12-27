"""Panel režimu „Mravenci“, jeho dialogy a příkazy (pravidla v `app/games/ants.py`)."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from .. import theme
from ..games import ants as game
from ..widgets import PrimaryButton
from . import ants_art as art
from .base import ElideLabel, GameController


class AntScene(QWidget):
    """Řez mraveništěm: sušenka (úkol), mravenci a komůrky.

    Při práci stojí mravenci u sušenky a jeden po druhém odcházejí; jindy jdou
    po zemi s dnešními sousty.
    """

    clicked = Signal()

    SCALE = 0.72            # kresba je navržená pro telefon, tady stačí menší
    WALK_MS = 1200

    def __init__(self, parent=None):
        super().__init__(parent)
        self._view = game.AntsView(0, 0)
        self._shown = self._view      # za chůze ještě starý stav
        self._still: QPixmap | None = None
        self._ants: dict[str, QPixmap] = {}
        self._carrying = False        # kdo právě jde: se soustem, nebo odchází s prázdnou
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Otevřít mraveniště")
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.walk = QVariantAnimation(self)
        self.walk.setStartValue(float(art.ANT_WAIT_X))
        self.walk.setEndValue(float(art.ANT_HOME_X))
        self.walk.setDuration(self.WALK_MS)
        self.walk.valueChanged.connect(lambda _v: self.update())
        self.walk.finished.connect(self._arrived)
        self.retheme()

    def retheme(self) -> None:
        self._k = self.SCALE * theme.zoom()
        self.setFixedSize(round(art.SCENE_W * self._k), round(art.SCENE_H * self._k))
        self._still = None
        self._ants = {}
        self.update()

    def set_view(self, view: game.AntsView, carry: bool = False) -> None:
        """Nový stav; `carry` = přibylo sousto, mravenec ho nejdřív donese."""
        self._view = view
        self.setAccessibleName(f"Mraveniště: {game.nest_text(view.total)}. {game.goal_text(view.total)}. {view.line}")
        animate = (self.isVisible()
                   and self.style().styleHint(QStyle.StyleHint.SH_Widget_Animation_Duration, None, self) > 0)
        walking = self.walk.state() == QVariantAnimation.State.Running
        old = self._shown
        if carry and animate:
            self._go(art.ANT_WAIT_X, carrying=True)
        elif old.phase == game.RUN and view.phase in (game.RUN, game.GONE) and view.ants < old.ants and animate:
            self._go(self._queue_x(view.ants), carrying=False)
            self._show(view)
        elif not (walking and self._carrying) or view.total < old.total:
            if self._carrying:
                self.walk.stop()
            self._show(view)

    def _go(self, x: float, carrying: bool) -> None:
        self.walk.stop()
        self._carrying = carrying
        self.walk.setStartValue(float(x))
        self.walk.start()

    @staticmethod
    def _queue_x(i: int) -> float:
        return art.ANT_WAIT_X + i * art.ANT_QUEUE_STEP

    def _show(self, view: game.AntsView) -> None:
        self._shown = view
        self._still = None
        self.update()

    def _arrived(self) -> None:
        self._carrying = False
        self._show(self._view)

    def _pixmap(self, body: str, w: float, h: float) -> QPixmap:
        dpr = self.devicePixelRatioF()
        pm = QPixmap(round(w * self._k * dpr), round(h * self._k * dpr))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        art.paint(p, body, QRectF(0, 0, w * self._k, h * self._k), w, h)
        p.end()
        return pm

    def paintEvent(self, _event) -> None:  # noqa: N802
        v = self._shown
        if self._still is None:
            last = (v.rooms - 1) % len(game.FINDS) if v.rooms else None
            self._still = self._pixmap(art.scene_svg(v.in_room, last, v.bites), art.SCENE_W, art.SCENE_H)
        if not self._ants:
            self._ants = {name: self._pixmap(svg, art.ANT_W, art.ANT_H) for name, svg in (
                ("crumb", art.layers_svg(art.ANT)), ("bare", art.layers_svg(art.ANT_BODY)),
                ("waiting", art.waiting_ant_svg()))}
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.rect()), theme.px(8), theme.px(8))
        p.setClipPath(clip)
        p.drawPixmap(0, 0, self._still)
        walking = self.walk.state() == QVariantAnimation.State.Running
        ants = []
        if v.phase == game.IDLE:
            ants = [("crumb", art.ANT_TRAIL_X - i * art.ANT_STEP) for i in range(min(4, v.today))]
            if v.kind == game.BITE and v.task_id and not walking:
                ants.append(("crumb", art.ANT_WAIT_X))
        else:
            ants = [("waiting", self._queue_x(i)) for i in range(v.ants)]
        if walking:
            ants.append(("crumb" if self._carrying else "bare", float(self.walk.currentValue())))
        for name, x in ants:
            p.drawPixmap(QPointF(x * self._k, art.ANT_Y * self._k), self._ants[name])
        if self.hasFocus():
            p.setClipping(False)
            p.setPen(QPen(QColor(theme.current().accent), 2))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), theme.px(8), theme.px(8))
        p.end()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
        else:
            super().keyPressEvent(event)


class AntsPanel(QFrame):
    """Úkol, na kterém se právě pracuje, a tři tlačítka pod ním."""

    actionRequested = Signal(str)   # "start" / "stop" / "enter" / "bite" / "done" / "skip"
    nestRequested = Signal()

    NARROW_BELOW = 640              # px bez zoomu: užší panel je bez kresby

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("gamePanel")
        self._view: game.AntsView | None = None
        self.scene = AntScene()
        self.scene.clicked.connect(self.nestRequested)
        self._layout = QHBoxLayout(self)
        self._layout.addWidget(self.scene, 0, Qt.AlignmentFlag.AlignTop)
        right = QVBoxLayout()
        self._right = right
        self.small = ElideLabel()
        self.small.setObjectName("hint")
        self.title = ElideLabel()
        right.addWidget(self.small)
        right.addWidget(self.title)
        self.buttons_box = QWidget()
        self._buttons = QHBoxLayout(self.buttons_box)
        self._buttons.setContentsMargins(0, 0, 0, 0)
        right.addWidget(self.buttons_box)
        foot = QHBoxLayout()
        foot.setContentsMargins(0, 0, 0, 0)
        self.today = QLabel("")
        self.today.setObjectName("gameStock")
        self.goal = ElideLabel()
        self.goal.setObjectName("hint")
        foot.addWidget(self.today)
        foot.addWidget(self.goal, 1)
        self._foot = foot
        right.addLayout(foot)
        right.addStretch(1)
        self._layout.addLayout(right, 1)
        self.buttons: dict[str, QPushButton] = {}   # akce -> tlačítko (i pro testy)
        self.retheme()

    def retheme(self) -> None:
        px = theme.px
        self._layout.setContentsMargins(px(16), px(10), px(16), px(10))
        self._layout.setSpacing(px(20))
        self._right.setSpacing(px(4))
        self._buttons.setContentsMargins(0, px(6), 0, px(6))
        self._buttons.setSpacing(px(8))
        self._foot.setSpacing(px(12))
        self.title.setFont(theme.title_font(14))
        self._apply_width()

    def _apply_width(self) -> None:
        self.scene.setVisible(self.width() >= theme.px(self.NARROW_BELOW))

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(theme.px(200), super().minimumSizeHint().height())

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._apply_width()

    def set_view(self, view: game.AntsView, carry: bool = False) -> None:
        if view == self._view:
            return
        old, self._view = self._view, view
        self.scene.set_view(view, carry)
        self.small.set_full(view.small)
        self.small.setVisible(bool(view.small))
        self.title.set_full(view.title or game.NOTHING)
        self.today.setText(f"Dnes {view.today}")
        self.goal.set_full(view.line or game.goal_text(view.total))
        if old is None or old.actions != view.actions:
            self._fill_buttons(view.actions)

    def _fill_buttons(self, actions) -> None:
        self.buttons = {}
        while self._buttons.count():
            w = self._buttons.takeAt(0).widget()
            if w is not None:
                w.hide()
                w.deleteLater()
        for i, (action, label) in enumerate(actions):
            b = PrimaryButton(label, parent=self.buttons_box) if i == 0 else QPushButton(label, self.buttons_box)
            if action in ("skip", "stop"):
                b.setProperty("quiet", "true")
            b.setToolTip({"skip": "Další úkol pod ním v zobrazení", "stop": "Mravenci počkají, jak jsou",
                          "start": "U sušenky počká pět mravenců"}.get(action, ""))
            b.clicked.connect(lambda _c=False, a=action: self.actionRequested.emit(a))
            self.buttons[action] = b
            self._buttons.addWidget(b)
        self._buttons.addStretch(1)
        self.buttons_box.setVisible(bool(actions))


# ----------------------------------------------------------------------------
# Dialogy
# ----------------------------------------------------------------------------
class BiteDialog(QDialog):
    """Ukousnout z úkolu jednu věc, která jde udělat hned."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Ukousnout kousek")
        self.setMinimumWidth(theme.px(440))
        lay = QVBoxLayout(self)
        lay.setSpacing(theme.px(8))
        name = ElideLabel(title)
        name.setObjectName("hint")
        lay.addWidget(name)
        ask = QLabel("Co z toho zvládneš hned teď?")
        ask.setFont(theme.title_font(14))
        lay.addWidget(ask)
        hint = QLabel("Stačí první věc, co tě napadne. Zbytek úkolu počká.")
        hint.setObjectName("hint")
        lay.addWidget(hint)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText("Třeba: najít si k tomu návod")
        self.edit.setAccessibleName("Kousek úkolu")
        self.edit.textChanged.connect(self._sync)
        lay.addWidget(self.edit)
        more = QLabel("Nic tě nenapadá? Vezmi si jedno z těchhle:")
        more.setObjectName("hint")
        lay.addWidget(more)
        self.ideas: list[QPushButton] = []
        for i in range(0, len(game.IDEAS), 2):
            row = QHBoxLayout()
            for text in game.IDEAS[i:i + 2]:
                b = QPushButton(text)
                b.setAutoDefault(False)
                b.clicked.connect(lambda _c=False, t=text: self._take(t))
                self.ideas.append(b)
                row.addWidget(b)
            row.addStretch(1)
            lay.addLayout(row)
        self.box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.ok = self.box.button(QDialogButtonBox.StandardButton.Ok)
        self.ok.setText("Ukousnout")
        self.box.button(QDialogButtonBox.StandardButton.Cancel).setText("Zrušit")
        self.box.accepted.connect(self.accept)
        self.box.rejected.connect(self.reject)
        lay.addWidget(self.box)
        self._sync()
        self.edit.setFocus()

    def _sync(self) -> None:
        self.ok.setEnabled(bool(self.bite()))

    def _take(self, text: str) -> None:
        self.edit.setText(text)
        self.accept()

    def bite(self) -> str:
        return self.edit.text().strip()

    @staticmethod
    def get(parent, title: str) -> str | None:
        dlg = BiteDialog(title, parent)
        return dlg.bite() or None if dlg.exec() == QDialog.DialogCode.Accepted else None


class FindPicture(QWidget):
    """Komůrka s nálezem zblízka."""

    def __init__(self, find: int, parent=None):
        super().__init__(parent)
        self._find = find
        self.setFixedHeight(theme.px(200))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, _event) -> None:  # noqa: N802
        w, h = 400.0, 200.0
        body = (art.layers_svg((("M0 0H400V200H0Z", "soil", None, 0), (art.ellipse(200, 100, 122, 80), "cave", None, 0)))
                + art.layers_svg(art.FINDS[self._find], 146, 46, 2.25))
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(theme.soil().soil))
        k = self.height() / h
        art.paint(p, body, QRectF((self.width() - w * k) / 2, 0, w * k, h * k), w, h)
        p.end()


class RoomDialog(QDialog):
    """Nová komůrka: co v ní mravenci našli."""

    def __init__(self, room: int, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowTitle("Nová komůrka")
        self.setMinimumWidth(theme.px(420))
        find = room % len(game.FINDS)
        lay = QVBoxLayout(self)
        lay.setSpacing(theme.px(10))
        lay.addWidget(FindPicture(find))
        head = QLabel("Nová komůrka")
        head.setFont(theme.title_font(15))
        lay.addWidget(head)
        text = QLabel(f"Mravenci v ní našli {game.FINDS[find][1]}. "
                      "Leží v ní posledních deset věcí, které jsi dokončil.")
        text.setWordWrap(True)
        lay.addWidget(text)
        row = QHBoxLayout()
        go = PrimaryButton("Pokračovat")
        go.clicked.connect(self.accept)
        self.look = QPushButton("Prohlédnout")
        row.addWidget(go)
        row.addWidget(self.look)
        row.addStretch(1)
        lay.addLayout(row)


class NestView(QWidget):
    """Komůrky pod sebou, spojené chodbou; kliknutím se vybírají."""

    picked = Signal(int)

    ROOM_W, ROOM_H, STEP, WIDTH = 172.0, 100.0, 106.0, 380.0

    def __init__(self, rooms: list, parent=None):
        super().__init__(parent)
        self._rooms = rooms
        self.current = 0
        self._k = 0.85 * theme.zoom()
        self.setFixedSize(round(self.WIDTH * self._k), round((len(rooms) * self.STEP + 34) * self._k))
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def _rect(self, i: int) -> QRectF:
        x = 16.0 if i % 2 == 0 else self.WIDTH - self.ROOM_W - 16
        return QRectF(x, 20 + i * self.STEP, self.ROOM_W, self.ROOM_H)

    def paintEvent(self, event) -> None:  # noqa: N802
        soil = theme.soil()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(soil.soil))
        p.scale(self._k, self._k)
        top, bottom = event.rect().top() / self._k, event.rect().bottom() / self._k
        cave = QPen(QColor(soil.cave), 16, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        prev = QPointF(self.WIDTH / 2, -10)
        for i, room in enumerate(self._rooms):
            r = self._rect(i)
            if r.bottom() > top - self.STEP and r.top() < bottom + self.STEP:
                p.setPen(cave)
                p.drawLine(prev, r.center())
            prev = r.center()
        for i, room in enumerate(self._rooms):
            r = self._rect(i)
            if r.bottom() < top or r.top() > bottom:
                continue
            p.setPen(QPen(QColor(theme.current().accent), 4) if i == self.current else Qt.PenStyle.NoPen)
            p.setBrush(QColor(soil.cave))
            p.drawEllipse(r)
            if room.full:
                art.paint(p, art.layers_svg(art.FINDS[room.find]),
                          QRectF(r.center().x() - 32, r.center().y() - 32, 64, 64), 48, 48)
            else:
                art.paint(p, art.slots_svg(room.size, 0, 0),
                          QRectF(r.center().x() - 56, r.center().y() - 21.5, 112, 43), 112, 43)
        p.end()

    def pick(self, i: int) -> None:
        if 0 <= i < len(self._rooms):
            self.current = i
            self.update()
            self.picked.emit(i)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        pos = event.position() / self._k
        for i in range(len(self._rooms)):
            if self._rect(i).contains(pos):
                self.pick(i)
                return


class NestDialog(QDialog):
    """Celé mraveniště: komůrky s nálezy a co v které leží."""

    def __init__(self, state: game.AntsState, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Mraveniště")
        self.rooms = game.rooms(state)
        lay = QVBoxLayout(self)
        lay.setSpacing(theme.px(8))
        head = QLabel(game.nest_text(state.total))
        head.setObjectName("hint")
        lay.addWidget(head)
        row = QHBoxLayout()
        self.view = NestView(self.rooms)
        self.scroll = QScrollArea()
        self.scroll.setWidget(self.view)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFixedWidth(self.view.width() + theme.px(16))
        row.addWidget(self.scroll)
        side = QVBoxLayout()
        self.title = QLabel("")
        self.title.setFont(theme.title_font(13))
        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.note = QLabel("")
        self.note.setObjectName("hint")
        self.note.setWordWrap(True)
        side.addWidget(self.title)
        side.addWidget(self.list, 1)
        side.addWidget(self.note)
        row.addLayout(side, 1)
        lay.addLayout(row, 1)
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.button(QDialogButtonBox.StandardButton.Close).setText("Zavřít")
        close.rejected.connect(self.reject)
        lay.addWidget(close)
        self.view.picked.connect(self._show_room)
        self.resize(theme.px(760), theme.px(560))
        # nejnovější dostavěná; bez ní ta rozestavěná
        self.view.pick(max(0, len(self.rooms) - 2))
        QTimer.singleShot(0, self._scroll_down)

    def _scroll_down(self) -> None:
        bar = self.scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _show_room(self, i: int) -> None:
        room = self.rooms[i]
        self.title.setText(game.room_title(room))
        self.list.clear()
        self.list.addItems([c.title for c in room.crumbs])
        missing = room.size - len(room.crumbs)
        self.note.setText(f"Názvy si mravenci pamatují jen u posledních {game.CRUMBS_MAX} soust."
                          if missing else "" if room.size else "Zatím prázdná, čeká na první sousto.")
        self.note.setVisible(bool(self.note.text()))

    @staticmethod
    def show_for(parent, state: game.AntsState) -> None:
        NestDialog(state, parent).exec()


# ----------------------------------------------------------------------------
# Příkazy
# ----------------------------------------------------------------------------
class AntsController(GameController):
    mode = game.MODE
    COMMANDS = {"ants.start": "take", "ants.stop": "stop", "ants.bite": "bite", "ants.done": "done",
                "ants.skip": "skip", "ants.nest": "nest"}
    TREE_COMMANDS = ("ants.start", "ants.bite")
    ICONS = {"ants.start": "play", "ants.stop": "pause", "ants.bite": "cookie", "ants.done": "check", "ants.skip": "rotate", "ants.nest": "cookie"}

    def __init__(self, win, host):
        super().__init__(win, host)
        self._carry = False
        self._next: datetime | None = None
        self.room_dialog: RoomDialog | None = None

    def build_panel(self) -> AntsPanel:
        panel = AntsPanel()
        panel.actionRequested.connect(self._on_action)
        panel.nestRequested.connect(self.nest)
        return panel

    def on_card(self):
        """Úkol na kartě: zpracovávaný, jinak vybraný, jinak nejvrchnější v zobrazení."""
        return game.on_card(self.state, self.win.workspace, self.chosen(), self.shown(), datetime.now())

    def refresh(self) -> None:
        carry, self._carry = self._carry, False
        view = game.build_view(self.state, self.win.workspace, self.on_card(), datetime.now())
        self._next = view.next
        self.panel.set_view(view, carry)

    def tick(self) -> None:
        if self._next is not None and datetime.now() >= self._next:
            self.refresh()   # odešel mravenec nebo ubyla minuta

    def on_event(self, event, startup: bool) -> None:
        if isinstance(event, game.Held):
            self.say(game.HELD_TEXT, 6000)
            return
        self._carry = not startup
        self.say(game.carried_text(event, self.state.total), 6000)
        if event.room is not None and not startup:
            # mimo právě běžící přestavbu okna a až sousto dojde domů
            QTimer.singleShot(AntScene.WALK_MS + 100, lambda r=event.room: self._show_room(r))

    def _show_room(self, room: int) -> None:
        # mezitím se mohla hra vypnout nebo sousto vrátit (undo)
        if self.host.active is not self or self.state.total // game.ROOM_SIZE != room + 1:
            return
        dlg = RoomDialog(room, self.win)
        dlg.look.clicked.connect(lambda: (dlg.accept(), self.nest()))
        dlg.destroyed.connect(lambda: setattr(self, "room_dialog", None))
        self.room_dialog = dlg
        dlg.open()

    def _on_action(self, action: str) -> None:
        if action == "bite":
            node = self.on_card()
            if node is not None:
                self.bite(node.task_id)
        else:
            getattr(self, action)()

    def _start(self, node) -> None:
        self.save(game.start(self.state, self.win.workspace, node.task_id, datetime.now()))
        self.refresh()

    def start(self) -> None:
        """Začne pracovat na úkolu z karty."""
        node = self.on_card()
        if node is None:
            return
        if node is not self.win._current_node:
            self.focus(node)
        self._start(node)

    def take(self) -> None:
        """Začne pracovat na vybraném úkolu, i když se zrovna pracuje na jiném."""
        node = game.in_front(self.state, self.chosen(), self.shown())
        if node is None:
            self.say(game.NOTHING, 3000)
            return
        if node is not self.win._current_node:
            self.focus(node)
        self._start(node)

    def stop(self) -> None:
        """Zastaví práci; mravenci počkají."""
        self.save(game.stop(self.state, datetime.now()))
        self.refresh()

    def bite(self, task_id: str = "") -> None:
        """Ukousne kousek z úkolu (bez id z vybraného) a vybere ho."""
        if not task_id and self.win._current_node is None and (first := self.on_card()) is not None:
            task_id = first.task_id
        node = self.node_or_current(task_id)
        if node is None:
            return
        if node.meta.get("_status") == "done":
            self.say("Úkol už je hotový", 3000)
            return
        title = BiteDialog.get(self.win, node.title)
        if not title:
            return
        self.focus(self.create_subtasks(node, [title])[0])

    def done(self) -> None:
        """Dokončí úkol z karty."""
        node = self.on_card()
        if node is None:
            self.say(game.NOTHING, 3000)
            return
        if node is not self.win._current_node:
            self.focus(node)
        self.finish([node])
        QTimer.singleShot(0, lambda: self._go_on(node))   # až po přestavbě zobrazení

    def _go_on(self, node) -> None:
        """Po dokončení vybere, co je na řadě; zvýrazněný řádek tak sedí s kartou."""
        if self.host.active is not self or node.meta.get("_status") != "done":
            return
        # celý úkol je hotový: práce pokračuje na tom, co je na řadě
        self.save(game.go_on(self.state, self.win.workspace, node, self.shown(), datetime.now()))
        after = game.on_card(self.state, self.win.workspace, node, self.shown(), datetime.now())
        if after is not None:
            self.focus(after)

    def enter(self) -> None:
        """Vybere první kousek úkolu z karty."""
        node = self.on_card()
        if node is not None:
            self.focus(game.first_piece(node))

    def skip(self) -> None:
        """Vybere další úkol pod ním v zobrazení."""
        node = game.next_shown(self.on_card(), self.shown())
        if node is not None:
            self.focus(node)

    def nest(self) -> None:
        NestDialog.show_for(self.win, self.state)
