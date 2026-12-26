"""Herní mód Špalek: pravidla (app/game.py) a průchod hlavním oknem.

Hlídá hlavně to, co by se tiše rozbilo: polínka se počítají až za celý úkol,
undo je vrátí, dokončení se pozná odkudkoli a rozdělaná synchronizace přes
Disk nevypadá jako vrácený úkol.
"""
import atexit
import os
import shutil
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QSettings  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton  # noqa: E402

app = QApplication.instance() or QApplication([])

tmp = Path(tempfile.mkdtemp(prefix="tm_game_"))
atexit.register(lambda: shutil.rmtree(tmp, ignore_errors=True))

from app import game  # noqa: E402
from app.constants import APP_NAME, ORG_NAME  # noqa: E402
from app.storage import Workspace  # noqa: E402

fails = []


def check(label, cond):
    print(("  OK   " if cond else "  FAIL ") + label)
    if not cond:
        fails.append(label)


D = date(2026, 12, 26)
NOW = datetime(2026, 12, 26, 12, 0)


def days(n):
    return D + timedelta(days=n)


print("1) Zásoba a vypínač")
off = game.GameState()
on = game.switched(off, True, D)
check("výchozí stav je vypnuto a bez zásoby", not off.on and off.stock_on(D) == 0)
s = game.replace(on, stock=6)
check("každý den shoří jedno polínko", [s.stock_on(days(i)) for i in (0, 1, 5, 6, 9)] == [6, 5, 1, 0, 0])
frozen = game.switched(s, False, days(2))
check("vypnutá hra stojí", frozen.stock == 4 and frozen.stock_on(days(30)) == 4)
check("po zapnutí hoří dál od dneška", game.switched(frozen, True, days(30)).stock_on(days(31)) == 3)
check("hodiny posunuté zpět nic nepřidají", s.at(days(-3)).stock_on(D) == 6)
check("vrácení stojí jedno polínko", game.given_back(game.put(s, "x"), days(1)) ==
      game.GameState(True, "", 4, days(1)))
check("vrácení bez zásoby nejde do mínusu", game.given_back(on, D).stock == 0)
full = game.GameState(True, "a", 3, D, (game.Credit("b", 2, D),))
check("zápis a načtení stavu", game.parse_state(game.dump_state(full)) == full)
check("poškozená data = výchozí hodnoty",
      game.parse_state({"_on": "ano", "_stock": "x", "_day": 5, "_credited": [1, {"_id": "a"}]}) == game.GameState()
      and game.parse_state(None) == game.GameState())

print("2) Úkoly a kroky")
ws = Workspace(tmp / "rules")
sec = ws.create_root("TODO")


def task(parent, title, status="todo", age=0):
    n = ws.create_child_of(parent, title)
    n.meta["_created"] = (NOW - timedelta(days=age)).isoformat(timespec="seconds")
    n.meta["_status"] = status
    n.save_meta()
    return n


fresh = task(sec, "Čerstvý", age=3)
old = task(sec, "Starý", age=40)
waiting = task(sec, "Čeká na někoho", "waiting", age=90)
check("nový úkol se ptá na 15 minut", game.how_to_put(fresh, NOW) == game.PUT_ASK)
check("úkol starší než dva týdny se štípe", game.how_to_put(old, NOW) == game.PUT_SPLIT)
check("sekce se čtyřmi úkoly by na špalek ještě šla", game.how_to_put(sec, NOW) == game.PUT_READY)
for i in range(3):
    task(sec, f"Další {i}", age=1)
check("víc než 5 nedokončených kroků je moc", game.how_to_put(sec, NOW) == game.PUT_TOO_BIG)
check("nabízí se nejdéle čekající, na kterém se dá pracovat", game.suggest(ws.roots, NOW) is old)
flat = Workspace(tmp / "flat")
r1 = flat.create_root("_INBOX")
r2 = flat.create_root("Kořenový úkol")
check("bez zanoření se nabízejí kořeny, sekce s podtržítkem ne", game.suggest(flat.roots, NOW) is r2)

