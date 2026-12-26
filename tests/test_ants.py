"""Herní režim Mravenci (app/games/ants.py), soubor `_game.yaml` s víc režimy
a výběr hry v okně.

Hlídá hlavně: na kartě je vybraný úkol, jinak nejvrchnější v zobrazení (ve
stromu nejvrchnější list); počítá se každé dokončení právě jednou (i po přepsání
souboru z telefonu), undo sousto vezme, pozdější vrácení ne.
"""
import atexit
import os
import shutil
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml  # noqa: E402
from PySide6.QtCore import QSettings, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402

app = QApplication.instance() or QApplication([])

tmp = Path(tempfile.mkdtemp(prefix="tm_ants_"))
atexit.register(lambda: shutil.rmtree(tmp, ignore_errors=True))

from app import games  # noqa: E402
from app.constants import APP_NAME, ORG_NAME  # noqa: E402
from app.games import ants, block  # noqa: E402
from app.storage import Workspace  # noqa: E402

fails = []


def check(label, cond):
    print(("  OK   " if cond else "  FAIL ") + label)
    if not cond:
        fails.append(label)


NOW = datetime(2026, 12, 26, 12, 0)


def at(minutes=0, days=0):
    return NOW + timedelta(minutes=minutes, days=days)


def new_ws(name):
    return Workspace(tmp / name)


def task(ws, parent, title, age=0, status="todo"):
    n = ws.create_child_of(parent, title) if parent is not None else ws.create_root(title)
    n.meta["_created"] = (NOW - timedelta(days=age)).isoformat(timespec="seconds")
    n.meta["_status"] = status
    return n


def done(node, when):
    node.meta["_status"] = "done"
    node.meta["_completed"] = when.isoformat(timespec="seconds")


def undone(node, status="todo"):
    node.meta["_status"] = status
    node.meta.pop("_completed", None)


def strom(ws, sbalene=()):
    """Úkoly tak, jak stojí ve stromu (`sbalene` = větve bez podúkolů)."""
    out = []

    def walk(n):
        out.append(n)
        if n not in sbalene:
            for k in sorted(n.children, key=lambda x: x.order):
                walk(k)
    for r in sorted(ws.roots, key=lambda x: x.order):
        walk(r)
    return out


print("1) Který úkol je na kartě")
ws = new_ws("card")
S = ants.AntsState(since=at(-60))
todo = task(ws, None, "TODO", 90)
cek = task(ws, todo, "Čeká na někoho", 80, "waiting")
kurz = task(ws, todo, "Kurz", 22)
l1, l2 = task(ws, kurz, "Lekce 1", 22), task(ws, kurz, "Lekce 2", 22)
wf = task(ws, todo, "Workflow", 90)
inbox = task(ws, None, "_INBOX", 90)
rano = task(ws, inbox, "Ráno", 0)
vse = strom(ws)
check("nic vybraného: nejvrchnější list, na kterém se dá pracovat", ants.on_card(S, None, vse) is l1)
check("rozhoduje pořadí v zobrazení, ne stáří", ants.on_card(S, None, [rano, wf, l1]) is rano)
check("vybraný úkol má přednost", ants.on_card(S, wf, vse) is wf)
check("a je tam, i když zrovna čeká", ants.on_card(S, cek, vse) is cek)
check("vybraný úkol s podúkoly je tam celý", ants.on_card(S, kurz, vse) is kurz)
v = ants.build_view(S, kurz, NOW)
check("a řekne, kolik kousků zbývá", v.kind == ants.GROUP and v.small == "TODO · zbývají 2 kousky"
      and [a for a, _t in ants.ACTIONS[v.kind]] == ["enter", "bite", "skip"] and ants.first_piece(kurz) is l1)
