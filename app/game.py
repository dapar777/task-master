"""Herní mód „Špalek“ – čistá logika bez Qt (parita s Androidem `data/Game.kt`).

Tři pravidla:

1. Na špalku je vždy jen jeden úkol. Vrátit ho nedokončený stojí jedno polínko.
2. Co nejde stihnout do 15 minut nebo leží déle než dva týdny, to se nejdřív
   naštípe na 2 až 5 kroků (skutečné podúkoly).
3. Každý krok je polínko, ale počítá se, až když je hotový celý úkol. Jedno
   polínko denně shoří.

Stav hry žije v kořeni prostoru v `_game.yaml`, sdíleném s Androidem. Záměrně
to není klíč v `_state.yaml`: Android svou kopii `_state.yaml` na Disk jen
posílá a nestahuje, takže by hru přepisoval starým obsahem.

Dokončení se pozná ze stromu (`settle_tree`), ne z místa, kde se stalo –
funguje tedy zaškrtávátko, detail, paleta, telefon i zápis přes MCP. Stejně tak
undo: úkol, který přestal být hotový, polínka zase vrátí.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml

from .storage import parse_dt

GAME_FILE = "_game.yaml"

STEP_MINUTES = 15   # krok má být hotový na jedno sednutí
MIN_STEPS = 2
MAX_STEPS = 5       # víc nedokončených kroků = úkol je na špalek moc velký
STALE_DAYS = 14     # co leží déle, to se štípe bez ptaní
CREDITED_MAX = 20   # kolik posledních dokončení si pamatovat (kvůli vrácení)

RULES = (
    "Na špalku je vždy jen jeden úkol. Vrátit ho nedokončený stojí jedno polínko.",
    "Co nejde stihnout do 15 minut nebo leží déle než dva týdny, to se nejdřív "
    "naštípe na 2 až 5 kroků.",
    "Každý krok je polínko, ale počítá se, až když je hotový celý úkol. "
    "Jedno polínko denně shoří.",
)


# ----------------------------------------------------------------------------
# Stav
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class Credit:
    """Započítané dokončení: kolik polínek úkol přinesl a kdy."""
    task_id: str
    logs: int
    day: date


@dataclass(frozen=True)
class GameState:
    on: bool = False
    current: str = ""               # _id úkolu na špalku ("" = prázdný)
    stock: int = 0                  # zásoba platná ke dni `day`
    day: date | None = None
    credited: tuple[Credit, ...] = field(default_factory=tuple)

    def stock_on(self, today: date) -> int:
        """Zásoba k danému dni: za každý uplynulý den shoří jedno polínko.
        Vypnutá hra stojí, nic neshoří."""
        if not self.on or self.day is None:
            return self.stock
        return max(0, self.stock - max(0, (today - self.day).days))

    def at(self, today: date) -> "GameState":
        """Tentýž stav přepočítaný ke dni `today` (před každou změnou zásoby)."""
        # hodiny posunuté zpět nesmí polínka přidat ani vrátit den do minulosti
        day = max(self.day, today) if self.day is not None else today
        return replace(self, stock=self.stock_on(today), day=day)


def _int(value) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _day(value) -> date | None:
    dt = parse_dt(value)
    return dt.date() if dt is not None else None


def parse_state(data) -> GameState:
    """Tolerantní načtení: co nejde přečíst, má výchozí hodnotu."""
    if not isinstance(data, dict):
        return GameState()
    credited = []
    raw = data.get("_credited")
    for c in raw if isinstance(raw, list) else []:
        if isinstance(c, dict) and c.get("_id") and _day(c.get("_day")):
            credited.append(Credit(str(c["_id"]), _int(c.get("_logs")), _day(c["_day"])))
    return GameState(
        on=data.get("_on") is True,
        current=str(data.get("_current") or ""),
        stock=_int(data.get("_stock")),
        day=_day(data.get("_day")),
        credited=tuple(credited[:CREDITED_MAX]),
    )


def dump_state(state: GameState) -> dict:
    return {
        "_on": state.on,
        "_current": state.current,
        "_stock": state.stock,
        "_day": state.day.isoformat() if state.day else "",
        "_credited": [{"_id": c.task_id, "_logs": c.logs, "_day": c.day.isoformat()}
                      for c in state.credited],
    }


# ----------------------------------------------------------------------------
# Úkoly a kroky
# ----------------------------------------------------------------------------
def _done(node) -> bool:
    return node.meta.get("_status") == "done"


def steps(node) -> list:
    """Kroky úkolu = nejnižší podúkoly v pořadí stromu (úkol bez podúkolů: nic)."""
    out = []
    for c in sorted(node.children, key=lambda n: n.order):
        out.extend(steps(c) if c.children else [c])
    return out


def open_steps(node) -> list:
    return [s for s in steps(node) if not _done(s)]


def logs_for(node) -> int:
    """Kolik polínek úkol přinese: hotové kroky, nerozdělený úkol jedno."""
    if not node.children:
        return 1
    return sum(1 for s in steps(node) if _done(s))


def is_stale(node, now: datetime) -> bool:
    created = parse_dt(node.meta.get("_created"))
    return created is not None and now - created > timedelta(days=STALE_DAYS)


PUT_READY, PUT_ASK, PUT_SPLIT, PUT_TOO_BIG, PUT_DONE = "ready", "ask", "split", "too_big", "done"


def how_to_put(node, now: datetime) -> str:
    """Co se musí stát, než úkol půjde na špalek.

    ready = rovnou; ask = zeptat se na 15 minut; split = nejdřív naštípat;
    too_big = má moc nedokončených kroků, vyber některý podúkol; done = hotový.
    """
    if _done(node):
        return PUT_DONE
    if node.children:
        return PUT_TOO_BIG if len(open_steps(node)) > MAX_STEPS else PUT_READY
    return PUT_SPLIT if is_stale(node, now) else PUT_ASK


def suggest(roots, now: datetime):
    """Nejdéle čekající úkol, na kterém se dá pracovat (None = nic takového).

    Nabízejí se jen úkoly bez podúkolů. Kořenové úkoly bývají sekce (INBOX,
    TODO…), proto přijdou na řadu, až když nic zanořeného není.
    """
    nested, top = [], []

    def walk(node, depth: int) -> None:
        if _done(node):
            return
        if node.children:
            for c in node.children:
                walk(c, depth + 1)
            return
        st = node.meta.get("_status")
        if st in ("todo", "in_progress") or node.snooze_elapsed():
            if depth:
                nested.append(node)
            elif not node.title.startswith("_"):
                top.append(node)

    for r in roots:
        walk(r, 0)
    pool = nested or top
    far = datetime.max
    return min(pool, key=lambda n: (parse_dt(n.meta.get("_created")) or far, n.order), default=None)


def closing_chain(step, root) -> list:
    """Úkoly, které se dokončí s krokem `step`: on sám a každý předek až po
    `root`, kterému už nic jiného nezbývá."""
    chain = [step]
    node = step
    while node is not root and node.parent is not None:
        node = node.parent
        if any(not _done(c) and c not in chain for c in node.children):
            break
        chain.append(node)
    return chain


def opening_chain(step, root) -> list:
    """Úkoly, které se vrácením kroku zase otevřou (hotoví předci pod `root`)."""
    chain = [step]
    node = step.parent
    while node is not None and node is not root:
        if _done(node):
            chain.append(node)
        node = node.parent
    return chain


def visible_window(done_flags: list[bool], limit: int = 6) -> tuple[int, int]:
    """Výřez kroků k zobrazení (od, do): kolem prvního nedokončeného."""
    n = len(done_flags)
    if n <= limit:
        return 0, n
    now = next((i for i, d in enumerate(done_flags) if not d), n)
    start = max(0, min(now - 1, n - limit))
    return start, start + limit


def nodes_to_finish(target, root) -> list:
    """Co označit hotové, když se na špalku odškrtne `target`.

    Krok zavře i předky, kterým už nic nezbývá; samotný úkol (řádek „Celý úkol
    najednou“ / „Dokončit celý úkol“) i případné otevřené mezistupně.
    """
    if target is not root:
        return closing_chain(target, root)
    return [d for d in root.iter_descendants() if not _done(d)] + [root]


@dataclass(frozen=True)
class StepRow:
    task_id: str
    title: str
    done: bool
    now: bool        # první nedokončený – na něm se pracuje
    whole: bool = False  # řádek zastupuje celý úkol, ne krok


@dataclass(frozen=True)
class GameView:
    """Všechno, co panel hry vykresluje."""
    stock: int
    task_id: str = ""
    title: str = ""
    rows: tuple[StepRow, ...] = ()
    before: int = 0      # kroky skryté nad výřezem
    after: int = 0       # a pod ním
    pieces: int = 0      # nedokončené kroky (polena na špalku)
    total: int = 0       # všechny kroky (kvůli šířce polen)
    pending: int = 0     # hotové kroky čekající na dokončení úkolu
    hint_id: str = ""
    hint_title: str = ""
    hint_age: str = ""

    @property
    def busy(self) -> bool:
        return bool(self.task_id)


def build_view(state: GameState, roots, node_by_id, now: datetime) -> GameView:
    stock = state.stock_on(now.date())
    task = node_by_id(state.current)
    if task is None or _done(task):
        hint = suggest(roots, now)
        if hint is None:
            return GameView(stock)
        return GameView(stock, hint_id=hint.task_id, hint_title=hint.title,
                        hint_age=age_text(hint, now))
    all_steps = steps(task)
    flags = [_done(s) for s in all_steps]
    start, end = visible_window(flags)
    now_i = next((i for i, d in enumerate(flags) if not d), None)
    rows = [StepRow(s.task_id, s.title, flags[i], i == now_i)
            for i, s in enumerate(all_steps) if start <= i < end]
    if not all_steps:
        rows = [StepRow(task.task_id, "Celý úkol najednou", False, True, whole=True)]
    elif now_i is None:
        rows.append(StepRow(task.task_id, "Dokončit celý úkol", False, True, whole=True))
    left = flags.count(False)
    return GameView(
        stock, task.task_id, task.title, tuple(rows),
        before=start, after=len(all_steps) - end,
        pieces=left if left else 1, total=max(1, len(all_steps)), pending=flags.count(True),
    )


# ----------------------------------------------------------------------------
# Změny stavu (čisté funkce)
# ----------------------------------------------------------------------------
def switched(state: GameState, on: bool, today: date) -> GameState:
    """Zapnutí / vypnutí. Vypnutá hra stojí: zásoba se zmrazí a po zapnutí hoří dál."""
    if on == state.on:
        return state
    if on:
        return replace(state, on=True, day=today)
    return replace(state.at(today), on=False)


def put(state: GameState, task_id: str) -> GameState:
    return replace(state, current=task_id)


def given_back(state: GameState, today: date) -> GameState:
    """Vrácení nedokončeného úkolu: stojí jedno polínko."""
    s = state.at(today)
    return replace(s, current="", stock=max(0, s.stock - 1))


@dataclass(frozen=True)
class Finished:
    """Úkol na špalku je hotový (pro hlášku)."""
    task_id: str
    title: str
    logs: int


def settle_tree(state: GameState, node_by_id, today: date,
                seen_done: set[str]) -> tuple[GameState, Finished | None]:
    """Srovná hru se stromem úkolů. Volá se po každé změně stromu.

    - Započítaný úkol, který přestal být hotový (undo, ruční vrácení), svoje
      polínka vrátí; dokončený dnes se vrátí i na prázdný špalek.
    - Hotový úkol na špalku se započítá a špalek se uvolní.

    `seen_done` drží id, která tahle instance opravdu viděla hotová. Bez něj by
    strom, který ještě nestihl načíst cizí změny (synchronizace přes Disk),
    vypadal jako vrácení dokončeného úkolu. Chybějící úkol se nechává být ze
    stejného důvodu.
    """
    if not state.on:
        return state, None
    finished = None
    for c in state.credited:
        node = node_by_id(c.task_id)
        if node is None:
            continue
        if _done(node):
            seen_done.add(c.task_id)
        elif c.task_id in seen_done:
            seen_done.discard(c.task_id)
            s = state.at(today)
            state = replace(
                s, stock=max(0, s.stock - c.logs),
                credited=tuple(x for x in s.credited if x is not c),
                current=s.current or (c.task_id if c.day == today else ""),
            )
    node = node_by_id(state.current)
    if node is not None and _done(node):
        n = logs_for(node)
        s = state.at(today)
        credit = Credit(node.task_id, n, today)
        older = tuple(c for c in s.credited if c.task_id != node.task_id)
        state = replace(s, stock=s.stock + n, current="",
                        credited=((credit,) + older)[:CREDITED_MAX])
        seen_done.add(node.task_id)
        finished = Finished(node.task_id, node.title, n)
    return state, finished


# ----------------------------------------------------------------------------
# Texty (stejné znění jako na Androidu)
# ----------------------------------------------------------------------------
def plural(n: int, one: str, few: str, many: str) -> str:
    return f"{n} {one if n == 1 else few if 2 <= n <= 4 else many}"


def logs_text(n: int) -> str:
    return plural(n, "polínko", "polínka", "polínek")


def steps_text(n: int) -> str:
    return plural(n, "krok", "kroky", "kroků")


def remaining_text(n: int) -> str:
    """„Zbývají 2 kroky“ / „Zbývá 5 kroků“."""
    return ("Zbývají " if 2 <= n <= 4 else "Zbývá ") + steps_text(n)


def stock_text(n: int) -> str:
    return "Bez zásoby" if n <= 0 else "Zásoba na " + plural(n, "den", "dny", "dní")


def age_text(node, now: datetime) -> str:
    """„Čeká 6 týdnů“ ("" = kratší než týden nebo neznámé stáří)."""
    created = parse_dt(node.meta.get("_created"))
    weeks = (now - created).days // 7 if created is not None else 0
    return "Čeká " + plural(weeks, "týden", "týdny", "týdnů") if weeks > 0 else ""


def finished_text(logs: int, stock: int) -> str:
    if logs <= 0:
        return "Úkol je hotový, ale žádný krok dokončený nebyl, takže bez polínek"
    return f"Celý úkol hotový, +{logs_text(logs)}. {stock_text(stock)}"


# ----------------------------------------------------------------------------
# Soubor v prostoru
# ----------------------------------------------------------------------------
class GameStore:
    """Stav hry v `_game.yaml`. Čte se znovu, jen když se soubor změnil
    (může ho přepsat telefon přes synchronizaci)."""

    def __init__(self, root: Path):
        self.path = Path(root) / GAME_FILE
        self._stamp: tuple | None = None
        self._state = GameState()
        self.seen_done: set[str] = set()

    def _file_stamp(self) -> tuple | None:
        try:
            st = self.path.stat()
            return st.st_mtime_ns, st.st_size
        except OSError:
            return None

    @property
    def state(self) -> GameState:
        stamp = self._file_stamp()
        if stamp is not None and stamp != self._stamp:
            try:
                data = yaml.safe_load(self.path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, yaml.YAMLError):
                return self._state  # rozepsaný soubor: zkusí se příště
            self._state = parse_state(data)
            self._stamp = stamp
        return self._state

    def save(self, state: GameState) -> None:
        if state == self.state:
            return
        self._state = state
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                yaml.safe_dump(dump_state(state), f, allow_unicode=True, sort_keys=False)
        except OSError:
            return  # hra není kritická, nesmí shodit práci s úkoly
        self._stamp = self._file_stamp()

    def settle(self, node_by_id, today: date) -> Finished | None:
        state, finished = settle_tree(self.state, node_by_id, today, self.seen_done)
        self.save(state)
        return finished