k = [task(old, f"Krok {i}") for i in range(3)]
check("kroky jsou v pořadí stromu", game.steps(old) == k)
check("rozdělený úkol nese polínka jen za hotové kroky", game.logs_for(old) == 0)
check("nerozdělený úkol nese jedno", game.logs_for(fresh) == 1)
sub = [task(k[1], "Půlka A"), task(k[1], "Půlka B")]
check("rozštípnutý krok nahradí jeho části", game.steps(old) == [k[0], *sub, k[2]])
k[0].meta["_status"] = sub[0].meta["_status"] = "done"
check("část kroku nezavře nic dalšího", game.closing_chain(sub[0], old) == [sub[0]])
check("poslední část zavře i svůj krok", game.closing_chain(sub[1], old) == [sub[1], k[1]])
k[2].meta["_status"] = "done"
check("poslední krok zavře celý úkol", game.closing_chain(sub[1], old) == [sub[1], k[1], old])
k[1].meta["_status"] = "done"
check("vrácený krok otevře i rozštípnutého rodiče", game.opening_chain(sub[0], old) == [sub[0], k[1]])
check("výřez kroků drží aktuální na očích",
      game.visible_window([True] * 5 + [False] * 5) == (4, 10)
      and game.visible_window([False] * 4) == (0, 4) and game.visible_window([True] * 8) == (2, 8))

print("3) Srovnání se stromem")
by = ws.node_by_id
for n in (old, *k, *sub):
    n.meta["_status"] = "done"
seen = set()
st0 = game.GameState(True, old.task_id, 2, D)
st1, fin = game.settle_tree(st0, by, days(1), seen)
check("hotový úkol se započítá: 2 - 1 (den) + 4 kroky",
      st1.stock == 5 and st1.current == "" and fin.logs == 4 and fin.title == "Starý")
check("podruhé už ne", game.settle_tree(st1, by, days(1), seen) == (st1, None))
old.meta["_status"] = "todo"
st2, fin = game.settle_tree(st1, by, days(1), seen)
check("undo vrátí polínka i úkol na špalek", st2.stock == 1 and st2.current == old.task_id
      and st2.credited == () and fin is None)
st3, _ = game.settle_tree(st1, by, days(1), set())
check("strom, který úkol hotový ještě neviděl, nic nevrací (synchronizace)", st3 == st1)
old.meta["_status"] = "done"
seen = set()
late, _ = game.settle_tree(st1, by, days(3), seen)
old.meta["_status"] = "todo"
late, _ = game.settle_tree(late, by, days(3), seen)
check("vrácení po dnech polínka vezme, na špalek už ho nedá", late.current == "" and late.stock == 0)
check("chybějící úkol se nechá být", game.settle_tree(st0, lambda _i: None, days(1), seen) == (st0, None))
check("vypnutá hra nic nepočítá",
      game.settle_tree(game.switched(st0, False, D), by, D, set())[1] is None)

print("4) Texty")
check("skloňování", [game.stock_text(i) for i in (0, 1, 3, 5)] ==
      ["Bez zásoby", "Zásoba na 1 den", "Zásoba na 3 dny", "Zásoba na 5 dní"]
      and game.remaining_text(1) == "Zbývá 1 krok" and game.remaining_text(3) == "Zbývají 3 kroky"
      and game.remaining_text(5) == "Zbývá 5 kroků")
check("stáří", game.age_text(waiting, NOW) == "Čeká 12 týdnů" and game.age_text(fresh, NOW) == "")

# --- okno: MainWindow čte QSettings(ORG_NAME, APP_NAME) natvrdo – přesměruj a vrať
KEYS = ("workspace", "view_mode", "mail_interval_min", "theme")
_s = QSettings(ORG_NAME, APP_NAME)
_orig = {key: _s.value(key) for key in KEYS}


def _restore_settings():
    q = QSettings(ORG_NAME, APP_NAME)
    for key, v in _orig.items():
        if v is None:
            q.remove(key)
        else:
            q.setValue(key, v)
    q.sync()


atexit.register(_restore_settings)
root = tmp / "win"
_s.setValue("workspace", str(root))
_s.setValue("view_mode", "tree")
_s.setValue("mail_interval_min", 0)
_s.setValue("theme", "light")
_s.sync()