check("vybraná sekce = první úkol z ní", ants.on_card(S, inbox, vse) is rano)
check("sekce sama na kartu nejde", ants.is_section(todo) and ants.is_section(inbox) and not ants.is_section(wf))
check("kořenový úkol sekce není", not ants.is_section(task(new_ws("root"), None, "Koupit mléko")))
check("sbalená větev: nejvrchnější list, který je vidět", ants.on_card(S, None, strom(ws, [kurz])) is wf)
check("všechno sbalené: první úkol z nejvrchnější sekce", ants.on_card(S, None, strom(ws, [todo, inbox])) is l1)
check("podúkoly schované filtrem: úkol, který vidět je", ants.on_card(S, None, [todo, kurz]) is kurz)
check("prázdné zobrazení", ants.on_card(S, None, []) is None and ants.build_view(S, None, NOW) == ants.AntsView(0, 0))
order, cur = [], ants.on_card(S, None, vse)
for _ in range(5):
    order.append(cur.title)
    cur = ants.next_shown(cur, vse)
check("Jiný jde v zobrazení dolů a za posledním zase od začátku",
      order == ["Lekce 1", "Lekce 2", "Workflow", "Ráno", "Lekce 1"])
check("Jiný z celého úkolu přeskočí jeho vlastní kousky", ants.next_shown(kurz, vse) is wf)
check("Jiný z čekajícího jde na další pod ním", ants.next_shown(cek, vse) is l1)
zav = strom(ws, [todo, inbox])
check("Jiný funguje i se sbalenými sekcemi", ants.next_shown(l1, zav) is rano and ants.next_shown(rano, zav) is l1)
v = ants.build_view(S, wf, NOW)
check("celý úkol: kde je a jak dlouho čeká", v.kind == ants.WHOLE and v.small == "TODO · čeká 12 týdnů" and v.bites == 0)
kus = task(ws, wf, "Kousek", 0)
v = ants.build_view(S, kus, NOW)
check("čerstvý kousek", v.kind == ants.BITE and v.small == "Kousek z: Workflow" and v.bites == 1)

print("2) Počítání soust")
seen = set()
done(kus, at(1))
s, ev = ants.settle_tree(S, ws, at(1), seen)
check("kousek je sousto", s.total == 1 and ev == ants.Carried(1) and s.crumbs[0].title == "Kousek" and s.today(NOW) == 1)
v = ants.build_view(s, ants.on_card(s, kus, vse), at(1))
check("po kousku je na kartě zbytek téhož úkolu", v.task_id == wf.task_id and v.kind == ants.REST and v.bites == 1)
check("dávno hotový vybraný úkol nic neznamená", ants.on_card(S, kus, vse) is l1)
check("podruhé už se nic nepočítá", ants.settle_tree(s, ws, at(2), seen) == (s, None))
undone(kus)
u, ev = ants.settle_tree(s, ws, at(2), seen)
check("undo sousto vezme a vybraný kousek je zpátky na kartě", u.total == 0 and u.crumbs == () and ev is None
      and ants.on_card(u, kus, vse) is kus)
