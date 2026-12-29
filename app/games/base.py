"""Společný základ herních režimů – čistá logika bez Qt.

Režim (`GameMode`) je sada pravidel nad stromem úkolů. Nový režim = podtřída
v novém modulu + záznam v `games.MODES` (a panel v `app/gameui`). Na Androidu je
totéž v `data/GameMode.kt` a pravidla se musí chovat stejně.

Dokončení se pozná ze stromu (`settle`), ne z místa, kde se stalo – funguje
tedy zaškrtávátko, detail, paleta, telefon i zápis přes MCP. Stejně tak undo.
"""

from __future__ import annotations

from datetime import datetime

from ..storage import parse_dt


class GameMode:
    """Jeden herní režim. Stav je neměnný objekt, který zná jen režim sám."""

    id = ""                       # klíč v `_game.yaml`, už se nemění
    name = ""
    icon = "axe"
    summary = ""                  # jedna věta do nastavení
    rules: tuple[str, ...] = ()

    def parse(self, data: dict):
        """Stav z oddílu souboru; co nejde přečíst, má výchozí hodnotu."""
        raise NotImplementedError

    def dump(self, state) -> dict:
        raise NotImplementedError

    def started(self, state, now: datetime):
        """Režim se zapíná (poprvé i po pauze)."""
        return state

    def stopped(self, state, now: datetime):
        """Režim se vypíná; vypnutý režim stojí a nic se mu neděje."""
        return state

    def settle(self, state, tree, now: datetime, seen_done: set[str]):
        """Srovná stav se stromem. Volá se po každé změně stromu.

        `tree` má `roots`, `all_nodes()` a `node_by_id()` (tedy `Workspace`).
        `seen_done` drží id, která tahle instance opravdu viděla hotová: bez něj
        by strom, který ještě nestihl načíst cizí změny (synchronizace přes
        Disk), vypadal jako vrácení dokončeného úkolu.

        Vrací (stav, událost pro hlášku nebo None).
        """
        return state, None


# ----------------------------------------------------------------------------
# Úkoly
# ----------------------------------------------------------------------------
def is_done(node) -> bool:
    return node.meta.get("_status") == "done"


def is_workable(node) -> bool:
    """Dá se na úkolu teď pracovat (ne čekající, blokovaný ani odložený)?"""
    return node.meta.get("_status") in ("todo", "in_progress") or node.snooze_elapsed()


def created_at(node) -> datetime | None:
    return parse_dt(node.meta.get("_created"))


# ----------------------------------------------------------------------------
# Hodnoty ze souboru a texty
# ----------------------------------------------------------------------------
def as_int(value) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def plural(n: int, one: str, few: str, many: str) -> str:
    return f"{n} {one if n == 1 else few if 2 <= n <= 4 else many}"


def remains(n: int) -> str:
    """„Zbývají“ se 2 až 4, jinak „Zbývá“."""
    return "Zbývají" if 2 <= n <= 4 else "Zbývá"


def age_text(node, now: datetime) -> str:
    """„Čeká 6 týdnů“ ("" = kratší než týden nebo neznámé stáří)."""
    created = created_at(node)
    weeks = (now - created).days // 7 if created is not None else 0
    return "Čeká " + plural(weeks, "týden", "týdny", "týdnů") if weeks > 0 else ""