w0 = Workspace(root)
todo = w0.create_root("TODO")
big = w0.create_child_of(todo, "Deep link")
big.meta["_created"] = (datetime.now() - timedelta(days=43)).isoformat(timespec="seconds")
big.meta["_priority"] = 8
big.save_meta()
small = w0.create_child_of(todo, "Zavolat")
other = w0.create_child_of(todo, "Něco jiného")

from app import mailimport, theme  # noqa: E402

mailimport._cred_read = lambda: None

import app.mainwindow as mw  # noqa: E402
from app.gamepanel import SplitDialog  # noqa: E402

theme.apply(app, "light", zoom=1.0)
win = mw.MainWindow()
win.resize(1200, 760)
win.show()
QTest.qWaitForWindowExposed(win)
app.processEvents()
store = win.game_store


def node(n):
    return win.workspace.node_by_id(n.task_id)


def settle():
    app.processEvents()
    QTest.qWait(20)


print("5) Okno: vypnuto, zapnutí")
check("výchozí stav: panel není vidět a v prostoru nic nevzniklo",
      not win.game_panel.isVisible() and not (root / game.GAME_FILE).exists())
check("příkazy hry nejsou v menu", not win.act["game.put"].isVisible())
win._game_put("")
check("příkaz bez hry jen poradí", "vypnutý" in win.status.currentMessage())
win.act["game.toggle"].setChecked(True)
settle()
check("zapnutí ukáže panel a příkazy", win.game_panel.isVisible() and win.act["game.put"].isVisible()
      and (root / game.GAME_FILE).exists())
check("prázdný špalek nabízí nejstarší úkol", win.game_panel._view.hint_title == "Deep link")

print("6) Štípání")
dlg = SplitDialog("Úkol", "", win)
check("bez dvou kroků to nejde", not dlg.ok.isEnabled())
dlg.edits[0].setText("Jedna")
dlg.edits[1].setText("  ")
check("mezery se nepočítají", not dlg.ok.isEnabled() and dlg.ok.text() == "Napiš aspoň 2 kroky")
dlg.edits[2].setText("Dvě")
check("dva kroky stačí", dlg.ok.isEnabled() and dlg.ok.text() == "Naštípat na 2 kroky"
      and dlg.titles() == ["Jedna", "Dvě"])
dlg.deleteLater()

asked = []
SplitDialog.get = staticmethod(lambda parent, title, why="": asked.append((title, why)) or None)
win._game_put(big.task_id)
check("starý úkol se štípe bez ptaní", asked and asked[0][0] == "Deep link" and "Čeká 6 týdnů" in asked[0][1])
check("zrušené štípání nic nezmění", not store.state.current and not node(big).children)
SplitDialog.get = staticmethod(lambda parent, title, why="": ["Navrhnout", "Přidat", "Vyzkoušet"])
win._game_put(big.task_id)
settle()
kids = game.steps(node(big))
check("kroky jsou skutečné podúkoly v pořadí", [n.title for n in kids] == ["Navrhnout", "Přidat", "Vyzkoušet"])
check("a dědí prioritu", all(n.meta["_priority"] == 8 for n in kids))
check("úkol je na špalku", store.state.current == big.task_id and win.game_panel._view.busy)
win._game_put(small.task_id)
check("druhý úkol se na špalek nevejde", store.state.current == big.task_id
      and "Na špalku už je" in win.status.currentMessage())

print("7) Kroky")
win.game_panel.checks[kids[0].task_id].click()
settle()
v = win.game_panel._view
check("hotový krok čeká u hranice", v.pending == 1 and v.stock == 0 and v.pieces == 2
      and node(kids[0]).meta["_status"] == "done")
win.game_panel.checks[kids[0].task_id].click()
settle()
check("krok jde vrátit", node(kids[0]).meta["_status"] == "todo" and win.game_panel._view.pending == 0)
win.game_panel.checks[kids[0].task_id].click()
settle()
SplitDialog.get = staticmethod(lambda parent, title, why="": ["Půlka A", "Půlka B"])
win.act["game.split"].trigger()
settle()
check("rozštípne se právě dělaný krok",
      [n.title for n in game.steps(node(big))] == ["Navrhnout", "Půlka A", "Půlka B", "Vyzkoušet"])