u2, _ = ants.settle_tree(s, ws, at(2), set())
check("strom, který kousek hotový ještě neviděl, nic nebere (synchronizace)", u2 == s)
done(kus, at(1))
u3, _ = ants.settle_tree(s, ws, at(3), seen)
check("a po stažení se nic nezdvojí", u3 == s)
done(l2, at(4))
s, _ = ants.settle_tree(s, ws, at(4), seen)
check("za posledním kouskem je na řadě první, který zbývá", s.total == 2 and ants.on_card(s, l2, vse) is l1)
undone(l2)
later, ev = ants.settle_tree(s, ws, at(0, 1), seen)
check("vrácení až další den sousto nechá", later.total == 2 and ev is None)
done(l1, at(4, 1))
later, _ = ants.settle_tree(later, ws, at(4, 1), seen)
check("po kousku je na řadě další pod ním", later.total == 3 and ants.on_card(later, l1, vse) is l2)
done(l2, at(5, 1))
later, ev = ants.settle_tree(later, ws, at(5, 1), seen)
check("a nové dokončení přinese další sousto", later.total == 4 and ev.count == 1)
check("když kousky dojdou, zbývá celý úkol", ants.on_card(later, l2, vse) is kurz)
done(kurz, at(6, 1))
later, _ = ants.settle_tree(later, ws, at(6, 1), seen)
check("po celém úkolu ze sekce platí nejvrchnější v zobrazení", ants.on_card(later, kurz, vse) is wf)
old = task(ws, todo, "Hotové dávno", 30)
done(old, at(-600))
check("co bylo hotové před zapnutím, se nepočítá", ants.settle_tree(later, ws, at(6, 1), seen) == (later, None))
bez = task(ws, todo, "Bez času dokončení")
bez.meta.update(_status="done", _modified=at(7).isoformat(timespec="seconds"))
b1, _ = ants.settle_tree(S, ws, at(8), set())
bez.meta["_modified"] = at(9).isoformat(timespec="seconds")
check("bez času dokončení stačí poslední změna, ale jen jednou",
      any(c.title == "Bez času dokončení" for c in b1.crumbs) and ants.settle_tree(b1, ws, at(9), set())[1] is None)

print("3) Dvě zařízení")
ws = new_ws("sync")
todo = task(ws, None, "TODO", 9)
a, b, c = (task(ws, todo, t, 5) for t in "ABC")
start = ants.AntsState(since=at(0))
done(a, at(1))
done(b, at(2))
phone, _ = ants.settle_tree(start, ws, at(3), set())        # telefon vidí A i B
undone(a)
desktop, _ = ants.settle_tree(start, ws, at(3), set())      # desktop zatím jen B
done(a, at(1))
merged, ev = ants.settle_tree(desktop, ws, at(4), set())    # jeho soubor přepsal telefonní
check("přepsaný soubor se dožene, nic se neztratí", merged.total == 2 and ev.count == 1)
check("a obě zařízení dojdou ke stejnému výsledku", merged.crumbs == phone.crumbs and merged.total == phone.total)
old_file = ants.parse_state({"_since": NOW.isoformat(), "_total": 2, "_offer": a.task_id})
check("dřívější nabídka v souboru nevadí a dál se nezapisuje", old_file == ants.AntsState(NOW, 2)
      and "_offer" not in ants.dump_state(old_file))

print("4) Komůrky")
ws = new_ws("rooms")
big = task(ws, None, "Velký úkol", 3)
kids = [task(ws, big, f"Krok {i}", 1) for i in range(12)]
s, seen = ants.AntsState(since=at(0)), set()
events = []
for i, k in enumerate(kids):
    done(k, at(i + 1))
    s, ev = ants.settle_tree(s, ws, at(i + 1), seen)
    events.append(ev.room)
check("desáté sousto dostaví komůrku", events == [None] * 9 + [0] + [None] * 2)
r = ants.rooms(s)
check("komůrky drží názvy od nejstaršího", [len(x.crumbs) for x in r] == [10, 2]
      and r[0].crumbs[0].title == "Krok 0" and r[1].crumbs[1].title == "Krok 11" and r[0].full and not r[1].full)
check("popisky komůrek", ants.room_title(r[0]) == "Komůrka 1: žalud"
      and ants.room_title(r[1]) == "Rozestavěná komůrka, 2 z 10" and ants.nest_text(12) == "12 soust, 1 hotová komůrka")
many = [task(ws, big, f"Další {i}", 1) for i in range(120)]
for k in many:
    done(k, at(30))
s2, ev = ants.settle_tree(s, ws, at(31), seen)
check("hromadné dokončení se započítá celé", s2.total == 132 and ev.count == 120 and ev.room == 12)
check("názvů se pamatuje sto", len(s2.crumbs) == ants.CRUMBS_MAX)
check("zapomenutá sousta se nezapočítají znovu", ants.settle_tree(s2, ws, at(32), seen) == (s2, None))
r = ants.rooms(s2)
check("dávné komůrky zůstanou i bez názvů", len(r) == 14 and r[0].size == 10 and not r[0].crumbs
      and len(r[3].crumbs) == 8 and len(r[13].crumbs) == 2)
