"""Spustí všechny testovací sady a vypíše souhrn.

Testy jsou headless (Qt offscreen) a pracují nad dočasným workspace –
na `workspace/` ani na uložené nastavení aplikace nesahají.

Spuštění:  python tests/run_all.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

TESTS = [
    ("test_tree_state.py", "strom: sbalení, rolování, přejmenování, přesun"),
    ("test_status_focus.py", "změna stavu: výběr neskáče na první úkol"),
    ("test_reparent_rename.py", "drag & drop a F2 přes MainWindow"),
    ("test_cards_scroll.py", "Bez rušení: pohled skáče nahoru jen při odsunu aktivní karty"),
    ("test_block_siblings.py", "blokování sourozenců i s jejich podúkoly"),
    ("test_cards_recycle.py", "recyklace karet nezobrazuje zastaralý obsah"),
    ("test_load_cache.py", "cache načítání pozná změnu na disku"),
    ("test_stats.py", "statistiky: počty, odolnost, nezávislost na recyklaci"),
    ("test_dialogs_filters.py", "dialogy a uložené filtry"),
    ("test_search.py", "hledání: cesta (/), víc slov, vzory, diakritika, historie"),
    ("test_settings.py", "nastavení: jeden dialog (sekce), aplikace hodnot, přepínání z palety"),
    ("test_startup.py", "start: nedostupný prostor -> náhradní, excepthook -> crash.log + dialog"),
    ("test_mnemonics.py", "podtržítkové zkratky (&) v hlavním i kontextovém menu: jedinečné, sdílené akce, filtry"),
    ("test_undo_ops.py", "undo strukturálních operací bez snapshotu"),
    ("test_status_menu.py", "nastavení stavu z kontextového menu"),
    ("test_sequence.py", "sekvence úkolů: řetěz blokování + dialog"),
    ("test_snooze.py", "odklad: odpočet, obnovení, řazení"),
    ("test_context_key.py", "klávesa kontextového menu ve všech zobrazeních"),
    ("test_order_unique.py", "pořadí nového úkolu je globálně jedinečné (bez přepisu stromu)"),
    ("test_theme.py", "téma: barvy jen v theme.py, karty a strom v obou tématech, přepínač"),
    ("test_zoom.py", "zoom UI: px/pt/QSS, zkratky, kolečko, nastavení; tlačítko tématu v hlavičce"),
    ("test_palette.py", "příkazová paleta: úrovně, hluboké hledání, naposledy použité, úkoly, úplnost"),
    ("test_mail_import.py", "e-mail -> úkoly: parsování, sekce _INBOX, přílohy, duplicity, průchod oknem"),
    ("test_ants.py", "herní režim Mravenci: nabídka, sousta, undo, dvě zařízení, komůrky; soubor s více hrami, výběr hry"),
    ("test_game.py", "herní režim Špalek: pravidla, polínka, undo, sdílení s telefonem, průchod oknem"),
    ("test_drag_focus.py", "tažení ven z aplikace: cíl smí převzít popředí (AllowSetForegroundWindow)"),
    ("test_webeditor.py", "editor popisu Milkdown (QtWebEngine): bundle, most QWebChannel, obsah tam a zpět, změny, zdroj, téma, volba enginu a fallback"),
]


def main() -> int:
    here = Path(__file__).resolve().parent
    failed = []
    for name, desc in TESTS:
        print(f"=== {name} – {desc}")
        r = subprocess.run([sys.executable, str(here / name)])
        if r.returncode != 0:
            failed.append(name)
        print()
    if failed:
        print("SELHALO: " + ", ".join(failed))
        return 1
    print(f"Vše prošlo ({len(TESTS)} sady).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