win._apply_status_to([node(small)], "done")
settle()
check("úkol mimo špalek polínka nedá", store.state.stock_on(date.today()) == 0
      and "mimo špalek" in win.status.currentMessage())
for n in game.steps(node(big))[1:]:
    win.game_panel.checks[n.task_id].click()
    settle()
check("poslední krok dokončí celý úkol i mezistupeň", node(big).meta["_status"] == "done"
      and node(kids[1]).meta["_status"] == "done")
check("čtyři kroky = čtyři polínka", store.state.stock_on(date.today()) == 4 and not store.state.current)
check("hláška o dokončení", "+4 polínka" in win.status.currentMessage())

print("8) Undo, dokončení odjinud, vrácení")
win.act["edit.undo"].trigger()
settle()
check("undo vrátí úkol na špalek a polínka vezme", store.state.current == big.task_id
      and store.state.stock_on(date.today()) == 0 and win.game_panel._view.pending == 3)
mw.QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)
win._apply_status_to([node(big)], "done")
settle()
check("dokončení ze stromu s otevřeným krokem počítá jen hotové kroky",
      store.state.stock_on(date.today()) == 3 and not store.state.current)
mw.ask_size = lambda parent, title: "whole"
win._game_put(other.task_id)
settle()
check("malý úkol jde na špalek celý", win.game_panel._view.rows[0].whole
      and win.game_panel._view.title == "Něco jiného")
mw.confirm_return = lambda *a: False
win.act["game.back"].trigger()
check("rozmyšlené vrácení nic nestojí", store.state.current == other.task_id)
mw.confirm_return = lambda *a: True
win.game_panel.back_btn.click()
settle()
check("vrácení stojí jedno polínko", not store.state.current and store.state.stock_on(date.today()) == 2)

print("9) Sdílení s telefonem a vypnutí")
(root / game.GAME_FILE).write_text(
    f"_on: true\n_current: {other.task_id}\n_stock: 9\n_day: '{date.today().isoformat()}'\n_credited: []\n",
    encoding="utf-8")
win._populate()
check("změna z telefonu se projeví", win.game_panel._view.title == "Něco jiného" and win.game_panel._view.stock == 9)
win._save_state()
check("uložení stavu okna hru nepřepíše", store.state.stock == 9 and "_game" not in win.workspace.load_state())
for mode in ("list", "cards", "tree"):
    win._set_view_mode(mode)
    settle()
    check(f"panel je vidět v zobrazení {mode}", win.game_panel.isVisible())
win.act["view.dark_theme"].setChecked(True)
win._apply_zoom(1.5)
settle()
check("tmavé téma a zoom panel překreslí",
      win.game_panel.scene.width() == theme.px(win.game_panel.scene.WIDTH)
      and len(win.game_panel.findChildren(QPushButton)) >= 1)
win._apply_zoom(1.0)
win.act["view.dark_theme"].setChecked(False)
from app.gamepanel import GamePanel  # noqa: E402

panel = GamePanel()
panel.set_view(win.game_panel._view)
panel.resize(360, 200)
panel.show()
settle()
check("úzký panel je bez kresby, ale se zásobou", panel.width() < theme.px(panel.NARROW_BELOW) and not panel.scene_box.isVisible()
      and panel.narrow_stock.isVisible())
panel.close()
wide = win.minimumSizeHint().width()
win.game_panel.setVisible(False)
settle()
check("panel nezvětší minimální šířku okna", wide == win.minimumSizeHint().width())
win.game_panel.setVisible(True)
vals = {"theme": "light", "zoom": 1.0, "game": False}
win._apply_settings(vals)
settle()
check("vypnutí z nastavení schová panel a zásobu zmrazí", not win.game_panel.isVisible()
      and not store.state.on and store.state.stock == 9 and not win.act["game.toggle"].isChecked())
check("kroky po vypnutí zůstaly", len(game.steps(node(big))) == 4)

win.close()
print()
print("SELHALO: " + (", ".join(fails) if fails else "nic – vše prošlo"))
sys.exit(1 if fails else 0)