check("nálezů je stejně jako kreseb", len(ants.FINDS) == 8)

print("5) Texty")
check("skloňování", [ants.goal_text(t) for t in (0, 6, 9)] == [
    "Do nové komůrky zbývá 10 soust", "Do nové komůrky zbývají 4 sousta", "Do nové komůrky zbývá 1 sousto"])
check("hlášky", ants.carried_text(ants.Carried(1), 7) == "Sousto je doma. Do nové komůrky zbývají 3 sousta"
      and ants.carried_text(ants.Carried(3), 7).startswith("3 sousta jsou doma")
      and ants.carried_text(ants.Carried(1, 3), 40) == "Nová komůrka, mravenci v ní našli kuličku")

print("6) Soubor s více režimy")
f = games.GameFile("ants", {"ants": s, "block": block.BlockState("x", 4)}, {"kocour": {"_x": 1}})
back = games.parse_file(yaml.safe_load(yaml.safe_dump(games.dump_file(f), allow_unicode=True)))
check("zápis a načtení", back == f)
check("cizí režim se zachová", games.dump_file(back)["kocour"] == {"_x": 1})
old_on = games.parse_file({"_on": True, "_current": "u1", "_stock": 3, "_day": "2026-12-26", "_credited": []})
check("soubor z beta8 se převede", old_on.mode == "block" and old_on.state("block").stock == 3
      and old_on.state("block").current == "u1" and old_on.extra == {})
old_off = games.parse_file({"_on": False, "_stock": 3, "_day": "2026-12-20"})
check("vypnutý Špalek z beta8 zůstane zmrazený", old_off.mode == "" and old_off.state("block").stock_on(NOW.date()) == 3)
check("nesmysly nevadí", games.parse_file(["a"]) == games.GameFile() and ants.parse_state({"_crumbs": [1, {"_id": "a"}],
      "_total": "x", "_since": 5}) == ants.AntsState())
store = games.GameStore(tmp)
store.path.write_text("_mode: budoucnost\nbudoucnost:\n  _a: 1\n", encoding="utf-8")
check("neznámý zapnutý režim = nic se neděje a soubor se nemění", store.mode is None
      and store.settle(ws, NOW) is None and "budoucnost" in store.path.read_text(encoding="utf-8"))
store.select("ants", NOW)
data = yaml.safe_load(store.path.read_text(encoding="utf-8"))
check("přepnutí cizí oddíl nezahodí", data["_mode"] == "ants" and data["budoucnost"] == {"_a": 1})
store.save(ants.replace(store.state, total=7))
store.select("block", at(1))
store.select("ants", at(60))
check("každý režim si svůj stav nechá, začátek počítání se posune",
      store.state.total == 7 and store.state.since == at(60))

# --- okno: MainWindow čte QSettings(ORG_NAME, APP_NAME) natvrdo – přesměruj a vrať
KEYS = ("workspace", "view_mode", "mail_interval_min", "theme")
_s = QSettings(ORG_NAME, APP_NAME)
_orig = {key: _s.value(key) for key in KEYS}


def _restore_settings():
    q = QSettings(ORG_NAME, APP_NAME)
    for key, val in _orig.items():
        if val is None:
            q.remove(key)
        else:
            q.setValue(key, val)
    q.sync()


atexit.register(_restore_settings)
root = tmp / "win"
for key, val in (("workspace", str(root)), ("view_mode", "tree"), ("mail_interval_min", 0), ("theme", "light")):
    _s.setValue(key, val)
_s.sync()

w0 = Workspace(root)
todo = w0.create_root("TODO")
big = w0.create_child_of(todo, "Deep link")
big.meta["_created"] = (datetime.now() - timedelta(days=43)).isoformat(timespec="seconds")
big.meta["_priority"] = 8
big.save_meta()
other = w0.create_child_of(todo, "Zavolat")

