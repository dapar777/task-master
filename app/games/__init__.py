"""Herní režimy: seznam a soubor `_game.yaml`, ve kterém žije jejich stav.

Zapnutý je vždy nejvýš jeden režim (`_mode`), každý má v souboru vlastní oddíl
a ten vypnutých zůstává. Oddíly, kterým tahle verze nerozumí, se při zápisu
zachovají – telefon a desktop nemusí umět stejné hry.

Soubor je v kořeni prostoru, sdílený s Androidem (`format/GameYaml.kt`).
Záměrně to není klíč v `_state.yaml`: Android svou kopii `_state.yaml` na Disk
jen posílá a nestahuje, takže by hru přepisoval starým obsahem.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from . import ants, block
from .base import GameMode

GAME_FILE = "_game.yaml"

#: režimy v pořadí, v jakém se nabízejí
MODES: tuple[GameMode, ...] = (ants.MODE, block.MODE)
BY_ID: dict[str, GameMode] = {m.id: m for m in MODES}


@dataclass(frozen=True)
class GameFile:
    """Obsah `_game.yaml`: zapnutý režim a stavy všech režimů."""
    mode: str = ""                                   # "" = vypnuto
    states: dict[str, Any] = field(default_factory=dict)
    extra: dict[str, Any] = field(default_factory=dict)  # cizí klíče beze změny

    def state(self, mode_id: str):
        if mode_id in self.states:
            return self.states[mode_id]
        return BY_ID[mode_id].parse({})


def parse_file(data) -> GameFile:
    if not isinstance(data, dict):
        return GameFile()
    data = dict(data)
    if "_mode" not in data and "_on" in data:
        # 0.9.0-beta8: jediná hra Špalek, její klíče přímo v kořeni souboru
        on = data.pop("_on") is True
        old = {k: data.pop(k) for k in ("_current", "_stock", "_day", "_credited") if k in data}
        if not on:
            old["_day"] = ""
        data = {"_mode": block.MODE.id if on else "", block.MODE.id: old, **data}
    mode = str(data.pop("_mode", "") or "")
    states = {}
    for m in MODES:
        section = data.pop(m.id, None)
        if isinstance(section, dict):
            states[m.id] = m.parse(section)
    return GameFile(mode, states, data)


def dump_file(f: GameFile) -> dict:
    out: dict[str, Any] = {"_mode": f.mode}
    for m in MODES:
        if m.id in f.states:
            out[m.id] = m.dump(f.states[m.id])
    out.update(f.extra)
    return out


class GameStore:
    """Stav her v prostoru. Soubor se čte znovu, jen když se změnil (může ho
    přepsat telefon přes synchronizaci)."""

    def __init__(self, root: Path):
        self.path = Path(root) / GAME_FILE
        self._stamp: tuple | None = None
        self._file = GameFile()
        self.seen_done: set[str] = set()

    def _file_stamp(self) -> tuple | None:
        try:
            st = self.path.stat()
            return st.st_mtime_ns, st.st_size
        except OSError:
            return None

    @property
    def file(self) -> GameFile:
        stamp = self._file_stamp()
        if stamp is not None and stamp != self._stamp:
            try:
                data = yaml.safe_load(self.path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, yaml.YAMLError):
                return self._file  # rozepsaný soubor: zkusí se příště
            self._file = parse_file(data)
            self._stamp = stamp
        return self._file

    @property
    def mode(self) -> GameMode | None:
        """Zapnutý režim (None = vypnuto, nebo režim, který tahle verze neumí)."""
        return BY_ID.get(self.file.mode)

    @property
    def state(self):
        """Stav zapnutého režimu."""
        m = self.mode
        return self.file.state(m.id) if m is not None else None

    def _save_file(self, f: GameFile) -> None:
        if f == self.file:
            return
        self._file = f
        try:
            with open(self.path, "w", encoding="utf-8") as fh:
                yaml.safe_dump(dump_file(f), fh, allow_unicode=True, sort_keys=False)
        except OSError:
            return  # hra není kritická, nesmí shodit práci s úkoly
        self._stamp = self._file_stamp()

    def save(self, state) -> None:
        """Uloží nový stav zapnutého režimu."""
        m = self.mode
        if m is not None:
            self._save_file(replace(self.file, states={**self.file.states, m.id: state}))

    def select(self, mode_id: str, now: datetime) -> None:
        """Přepne režim ("" = vypnout). Stav vypínaného se zmrazí a počká."""
        f = self.file
        if mode_id == f.mode or (mode_id and mode_id not in BY_ID):
            return
        states = dict(f.states)
        if f.mode in BY_ID:
            states[f.mode] = BY_ID[f.mode].stopped(f.state(f.mode), now)
        if mode_id:
            states[mode_id] = BY_ID[mode_id].started(f.state(mode_id), now)
        self.seen_done.clear()
        self._save_file(replace(f, mode=mode_id, states=states))

    def settle(self, tree, now: datetime):
        """Srovná zapnutý režim se stromem; vrací událost pro hlášku, nebo None."""
        m = self.mode
        if m is None:
            return None
        state, event = m.settle(self.state, tree, now, self.seen_done)
        self.save(state)
        return event
