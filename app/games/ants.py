"""Herní režim „Mravenci“ – čistá logika bez Qt (parita s Androidem `data/Ants.kt`).

Tři pravidla:

1. Každý dokončený úkol i podúkol je jedno sousto. Je jedno, kde se odškrtne.
2. Když teď nejde dokončit nic celé, ukousne se z úkolu jedna malá věc
   (obyčejný podúkol) a zbytek počká.
3. Deset soust je nová komůrka a v ní nález. Nic se neztrácí.
4. Při práci (`start`, `stop`) čeká u sušenky pět mravenců a každých pět minut
   jeden odejde. Rozdělení úkolu je jednou zdrží, hotová věc přivede zpátky
   všechny. Když odejdou všichni, práce se zastaví.

Pokrok je jen to, co se stane na úkolu, na kterém se pracuje, nebo pod ním: nový
podúkol (rozdělení) a dokončení. Pozná se ze stromu, takže je jedno, kde se to
udělalo; nový úkol jinde nic nemění. Počet mravenců se neukládá, plyne z času.

Na kartě je úkol, který je právě vybraný. Když žádný vybraný není, tak ten
nejvrchnější v aktuálním zobrazení, ve stromu nejvrchnější list (`in_front`).
Při práci karta drží úkol, na kterém se pracuje, i když se vybere něco jiného
(`on_card`).

Sousta se odvozují ze stromu: započítá se každý hotový úkol dokončený od zapnutí
hry (`since`), který ještě sousto nemá. Když tedy telefon i desktop započítají
totéž dokončení, nebo jeden přepíše soubor druhému, příští srovnání to dožene.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from ..storage import parse_dt
from .base import GameMode, age_text, as_int, created_at, is_done, is_workable, plural, remains

ROOM_SIZE = 10       # soust v komůrce
CRUMBS_MAX = 100     # kolik posledních soust si pamatovat i s názvem
ANTS = 5             # mravenců u sušenky na začátku práce
STEP = timedelta(minutes=5)   # po jaké době bez pokroku jeden odejde
HOLD = timedelta(minutes=5)   # o kolik je zdrží rozdělení úkolu
SECOND = timedelta(seconds=1)

#: nálezy v pořadí komůrek: (co to je, co mravenci našli); kresby v `gameui/ants_art.py`
FINDS = (
    ("žalud", "žalud"), ("knoflík", "knoflík"), ("klíček", "klíček"), ("kulička", "kuličku"),
    ("mince", "minci"), ("zvonek", "zvonek"), ("pírko", "pírko"), ("hvězdička", "hvězdičku"),
)

#: první kroky pro chvíle, kdy člověka nic nenapadá
IDEAS = ("Otevřít to a podívat se", "Zjistit, co chybí", "Napsat první řádek", "Někomu kvůli tomu napsat")


# ----------------------------------------------------------------------------
# Stav
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class Crumb:
    """Jedno sousto: který úkol to byl a kdy byl hotový."""
    task_id: str
    title: str
    at: datetime


@dataclass(frozen=True)
class Work:
    """Práce na jednom úkolu. Mravenci odcházejí podle času od `fresh`."""
    task_id: str                     # na čem se pracuje
    fresh: datetime                  # kdy byli u sušenky naposledy všichni
    mark: datetime                   # pokrok se počítá od téhle chvíle
    hold: datetime | None = None     # kdy je zdrželo rozdělení (znovu až po dokončení)
    off: datetime | None = None      # kdy se práce zastavila (None = běží)


@dataclass(frozen=True)
class AntsState:
    since: datetime | None = None    # od kdy se dokončení počítají
    total: int = 0                   # sousta celkem (i ta, která už v `crumbs` nejsou)
    crumbs: tuple[Crumb, ...] = ()   # nejnovější první, nejvýš CRUMBS_MAX
    work: Work | None = None         # None = ještě se nepracovalo

    def today(self, now: datetime) -> int:
        return sum(1 for c in self.crumbs if c.at.date() == now.date())


def parse_state(data) -> AntsState:
    if not isinstance(data, dict):
        return AntsState()
    crumbs = []
    raw = data.get("_crumbs")
    for c in raw if isinstance(raw, list) else []:
        at = parse_dt(c.get("_at")) if isinstance(c, dict) else None
        if at is not None and c.get("_id"):
            crumbs.append(Crumb(str(c["_id"]), str(c.get("_title") or ""), at))
    crumbs = crumbs[:CRUMBS_MAX]
    return AntsState(
        since=parse_dt(data.get("_since")),
        total=max(as_int(data.get("_total")), len(crumbs)),
        crumbs=tuple(crumbs),
        work=_parse_work(data.get("_work")),
    )


def _parse_work(data) -> Work | None:
    if not isinstance(data, dict) or not data.get("_task"):
        return None
    fresh, mark = parse_dt(data.get("_fresh")), parse_dt(data.get("_mark"))
    if fresh is None or mark is None:
        return None
    return Work(str(data["_task"]), fresh, mark, parse_dt(data.get("_hold")), parse_dt(data.get("_off")))


def _iso(at: datetime | None) -> str:
    return at.isoformat(timespec="seconds") if at is not None else ""


def dump_state(state: AntsState) -> dict:
    w = state.work
    return {
        "_since": _iso(state.since),
        "_total": state.total,
        **({"_work": {"_task": w.task_id, "_fresh": _iso(w.fresh), "_mark": _iso(w.mark),
                      "_hold": _iso(w.hold), "_off": _iso(w.off)}} if w is not None else {}),
        "_crumbs": [{"_id": c.task_id, "_title": c.title, "_at": c.at.isoformat(timespec="seconds")}
                    for c in state.crumbs],
    }


# ----------------------------------------------------------------------------
# Který úkol je na kartě
# ----------------------------------------------------------------------------
def is_section(node) -> bool:
    """Kořenová sekce (INBOX, TODO, _INBOX…): sama úkol není, na kartu nejde."""
    if node.parent is not None:
        return False
    title = node.title.strip()
    return title.startswith("_") or (title.isupper() and len(title) > 1)


def task_above(node):
    """Úkol, ze kterého je `node` kousek (None = leží přímo v sekci)."""
    p = node.parent
    return None if p is None or is_section(p) else p


def open_children(node) -> list:
    return [c for c in sorted(node.children, key=lambda n: n.order) if not is_done(c)]


def open_leaves(node) -> list:
    """Co se pod úkolem dá dokončit teď, v pořadí stromu.

    Úkol, kterému zbývají otevřené podúkoly, zastupují ony; když už jsou všechny
    hotové, dá se dokončit sám.
    """
    if is_done(node):
        return []
    kids = open_children(node)
    if kids:
        return [leaf for c in kids for leaf in open_leaves(c)]
    return [node] if is_workable(node) and not is_section(node) else []


def first_piece(node):
    """„Vzít první kousek“: první list pod úkolem, i když zrovna čeká."""
    leaves = open_leaves(node)
    if leaves:
        return leaves[0]
    while open_children(node):
        node = open_children(node)[0]
    return node


def pool(shown) -> list:
    """Co jde ze zobrazených úkolů vzít teď, odshora.

    `shown` jsou úkoly tak, jak stojí v aktuálním zobrazení (po filtru, řazení
    a sbalení větví). Přednost mají listy. Když žádný vidět není (všechno je
    sbalené nebo podúkoly schoval filtr), vezme se nejvrchnější zobrazený úkol,
    ze sbalené sekce její první list.
    """
    leaves = [n for n in shown if not open_children(n) and open_leaves(n)]
    if leaves:
        return leaves
    closed = [n for n in shown if open_leaves(n)]
    return [open_leaves(n)[0] if is_section(n) else n
            for n in closed if not any(n.is_ancestor_of(k) for k in closed)]


def following(node):
    """Kam po dokončení `node`: zůstat u téhož úkolu.

    Vezme se další kousek pod ním a za posledním zase první. Když už žádný
    nezbývá, je na řadě úkol, ze kterého kousek byl. None = nic takového není.
    """
    up = task_above(node)
    while up is not None and is_done(up):
        node, up = up, task_above(up)
    if up is None:
        return None
    kids = sorted(up.children, key=lambda n: n.order)
    i = next((i for i, k in enumerate(kids) if k is node), -1)
    for k in kids[i + 1:] + kids[:i + 1]:
        leaves = open_leaves(k)
        if leaves:
            return leaves[0]
    return next(iter(open_leaves(up)), None)


def _just_done(state: AntsState, node) -> bool:
    return bool(state.crumbs) and state.crumbs[0].task_id == node.task_id


def in_front(state: AntsState, selected, shown):
    """Úkol, který má uživatel před sebou (None = není co dokončit).

    Vybraný úkol tam je, ať je jakýkoli. Vybraná sekce znamená první úkol z ní.
    Po právě dokončeném se zůstává u téhož úkolu; jinak platí nejvrchnější
    v zobrazení.
    """
    if selected is not None:
        if is_done(selected):
            node = following(selected) if _just_done(state, selected) else None
        elif is_section(selected):
            inside = [n for n in shown if selected.is_ancestor_of(n)]
            node = next(iter(pool(inside) or open_leaves(selected)), None)
        else:
            node = selected
        if node is not None:
            return node
    return next(iter(pool(shown)), None)


def on_card(state: AntsState, tree, selected, shown, now: datetime):
    """Úkol na kartě (None = v tomhle zobrazení není co dokončit).

    Při práci karta neopustí úkol, na kterém se pracuje: jde za výběrem jen
    uvnitř něj, jinak drží dnešní kousek, nebo celý úkol. Jinak viz `in_front`.
    """
    pin = pinned(state, tree, now)
    if pin is None:
        return in_front(state, selected, shown)

    def inside(n) -> bool:
        return n is pin or pin.is_ancestor_of(n)

    if selected is not None and inside(selected):
        if not is_done(selected):
            return selected
        after = following(selected) if _just_done(state, selected) else None
        if after is not None and inside(after):
            return after
    return next((n for n in open_leaves(pin) if _is_today(created_at(n), now)), pin)


def _is_today(at: datetime | None, now: datetime) -> bool:
    return at is not None and at.date() == now.date()


def next_shown(current, shown):
    """„Jiný“: další pod ním v zobrazení, za posledním zase nejvrchnější."""
    options = pool(shown)
    if not options or current is None:
        return options[0] if options else None
    for i, n in enumerate(options):
        if n is current:
            return options[(i + 1) % len(options)]
    place = {n.task_id: i for i, n in enumerate(shown)}
    here = place.get(current.task_id, -1)
    rest = [n for n in options if not current.is_ancestor_of(n)] or options
    return next((n for n in rest if place.get(n.task_id, -1) > here), rest[0])


# ----------------------------------------------------------------------------
# Práce: kolik mravenců ještě čeká u sušenky
# ----------------------------------------------------------------------------
IDLE, RUN, PAUSE, GONE = "", "run", "pause", "gone"   # nepracuje se / běží / stojí / odešli všichni


def _elapsed(w: Work, now: datetime) -> timedelta:
    """Jak dlouho se nic neděje; při pauze čas stojí, zdržení se nepočítá."""
    t = w.off if w.off is not None else now
    held = min(max(t - w.hold, timedelta(0)), HOLD) if w.hold is not None else timedelta(0)
    return max(t - w.fresh - held, timedelta(0))


def ants_left(w: Work, now: datetime) -> int:
    return max(0, ANTS - _elapsed(w, now) // STEP)


def _all_gone_at(w: Work) -> datetime:
    return w.fresh + ANTS * STEP + (HOLD if w.hold is not None else timedelta(0))


def next_leaves_in(w: Work, now: datetime) -> timedelta:
    """Za jak dlouho odejde další mravenec (má smysl jen za běhu)."""
    held = max(HOLD - max(now - w.hold, timedelta(0)), timedelta(0)) if w.hold is not None else timedelta(0)
    return STEP - _elapsed(w, now) % STEP + held


def phase(state: AntsState, now: datetime) -> str:
    """Co je s prací. Včerejší pauza ani odchod už dnes nic neznamenají."""
    w = state.work
    if w is None:
        return IDLE
    left = ants_left(w, now)
    if w.off is not None:
        return PAUSE if left and w.off.date() == now.date() else IDLE
    if left:
        return RUN
    return GONE if _all_gone_at(w).date() == now.date() else IDLE


def pinned(state: AntsState, tree, now: datetime):
    """Úkol, na kterém se pracuje (None = práce stojí nebo je celý hotový)."""
    if phase(state, now) != RUN:
        return None
    node = tree.node_by_id(state.work.task_id)
    return None if node is None or is_done(node) else node


def start(state: AntsState, tree, task_id: str, now: datetime) -> AntsState:
    """Začne (nebo po pauze pokračuje) práce na úkolu.

    Přejít za běhu na jiný úkol jde, ale mravence to nevrátí ani nezdrží.
    """
    node = tree.node_by_id(task_id)
    if node is not None and is_section(node):
        node = next(iter(open_leaves(node)), None)
    if node is None or is_done(node):
        return state
    now = now.replace(microsecond=0)
    w, ph = state.work, phase(state, now)
    if ph == RUN:
        if w.task_id == node.task_id:
            return state
        w = replace(w, task_id=node.task_id, mark=max(w.mark, now))
    elif ph == PAUSE:
        stood = now - w.off
        w = Work(node.task_id, w.fresh + stood, max(w.mark, now), w.hold + stood if w.hold is not None else None)
    else:
        w = Work(node.task_id, now, now)
    return replace(state, work=w)


def stop(state: AntsState, now: datetime) -> AntsState:
    """Zastaví práci; mravenci počkají, jak jsou."""
    if phase(state, now) != RUN:
        return state
    return replace(state, work=replace(state.work, off=now.replace(microsecond=0)))


def go_on(state: AntsState, tree, selected, shown, now: datetime) -> AntsState:
    """Po celém dokončeném úkolu pokračuje práce na tom, co je teď na kartě."""
    if phase(state, now) != RUN or pinned(state, tree, now) is not None:
        return state
    node = in_front(state, selected, shown)
    return start(state, tree, node.task_id, now) if node is not None else state


def _settle_work(state: AntsState, tree, now: datetime, reopened: list[Crumb]) -> tuple[AntsState, int, bool]:
    """Promítne pokrok na zpracovávaném úkolu; vrací i (kolik mravenců se vrátilo, zda je něco zdrželo)."""
    w = state.work
    if phase(state, now) == IDLE:
        return state, 0, False
    pin = tree.node_by_id(w.task_id)
    for c in reopened:
        # vrácené poslední dokončení: pracuje se zase na něm
        node = tree.node_by_id(c.task_id)
        if timedelta(0) <= w.mark - c.at <= 3 * SECOND and not (
                pin is not None and (pin is node or pin.is_ancestor_of(node))):
            w, pin = replace(w, task_id=c.task_id), node
    if pin is None:
        return replace(state, work=w), 0, False

    done_at = made_at = None

    def walk(node) -> None:
        nonlocal done_at, made_at
        for k in node.children:
            made = created_at(k)
            if made is not None and made >= w.mark:
                made_at = max(made, made_at or made)
            walk(k)
        at = parse_dt(node.meta.get("_completed")) if is_done(node) else None
        if at is not None and at >= w.mark:
            done_at = max(at, done_at or at)

    walk(pin)
    before, back, held = ants_left(w, now), 0, False
    if done_at is not None:
        at = min(done_at, now).replace(microsecond=0)
        w = replace(w, fresh=max(w.fresh, w.off or at), hold=None, mark=done_at.replace(microsecond=0) + SECOND)
        back = max(0, ants_left(w, now) - before)
    elif made_at is not None and w.hold is None:
        at = min(made_at, now, w.off or now).replace(microsecond=0)
        if at < _all_gone_at(w):
            w, held = replace(w, hold=max(at, w.fresh)), True
    if is_done(pin) and ants_left(w, now):
        after = following(pin)
        if after is not None:
            w = replace(w, task_id=after.task_id)
    return replace(state, work=w), back, held


# ----------------------------------------------------------------------------
# Počítání soust
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class Carried:
    """Mravenci něco odnesli (pro hlášku a animaci)."""
    count: int
    room: int | None = None      # pořadí právě dostavěné komůrky
    back: int = 0                # kolik mravenců se vrátilo k sušence


@dataclass(frozen=True)
class Held:
    """Rozdělení úkolu mravence zdrželo."""


def settle_tree(state: AntsState, tree, now: datetime,
                seen_done: set[str]) -> tuple[AntsState, Carried | Held | None]:
    """Srovná se stromem sousta i práci."""
    state, carried, reopened = _settle_crumbs(state, tree, now, seen_done)
    state, back, held = _settle_work(state, tree, now, reopened)
    if carried is not None:
        return state, replace(carried, back=back)
    return state, Held() if held else None


def _settle_crumbs(state: AntsState, tree, now: datetime,
                   seen_done: set[str]) -> tuple[AntsState, Carried | None, list[Crumb]]:
    """Srovná sousta se stromem; vrací i dnes vrácená sousta.

    - Úkol dokončený od zapnutí hry, který sousto nemá, ho dostane.
    - Úkol vrácený ještě ten den (undo, omyl) o sousto zase přijde. Později
      vrácený ne – sousto už je doma a nové dokončení přinese další.
    """
    if state.since is None:
        state = replace(state, since=now.replace(microsecond=0))
    reopened = []
    for c in state.crumbs:
        node = tree.node_by_id(c.task_id)
        if node is None:
            continue
        if is_done(node):
            seen_done.add(c.task_id)
        elif c.task_id in seen_done:
            seen_done.discard(c.task_id)
            if c.at.date() == now.date():
                reopened.append(c)
                state = replace(state, total=max(0, state.total - 1),
                                crumbs=tuple(x for x in state.crumbs if x is not c))

    credited: dict[str, datetime] = {}
    for c in state.crumbs:
        credited[c.task_id] = max(c.at, credited.get(c.task_id, c.at))
    fresh = []

    def walk(node) -> None:
        for k in sorted(node.children, key=lambda n: n.order):
            walk(k)  # děti před rodičem: kousky se dokončují dřív
        if not is_done(node):
            return
        at = parse_dt(node.meta.get("_completed"))
        if at is None:  # bez času dokončení se pozná jen první dokončení
            if node.task_id in credited:
                return
            at = parse_dt(node.meta.get("_modified"))
        at = at.replace(microsecond=0) if at is not None else None
        if at is None or at < state.since:
            return
        if node.task_id in credited and credited[node.task_id] >= at:
            return
        fresh.append((at, node))

    for r in sorted(tree.roots, key=lambda n: n.order):
        walk(r)
    if not fresh:
        return state, None, reopened

    fresh.sort(key=lambda x: x[0])
    before = state.total
    # řazení podle času: telefon i desktop tak dojdou ke stejnému pořadí
    crumbs = tuple(sorted((*(Crumb(n.task_id, n.title, at) for at, n in reversed(fresh)), *state.crumbs),
                          key=lambda c: c.at, reverse=True))
    since = state.since
    if len(crumbs) > CRUMBS_MAX:
        # zapomenutá sousta se nesmí započítat znovu, proto se posune i začátek
        since = max(since, max(c.at for c in crumbs[CRUMBS_MAX:]) + timedelta(seconds=1))
        crumbs = crumbs[:CRUMBS_MAX]
    seen_done.update(n.task_id for _at, n in fresh)
    total = before + len(fresh)
    rooms = total // ROOM_SIZE
    state = replace(state, since=since, total=total, crumbs=crumbs)
    return state, Carried(len(fresh), rooms - 1 if rooms > before // ROOM_SIZE else None), reopened


# ----------------------------------------------------------------------------
# Co vykreslit
# ----------------------------------------------------------------------------
WHOLE, BITE, REST, GROUP = "whole", "bite", "rest", "group"


#: tlačítka karty při práci podle druhu úkolu: (akce, popisek); první je hlavní
WORKING = {
    WHOLE: (("bite", "Ukousnout kousek"), ("done", "Hotovo"), ("stop", "Stop")),
    BITE: (("done", "Hotovo"), ("bite", "Ještě menší"), ("stop", "Stop")),
    REST: (("bite", "Ukousnout další"), ("done", "Celé hotovo"), ("stop", "Stop")),
    GROUP: (("enter", "Vzít první kousek"), ("bite", "Ukousnout"), ("stop", "Stop")),
}
#: prostřední tlačítko, když se nepracuje (vlevo je Začít, vpravo Jiný)
WAITING = {WHOLE: ("done", "Hotovo"), BITE: ("done", "Hotovo"), REST: ("done", "Celé hotovo"),
           GROUP: ("enter", "Vzít první kousek")}

NOTHING = "V tomhle zobrazení není co dokončit"


@dataclass(frozen=True)
class AntsView:
    """Všechno, co karta Mravenců vykresluje."""
    total: int
    today: int
    task_id: str = ""
    title: str = ""
    small: str = ""       # řádek nad názvem
    kind: str = WHOLE     # celý úkol / čerstvý kousek / zbytek po posledním / má otevřené kousky
    bites: int = 0        # kousnutí do sušenky
    phase: str = IDLE     # co je s prací
    working: bool = False # na úkolu z karty se právě pracuje
    ants: int = 0         # mravenců u sušenky
    line: str = ""        # co je s mravenci ("" = ukazuje se, kolik chybí do komůrky)
    next: datetime | None = None   # kdy se karta změní sama od sebe

    @property
    def rooms(self) -> int:
        return self.total // ROOM_SIZE

    @property
    def in_room(self) -> int:
        return self.total % ROOM_SIZE

    @property
    def actions(self) -> tuple[tuple[str, str], ...]:
        """Tlačítka: (akce, popisek); první je hlavní."""
        if not self.task_id:
            return ()
        if self.working:
            return WORKING[self.kind]
        go = "Pokračovat" if self.phase in (RUN, PAUSE) else "Začít"
        return ("start", go), WAITING[self.kind], ("skip", "Jiný")


def build_view(state: AntsState, tree, node, now: datetime) -> AntsView:
    """Karta s úkolem `node` (viz `on_card`)."""
    view = _task_view(state, node, now)
    ph = phase(state, now)
    if ph == IDLE:
        return view
    left, at = ants_left(state.work, now), None
    if ph == RUN:
        wait = next_leaves_in(state.work, now)
        minutes = -(-wait // timedelta(minutes=1))
        line, at = leaving_text(left, minutes), now + wait - (minutes - 1) * timedelta(minutes=1)
    else:
        line = pause_text(left) if ph == PAUSE else "Mravenci odešli, práce stojí"
    return replace(view, phase=ph, ants=left, line=line, next=at, working=pinned(state, tree, now) is not None)


def _task_view(state: AntsState, node, now: datetime) -> AntsView:
    today = state.today(now)
    if node is None:
        return AntsView(state.total, today)
    up = task_above(node)
    created = created_at(node)
    root = node
    while root.parent is not None:
        root = root.parent
    where = f"Kousek z: {up.title}" if up is not None else root.title if root is not node else ""
    kids = len(open_children(node))
    if kids:
        kind = GROUP
        left = f"{remains(kids)} {plural(kids, 'kousek', 'kousky', 'kousků')}"
        small = f"{where} · {left[:1].lower()}{left[1:]}" if where else left
    elif node.children:
        kind, small = REST, "Kousek máš hotový. Co dál?"
    else:
        kind = BITE if up is not None and _is_today(created, now) else WHOLE
        age = age_text(node, now)
        small = " · ".join(x for x in (where, age[:1].lower() + age[1:] if where else age) if x)
    cookie = up if up is not None and not node.children else node
    bites = sum(1 for c in cookie.children if is_done(c)) + (1 if kind == BITE else 0)
    return AntsView(state.total, today, node.task_id, node.title, small, kind, bites)


@dataclass(frozen=True)
class Room:
    """Komůrka v mraveništi."""
    index: int
    crumbs: tuple[Crumb, ...]    # od nejstaršího; u dávných komůrek neúplné
    size: int                    # kolik soust v ní je

    @property
    def full(self) -> bool:
        return self.size >= ROOM_SIZE

    @property
    def find(self) -> int:
        return self.index % len(FINDS)


def rooms(state: AntsState) -> list[Room]:
    """Komůrky od nejstarší; poslední je ta rozestavěná (i prázdná)."""
    out = []
    first = state.total - len(state.crumbs)   # pořadí nejstaršího pamatovaného sousta
    known = list(reversed(state.crumbs))
    for i in range(state.total // ROOM_SIZE + 1):
        a, b = i * ROOM_SIZE, min((i + 1) * ROOM_SIZE, state.total)
        out.append(Room(i, tuple(known[max(0, a - first):max(0, b - first)]), b - a))
    return out


# ----------------------------------------------------------------------------
# Texty (stejné znění jako na Androidu)
# ----------------------------------------------------------------------------
def crumbs_text(n: int) -> str:
    return plural(n, "sousto", "sousta", "soust")


def goal_text(total: int) -> str:
    need = ROOM_SIZE - total % ROOM_SIZE
    return f"Do nové komůrky {remains(need).lower()} {crumbs_text(need)}"


def ants_text(n: int) -> str:
    return plural(n, "mravenec", "mravenci", "mravenců")


def leaving_text(left: int, minutes: int) -> str:
    who = "Poslední mravenec" if left == 1 else f"{ants_text(left)}, další"
    return f"{who} odejde za {minutes} min"


def pause_text(left: int) -> str:
    return f"Pauza, {'čekají' if 2 <= left <= 4 else 'čeká'} {ants_text(left)}"


HELD_TEXT = "Rozděleno, mravenci počkají o 5 minut déle"


def carried_text(event: Carried, total: int) -> str:
    if event.room is not None:
        return f"Nová komůrka, mravenci v ní našli {FINDS[event.room % len(FINDS)][1]}"
    home = "Sousto je doma" if event.count == 1 else f"{crumbs_text(event.count)} jsou doma" \
        if event.count <= 4 else f"{crumbs_text(event.count)} je doma"
    if event.back:
        home += " a mravenci jsou zpátky"
    return f"{home}. {goal_text(total)}"


def nest_text(total: int) -> str:
    return (f"{crumbs_text(total)}, "
            + plural(total // ROOM_SIZE, "hotová komůrka", "hotové komůrky", "hotových komůrek"))


def room_title(room: Room) -> str:
    return (f"Komůrka {room.index + 1}: {FINDS[room.find][0]}" if room.full
            else f"Rozestavěná komůrka, {room.size} z {ROOM_SIZE}")


class AntsMode(GameMode):
    id = "ants"
    name = "Mravenci"
    icon = "cookie"
    summary = "Počítá se každý dokončený úkol. Když teď nejde dokončit nic celé, ukousneš si kousek."
    rules = (
        "Každý dokončený úkol i podúkol je jedno sousto. Je jedno, který a kde ho odškrtneš.",
        "Když teď nejde dokončit nic celé, ukousni z úkolu jednu malou věc. Zbytek počká.",
        "Deset soust je nová komůrka a v ní nález. Nic se neztrácí, ani když týden vynecháš.",
        "Když začneš pracovat, čeká u sušenky pět mravenců a každých pět minut jeden odejde. "
        "Rozdělení úkolu je jednou zdrží, hotová věc přivede zpátky všechny.",
    )

    def parse(self, data):
        return parse_state(data)

    def dump(self, state):
        return dump_state(state)

    def started(self, state, now):
        # co se dokončilo před zapnutím (nebo během pauzy), se nepočítá
        return replace(state, since=now.replace(microsecond=0))

    def stopped(self, state, now):
        return stop(state, now)

    def settle(self, state, tree, now, seen_done):
        return settle_tree(state, tree, now, seen_done)


MODE = AntsMode()