from app import mailimport, theme  # noqa: E402

mailimport._cred_read = lambda: None

import app.mainwindow as mw  # noqa: E402
from app.gameui import ants as ui  # noqa: E402

theme.apply(app, "light", zoom=1.0)
ui.AntScene.WALK_MS = 60
win = mw.MainWindow()
win.resize(1200, 760)
win.show()
QTest.qWaitForWindowExposed(win)
app.processEvents()
host, ctl = win.games, win.games.controllers["ants"]


def node(n):
    return win.workspace.node_by_id(n.task_id)


def settle(ms=30):
    app.processEvents()
    QTest.qWait(ms)


print("7) Okno: výběr hry")
check("výchozí stav: žádná hra, žádný soubor", not host.isVisible() and host.mode_id == ""
      and not (root / games.GAME_FILE).exists() and not win.act["ants.bite"].isVisible())
check("nabídka Hra má všechny režimy", [win._menu_label(a) for a in win._m_game.actions()] == ["Vypnuto", "Mravenci", "Špalek"]
      and win._m_game.actions()[0].isChecked())
win._m_game.actions()[1].trigger()
settle()
p = ctl.panel
check("Mravenci ukážou panel a svoje příkazy", p.isVisible() and win.act["ants.bite"].isVisible()
      and not win.act["game.put"].isVisible() and host.mode_id == "ants")
check("nic není vybrané: nejvrchnější list stromu", win._current_node is None and p._view.title == "Deep link"
      and list(p.buttons) == ["bite", "done", "skip"])
p.buttons["skip"].click()
settle()
check("Jiný vybere další pod ním", p._view.title == "Zavolat" and win._current_node is node(other)
      and win.tree.current_node() is node(other))
p.buttons["skip"].click()
settle()
check("a za posledním zase nejvrchnější", p._view.title == "Deep link" and win._current_node is node(big))
win.tree.select_path(str(node(other).path))
settle()
check("karta jde za výběrem ve stromu", p._view.title == "Zavolat")
win.tree.select_path(str(node(todo).path))
settle()
check("vybraná sekce = první úkol z ní", p._view.title == "Deep link")

print("8) Kousnutí")
dlg = ui.BiteDialog("Deep link", win)
check("prázdný kousek nejde", not dlg.ok.isEnabled())
dlg.edit.setText("  ")
check("ani mezery", not dlg.ok.isEnabled())
dlg.ideas[1].click()
check("nápad stačí jedním klepnutím", dlg.bite() == "Zjistit, co chybí" and dlg.result() == ui.BiteDialog.DialogCode.Accepted)
dlg.deleteLater()
ui.BiteDialog.get = staticmethod(lambda parent, title: None)
p.buttons["bite"].click()
check("zrušené kousnutí nic nezmění", not node(big).children)
ui.BiteDialog.get = staticmethod(lambda parent, title: "Navrhnout tvar")
p.buttons["bite"].click()
settle()
kid = node(big).children[0]
check("kousek je obyčejný podúkol a dědí prioritu", kid.title == "Navrhnout tvar" and kid.meta["_priority"] == 8)
on_disk = yaml.safe_load((kid.path / f"{kid.path.name}.yaml").read_text(encoding="utf-8"))
check("je to skutečný podúkol: vlastní složka a metadata pod úkolem", kid.path.parent == node(big).path
      and on_disk["_id"] == kid.task_id and on_disk["_title"] == "Navrhnout tvar" and on_disk["_status"] == "todo")
check("a nově otevřený prostor ho vidí jako každý jiný",
      [n.title for r in Workspace(root).load() for n in r.iter_descendants()].count("Navrhnout tvar") == 1)
check("a je na kartě", p._view.task_id == kid.task_id and list(p.buttons) == ["done", "bite", "skip"])
p.buttons["done"].click()
settle(200)
check("hotový kousek = sousto", host.store.state.total == 1 and p._view.today == 1
      and "Sousto je doma" in win.status.currentMessage())
check("nabízí se zbytek úkolu", p._view.kind == ants.REST and p.buttons["done"].text() == "Celý je hotový")
win.act["edit.undo"].trigger()
settle(100)
check("undo sousto vezme, na kartě je úkol s otevřeným kouskem", host.store.state.total == 0
      and p._view.kind == ants.GROUP and p._view.task_id == big.task_id)
p.buttons["enter"].click()
settle()
check("Vzít první kousek ho vybere", p._view.task_id == kid.task_id and win._current_node is node(kid))
p.buttons["done"].click()
settle()
p.buttons["done"].click()
settle(100)
check("celý úkol je další sousto a na řadě je nejvrchnější", host.store.state.total == 2
      and node(big).meta["_status"] == "done" and p._view.title == "Zavolat" and win._current_node is node(other))
win._select_in_view(node(other))
settle()
ui.BiteDialog.get = staticmethod(lambda parent, title: "Najít číslo")
win.act["ants.bite"].trigger()
settle()
check("příkaz ukousne z vybraného úkolu a kousek vybere", [c.title for c in node(other).children] == ["Najít číslo"]
      and win._current_node is node(other).children[0] and p._view.title == "Najít číslo")
win.act["edit.undo"].trigger()
settle()
check("undo kousnutí vrátí na kartu původní úkol", not node(other).children and p._view.title == "Zavolat")
win.act["ants.bite"].trigger()
settle()

print("9) Komůrka a mraveniště")
host.store.save(ants.replace(host.store.state, total=9))
win._populate()
win._apply_status_to([node(other).children[0]], "done")   # odškrtnuté ve stromu, ne na kartě
settle(400)
check("desáté sousto otevře komůrku", host.store.state.total == 10 and ctl.room_dialog is not None
      and ctl.room_dialog.isVisible())
shown = []
ui.NestDialog.show_for = staticmethod(lambda parent, state: shown.append(state.total))
if ctl.room_dialog is not None:
    ctl.room_dialog.look.click()
settle()
check("Prohlédnout otevře mraveniště", shown == [10])
nest = ui.NestDialog(host.store.state, win)
nest.show()
settle()
check("mraveniště: vybraná poslední hotová komůrka", nest.view.current == 0 and nest.title.text() == "Komůrka 1: žalud"
      and nest.list.count() == 3 and nest.note.isVisible())
nest.view.pick(1)
check("výběr rozestavěné", nest.title.text() == "Rozestavěná komůrka, 0 z 10" and nest.list.count() == 0)
nest.close()

print("10) Vzhled, nastavení, vypnutí")
for mode in ("list", "cards", "tree"):
    win._set_view_mode(mode)
    settle()
    check(f"panel je vidět v zobrazení {mode}", p.isVisible())
podle = {}
prvni, druhy = win.workspace.create_child_of(node(todo), "První"), win.workspace.create_child_of(node(todo), "Druhý")
prvni.set_field("_priority", 2)
druhy.set_field("_priority", 9)
nadpis = win.workspace.create_child_of(druhy, "Druhý a půl")
nadpis.set_field("_priority", 1)
win._current_node = None
win.filter_panel.set_sort("priority", True)
for mode in ("tree", "list", "cards"):
    win._view_mode = mode
    win._current_node = None
    win._populate()
    settle()
    podle[mode] = p._view.title
check("nejvrchnější se bere podle zobrazení a řazení", podle == {"tree": "Druhý a půl", "list": "Druhý a půl",
                                                               "cards": "Druhý a půl"})
win._set_view_mode("tree")
win.filter_panel.name_edit.setText("První")
QTest.qWait(400)
settle()
check("změna filtru nabídne nejvrchnější vyhovující", p._view.title == "První")
win.filter_panel.name_edit.setText("Druhý")
QTest.qWait(400)
settle()
check("i když filtr sám označí nadřazený úkol, na kartě je nejvrchnější list",
      win._current_node is druhy and win._current_auto and p._view.title == "Druhý a půl")
row = win.tree.visualItemRect(win.tree._find_item_by_path(str(druhy.path)))
QTest.mouseClick(win.tree.viewport(), Qt.MouseButton.LeftButton, pos=row.center())
settle()
check("klepnutí na něj platí jako výběr", not win._current_auto and p._view.title == "Druhý" and p._view.kind == ants.GROUP)
win.filter_panel.name_edit.setText("")
QTest.qWait(400)
settle()
win.tree._find_item_by_path(str(node(todo).path)).setExpanded(False)
win._current_node = None
settle()
check("sbalená sekce: první úkol z ní", p._view.title != "" and p._view.task_id != todo.task_id)
win.filter_panel.set_sort("order", False)
win._set_view_mode("cards")
win._focus_task(prvni)
ui.BiteDialog.get = staticmethod(lambda parent, title: "Kousek z karet")
p.buttons["bite"].click()
settle()
check("Bez rušení: kousek se vybere", win.card_view.selected_nodes() == [prvni.children[0]] and p._view.title == "Kousek z karet")
p.buttons["done"].click()
settle(200)
check("a po něm zůstane vybraný zbytek téhož úkolu", win.card_view.selected_nodes() == [prvni]
      and p._view.task_id == prvni.task_id and p._view.kind == ants.REST)
host.store.save(ants.replace(host.store.state, total=10))
win._set_view_mode("tree")
win._focus_task(node(other))
settle()
win.act["view.dark_theme"].setChecked(True)
win._apply_zoom(1.5)
settle()
check("tmavé téma a zoom kresbu překreslí", p.scene.width() == round(364 * ui.AntScene.SCALE * 1.5) and not p.grab().isNull())
win._apply_zoom(1.0)
win.act["view.dark_theme"].setChecked(False)
box = QWidget()
panel = ui.AntsPanel(box)
panel.set_view(p._view)
box.resize(360, 200)
panel.setGeometry(0, 0, 360, 200)
box.show()
settle()
check("úzký panel je bez kresby a tlačítka se vejdou", not panel.scene.isVisible()
      and max(b.geometry().right() for b in panel.buttons.values()) < 360)
box.close()
wide = win.minimumSizeHint().width()
host.setVisible(False)
settle()
check("panel nezvětší minimální šířku okna", wide == win.minimumSizeHint().width())
host.setVisible(True)
from app.settingsdialog import SettingsDialog  # noqa: E402

sd = SettingsDialog(win, "game")
check("nastavení ukazuje zapnutou hru a její pravidla", sd.values()["game"] == "ants" and "sousto" in sd.game_rules.text())
sd.game_combo.setCurrentIndex(sd.game_combo.findData("block"))
check("pravidla se mění s výběrem", "polínko" in sd.game_rules.text())
win._apply_settings({"theme": "light", "zoom": 1.0, "game": sd.values()["game"]})
settle()
check("přepnutí hry v nastavení vymění panel i příkazy", host.mode_id == "block" and not p.isVisible()
      and host.panel.isVisible() and win.act["game.put"].isVisible() and not win.act["ants.bite"].isVisible())
sd.deleteLater()
win._apply_status_to([node(other)], "done")
settle()
win._apply_settings({"theme": "light", "zoom": 1.0, "game": ""})
settle()
check("vypnutí schová všechno", not host.isVisible() and host.mode_id == "" and win._m_game.actions()[0].isChecked())
QTest.qWait(1100)   # čas dokončení má rozlišení na sekundy
host.select("ants")
settle()
check("návrat k Mravencům: stav počkal, dokončené mezitím se nepočítá", host.store.state.total == 10)

win.close()
print()
print("SELHALO: " + (", ".join(fails) if fails else "nic – vše prošlo"))
sys.exit(1 if fails else 0)
