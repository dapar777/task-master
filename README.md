# Task Master

Desktopový **hierarchický task manager** pro Windows (Python + PySide6) s **WYSIWYG markdown editorem**.

## Funkce

- 🌳 **Hierarchické úkoly** – podúkoly se ukládají jako podsložky.
- 📝 **WYSIWYG markdown editor** – tučné, kurzíva, nadpisy, seznamy, citace, kód, odkazy; přepínání na zdrojový markdown.
- 🗂 **Ukládání na disk** ve formátu složek (viz níže), metadata v YAML.
- ⌨️ **Příkazová paleta** (`Ctrl+Shift+P`) ve stylu VS Code – **registr všech funkcí**:
  každý příkaz z menu, víceúrovňové položky (*Stav ›*, *Priorita ›*, *Odložit o ›*,
  *Řadit podle › Název › Sestupně*, *Zobrazení ›*, *Téma ›*, *Zoom ›*, *Filtr: stav /
  kategorie / tag / vlaječka / priorita ›*, *Uložené filtry ›*, *Podúkoly ›*, *Související
  úkoly ›*, *Soubory úkolu ›*), aktuální stav zaškrtnutý. Hledání na kořeni prohledává
  i listy podúrovní („sestupně" najde všechna řazení), **naposledy použité** příkazy jsou
  nahoře, `Backspace`/`Esc` vrací o úroveň výš. **Přejít na úkol** hledá v celém stromu
  podle názvu i cesty; od 3 znaků se úkoly nabízejí rovnou na kořeni, prefix `u ` hledá jen
  úkoly, prefix mezera jen příkazy. Přepínání kritérií filtru nechá paletu otevřenou.
- ✏️ **Inline přejmenování** – název se edituje přímo v položce stromu (`F2`), žádný dialog.
- 📋 **Schránka úkolů** – kopírovat / vyjmout / vložit (`Ctrl+C` / `X` / `V`) včetně celého podstromu; pravým tlačítkem kontextové menu.
- 📥 **Vložení z textu** (`Ctrl+Shift+V`) – odsazený text ze schránky se převede na strukturu úkolů; dialog se zeptá kam (pod / za aktuální / na konec).
- 📧 **Úkoly z e-mailu** (`Ctrl+Shift+M`, menu *Soubor*) – nepřečtené zprávy ze schránky (IMAP, výchozí `dapar777_taskmaster@seznam.cz`) se stanou úkoly v kořenové sekci **`_INBOX`** (založí se, když chybí): předmět = název, odesílatel + datum + text = popis (HTML se převede na markdown), **přílohy** se uloží do složky úkolu a přidají mezi odkazy. Zpráva se ve schránce označí jako přečtená; Message-ID v `_mail_id` brání duplicitám. Schránka se **kontroluje sama** (výchozí každou minutu, i po startu). Viz [Úkoly z e-mailu](#úkoly-z-e-mailu).
- ➕ **Nový úkol** (`Ctrl+N`) vzniká jako **sourozenec** aktuálního, **podúkol** (`Ctrl+Shift+N`) pod aktuálním – přes **dialog s metadaty** (i s klávesovými zkratkami `Ctrl+T` / `Ctrl+↑↓`); kategorie a priorita se **dědí** od nadřazeného úkolu. Zařazení do pořadí respektuje zobrazení:
  - **strom** – nový úkol hned **za** aktuální; podúkol **na konec** seznamu podúkolů daného úkolu (i těch neviditelných);
  - **seznam / Bez rušení** – nový úkol **pod** aktuální; podúkol **za poslední** viditelný podúkol daného úkolu, a nejsou-li žádné ve výběru, **hned nad** aktuální úkol.
  - **Dědění** – nový úkol zdědí od nadřazeného úkolu **prioritu, vlaječku a kategorii**; z „sekčního" rodiče, jehož **název začíná podtržítkem**, se nedědí nic.
  - **Výběr umístění** – v dialogu je rozbalovací pole *Umístění* (`Ctrl+L`) s **výchozím umístěním** a všemi **top-level úkoly začínajícími podtržítkem**; po rozkliknutí *Vybrat ze stromu* lze zvolit **libovolnou cestu** ve stromu, nahoře s **textovým hledáním**. Zvolený cíl vytvoří úkol jako jeho podúkol.
- ✅ **Vícenásobný výběr** ve stromu, seznamu i v režimu **Bez rušení** (Ctrl+klik, Shift+klik, v kartách i `Ctrl+A` / Shift+šipky) – hromadné operace nad označenými úkoly: **smazat**, **přepnout hotovo**, **vlaječka** (`Ctrl+T`), **priorita** (`Ctrl+↑/↓`) a **přesun v pořadí** (`Ctrl+W/Q` posune celý blok).
- ☑️ **Checkbox stavu** ve stromu i na kartách – jedním kliknutím *hotovo* (přeškrtne se), nebo `Ctrl+Enter`. Při dokončení úkolu, který má **nedokončené podúkoly**, se aplikace **zeptá na potvrzení** (platí i pro změnu stavu v detailu).
- 🏷 **Stavy úkolu**: *Ke zpracování*, *Probíhá*, *Čeká* (na vnější věc), *Čeká do…* (odklad s odpočtem), *Blokováno*, *Hotovo* – barevně odlišené. Stav lze nastavit i **z kontextového menu** (podnabídka *Stav*), z menu *Úkol → Stav* nebo z **příkazové palety** – tedy i v **Bez rušení**, kde není vidět combobox v detailu. Působí na celý vícenásobný výběr; stavům lze v *Nastavení → Zkratky* přiřadit vlastní klávesu.
- ⏳ **Čeká do… (odklad s odpočtem)** – přechodem na tento stav zvolíš v dialogu interval **posuvníky na dny, hodiny a minuty** (předvyplní se **naposledy použitá** hodnota, poprvé **10 min** z `DEFAULT_SNOOZE`). Na kartě i ve stromu běží **odpočet**; jakmile vyprší, ukáže se **⏰ Čas vypršel** a tlačítko **↻ Obnovit**, které úkol odloží znovu o **stejný interval**. Odklad má **barvu čekajícího úkolu** a po doběhnutí si ji ponechá – že vypršel, dává najevo pozice nahoře a text, ne změna barvy.
  - **Řazení v Bez rušení**: dokud odpočet běží, úkol je **mezi ostatními čekajícími**; jakmile doběhne, jde **úplně nahoru** nad všechny ostatní (a zůstane v plné výšce karty). Přechod na jiný stav odklad zruší.
  - **Filtr**: doběhlý odklad se bere jako *Ke zpracování*, takže **nezmizí** ani při filtru na aktivní stavy – během čekání je schovaný, po vypršení se zase objeví.
  - **Vrátit stav**: odklad si pamatuje, odkud se odkládalo (`_snooze_prev`), takže po vypršení jde jedním krokem zpět – na kartě vedle *Obnovit* i v paletě (*Úkol › Vrátit stav před odložením*).
- ⛔ **Blokující úkol** – při přechodu na *Blokováno* lze (nepovinně) zadat úkol, který tě blokuje: v dialogu je **kombobox naposledy použitých** blokujících a **rozklikávací strom** s hledáním. Po **dokončení blokujícího** úkolu přejdou všechny jím blokované na *Ke zpracování*. Osiřelou vazbu (blokující úkol smazán / přesunut) aplikace uklidí sama. Funguje i pro **vícenásobný výběr** – dialog se zeptá jednou a zvolený blokující úkol přiřadí všem označeným.
- 🔗 **Sekvence úkolů** (`Ctrl+Shift+R`, menu *Úkol* i kontextové menu) – z **označených úkolů** udělá řetěz: druhý čeká na první, třetí na druhý atd. Před provedením se otevře **dialog**, kde pořadí zkontroluješ, přeskládáš (▲▼ nebo tažením) nebo položku vyřadíš (✕). První úkol zůstane volný a **dokončením se vždy odemkne jen následující**. Vrátit lze jedním `Ctrl+Z`.
- 🚧 **Zablokovat sourozence** (`Ctrl+Shift+B`, menu *Úkol* i kontextové menu) – vybraným úkolem zablokuje **všechny sourozence a celé jejich podstromy**, takže zbyde jen to, na čem právě pracuješ. Vybraný úkol ani jeho vlastní podúkoly se nemění. **Přeskočí hotové** (ty už blokovat nejde) i **už blokované** (existující vazba zůstane). Před provedením se zeptá a ukáže seznam; vrátit lze přes `Ctrl+Z`. Po **dokončení** vybraného úkolu se všechno zablokované rozjede zpět na *Ke zpracování*.
- 🤖 **Automatické blokování** – jakmile má úkol aspoň jeden nedokončený **přímý** podúkol a **všechny** jeho nedokončené přímé podúkoly jsou ve stavu *Čeká*, *Čeká do…* (s běžícím odpočtem) nebo *Blokováno*, úkol se sám přepne na *Blokováno* (značka „⛔ auto"). **Doběhlý odklad rodiče neblokuje** – už nečeká, volá po akci; naopak sám auto-blokaci **podléhá** (úkol s vypršelým intervalem a jen čekajícími podúkoly se zablokuje jako každý jiný). Jakmile podmínka pomine (některý podúkol se rozpracuje/dokončí), vrátí se automaticky na *Ke zpracování*. **Ruční** blokování se nepřepisuje.
- ↩️ **Undo** (`Ctrl+Z`) – vrátí poslední změnu (vytvoření, smazání, přejmenování, přesun, pořadí, vložení, stav, prioritu, vlaječku).
- 📎 **Drag & drop souborů** – přetažením na úkol se přidá jako **odkaz** (soubor se nekopíruje).
- 🔗 **Odkazy mezi úkoly** – cross-reference podle stabilního ID; přežijí přejmenování i přesun.
- 🔀 **Přesun / pořadí přetažením** – drop **na** úkol vnoří, drop **mezi** úkoly mění vlastní pořadí. Tažení ven (do Total Commanderu apod.) nezasekne aplikaci: cílový program si smí pro svůj dotaz vzít popředí, takže Enter dorazí jemu (`app/winutil.py`).
- 👁 **Tři režimy zobrazení**: **strom**, **seznam** a **Bez rušení** (karty přes celou šířku okna, výška se přizpůsobí zalomenému názvu; po najetí na kartu se v plovoucím okénku ukáže text úkolu). Pohled skočí na první úkol a odroluje nahoru **jen v Bez rušení, a jen když změna stavu odsune právě aktivní kartu do nižší skupiny** – tehdy by pod kurzorem nic smysluplného nezůstalo. Změna stavu jiné karty, editace názvu, změna metadat ani přidání úkolu pohledem nehýbou; ve stromu a seznamu výběr zůstává na místě vždy. Pozadí karty je **obarvené podle stavu vlevo a priority vpravo** (plynulý přechod, poměr 3:1); úkol s nedokončenými podúkoly nese decentní odznak `↳ N`, úkol s **neprázdným popisem** značku `📝`. Pravým tlačítkem se na kartě otevře **kontextové menu** (mj. *Otevřít v editoru*, kopírovat, přejmenovat, smazat, přepnout hotovo…).
- 🌳 **Stabilní strom** – ručně **sbalené větve zůstanou sbalené** i po změně stavu, přidání úkolu nebo jiné akci (nové úkoly jsou výchozí rozbalené); zachová se i **pozice rolování**, takže pohled neposkočí. Sbalení přežije i přepnutí do seznamu a zpět. Výjimka: úkol vybraný **pod** sbaleným rodičem (např. nově vytvořený podúkol) rodiče rozbalí, aby byl vidět.
- 🧩 **Podúkoly nad rodičem** – v **seznamu i Bez rušení** stojí podúkoly nad svým nadřazeným úkolem; každý rodič si drží souvislý blok, hlouběji vnořené jsou výš.
- 📇 **Skupiny podle stavu v Bez rušení** – karty se řadí do pevného pořadí skupin: **doběhlé odklady → Probíhá + Ke zpracování → Čeká (i běžící odklady) → Blokováno → Hotovo**. Přesun v pořadí (`Ctrl+W/Q`) se pohybuje **jen v rámci skupiny**.
- 📉 **Úsporné zobrazení karet** (`Ctrl+Shift+E`, menu *Zobrazení*, **defaultně zapnuto**) – karty mimo skupinu *Probíhá + Ke zpracování* jsou **nižší** (jen název a cesta, bez řádku vlastností).
- 📐 **Responsivní layout** – úzké/vysoké okno přesune editor pod seznam úkolů.
- 🔢 **Priorita 1–10** (10 = nejvyšší, barevně od zelené po červenou), změna z klávesnice (`Ctrl+↑` / `Ctrl+↓`).
- ↕️ **Vlastní pořadí** – přesun (`Ctrl+W` / `Ctrl+Q`) i tažením; pořadí je `float` (vždy lze vložit mezi). Při přepnutí na „Vlastní pořadí" se převezme aktuální uspořádání.
- 🚩 **Vlaječka** (`_flag`) – rychlé označení, přepínání `Ctrl+T`; lze podle ní i filtrovat.
- 🔍 **Hledání** – pole v hlavičce hledá v názvu, ale umí víc:
  - **víc slov** = musí sedět všechna, v libovolném pořadí (`nákup chléb`),
  - **`/` na začátku** hledá v celé **cestě** úkolu včetně názvu – `/nákup jídlo` najde
    *Práce / Nákup / Jídlo*, i když obě slova nejsou v samotném názvu,
  - **regulární výraz** se pozná sám (`^Nákup.*mléko$`, `(mléko|chléb)`); detekce je záměrně
    úzká, takže „verze 1.2“ ani „koupit?“ vzor nespustí,
  - **bez diakritiky** a bez ohledu na velikost písmen (`jidlo` najde `Jídlo`),
  - **historie** dotazů žije v prostoru (`_state.yaml`, sdílí se s Androidem) a pole ji nabízí
    jako našeptávání. Pravidla jsou v `app/search.py`, stejně je používá i příkazová paleta.
- 🔎 **Filtrování** – defaultně jen výběr uloženého filtru, **kritéria po rozkliknutí**. Stav/kategorie/tag jsou **multi-select**, priorita **rozmezí od–do**, plus filtr podle vlaječky. Po změně filtru se vybere první vyhovující úkol.
- 💾 **Uložené filtry (presety)** – pamatují podmínky, zobrazení i řazení; lze přiřadit **vlastní zkratku**.
- 📌 **Aktivní úkol zůstává vidět** – nově vytvořený nebo právě upravený úkol, který nevyhovuje filtru, zůstane zobrazený, dokud je aktivní (po opuštění zmizí). Změna filtru naopak přepne na první vyhovující.
- 📊 **Statistiky** (`F8`, menu *Nastavení*) – počty úkolů dle stavu, **založené a uzavřené** za den / týden / posledních 14 dní (sloupcový graf), **doba od posledního uzavřeného úkolu** a **doba do uzavření** úkolu (průměr, medián, min/max + histogram). Čas uzavření se zaznamenává do `_completed` při přechodu na *hotovo*.
- 📅 **Dnešní počty na spodní liště** – průběžně zobrazuje počet **dnes vytvořených** (`+N`) a **dnes dokončených** (`✓N`) úkolů.
- 💾 **Perzistence stavu** – aktivní úkol, filtr a zobrazení se ukládají do `workspace/_state.yaml` a obnoví po startu.
- ⌨️ **Plně ovladatelné klávesnicí** s **konfigurovatelnými zkratkami**.
- 🐜 **Hry** (menu *Zobrazení → Hra*, **defaultně vypnuto**) – volitelné režimy, které lákají dokončovat: *Mravenci* (každý dokončený úkol se počítá, z velkého si ukousneš kousek) a přísnější *Špalek*. Viz [Hry](#hry).
- ⚙️ **Jedno okno Nastavení** (`Ctrl+,`, menu *Nastavení*) se sekcemi *Vzhled, Prostor, Odklad, E-mail, Hra, Zkratky, Ostatní* a **hledáním** (`Ctrl+F`) napříč všemi volbami; téma, zoom, výchozí odklad i interval kontroly e-mailu jdou přepínat i **z příkazové palety** (kategorie *Nastavení*).

## Vzhled

Aplikace používá **Solarized** paletu ve dvou tématech – světlé (teplý papír)
a **tmavé** (ikona měsíce/slunce v hlavičce nebo menu *Zobrazení → Tmavé
téma*, volba se pamatuje). Všechny barvy, písma a QSS žijí
v [`app/theme.py`](app/theme.py); ikony jsou kreslené (`app/icons.py`), ne emoji.

- **Hlavička okna** – název prostoru, přepínač *Strom / Seznam / Bez rušení*,
  hledání v názvu (`Ctrl+F`; zůstává kritériem filtru), tlačítko *Příkazy*
  (`Ctrl+Shift+P`), **přepínač světlého/tmavého tématu** a *Nový úkol*.
  Menu bar zůstává celý.
- **Zoom celého UI** – `Ctrl+kolečko`, `Ctrl++` / `Ctrl+-`, `Ctrl+0` vrátí
  100 % (menu *Zobrazení → Přiblížit / Oddálit / Původní velikost*). Jeden
  faktor (70–200 %) zvětšuje písma, odsazení, výšky řádků, chipy, karty
  i text editoru; aktuální hodnota je vpravo ve stavovém řádku (při 100 % se
  neukazuje) a pamatuje se mezi spuštěními. `Ctrl+kolečko` nad editorem
  zoomuje celou aplikaci, ne jen text.
- **Stav a priorita jako chipy** – ve stromu i na kartách místo podbarvených
  buněk: modrá *Probíhá*, žlutá *Čeká* / odklad (s odpočtem), červená
  *Blokováno* (`auto` u automatického), zelená *Hotovo*; priorita jako štítek
  `P8` na rampě zelená → červená.
- **Detail úkolu** začíná hlavičkou: cesta, velký název s checkboxem *hotovo*,
  řádek chipů (stav, priorita, vlaječka, kategorie, tagy) a cesta na disku.
- **Bez rušení** – karty v jednom sloupci uprostřed na nažloutlém podkladu,
  s levým pruhem v barvě stavu a **nadpisy skupin** (*Čas vypršel · Probíhá +
  Ke zpracování · Čeká · Blokováno · Hotovo*). Filtr se nad kartami zobrazuje
  jako chipy; *Kritéria* rozbalí panel filtru přímo nad karty.

## Struktura ukládání

```
workspace/
├── _state.yaml             # uložený stav UI (aktivní úkol, filtr, zobrazení)
├── _game.yaml              # stav her (jen když se někdy zapnuly)
└── task1/
    ├── task1.md            # tělo úkolu (markdown)
    ├── task1.yaml          # metadata (klíče s podtržítkem)
    └── task2_is_subtask/   # podúkol = podsložka
        ├── task2_is_subtask.md
        └── task2_is_subtask.yaml
```

### Metadata (YAML)

Všechny systémové klíče začínají podtržítkem:

```yaml
_id: 0f4c…              # unikátní ID
_title: Task 1          # zobrazovaný název
_status: todo           # todo | in_progress | waiting | blocked | done
_priority: 5            # 1–10 (10 = nejvyšší)
_category: Práce
_tags: [důležité, projekt]
_created: 2026-06-24T14:00:00
_modified: 2026-06-24T14:05:00
_order: 0               # vlastní pořadí (float, globálně jedinečné)
_flag: false            # vlaječka (Ctrl+T)
_blocked_by: ''         # _id blokujícího úkolu (jen ve stavu blocked)
_auto_blocked: false    # true = blokováno automaticky podle stavu podúkolů
_links:                 # přetažené soubory jako odkazy (nekopírují se); relativní path = příloha
                        #   uložená ve složce úkolu (import z e-mailu, Android klient)
  - name: smlouva.pdf
    path: C:/Users/.../smlouva.pdf
    added: 2026-06-24T14:05:00
_refs:                  # odkazy na jiné úkoly (podle jejich _id)
  - 2b7e…
```

Odkazy mezi úkoly se ukládají jako seznam cizích `_id`. Protože ID je stabilní,
odkaz funguje i po přejmenování nebo přesunu cílového úkolu.

## Instalace a spuštění

```bash
pip install -r requirements.txt
python main.py
```

Na Windows bez konzolového okna: dvojklik na **`run.vbs`** (úplně bez konzole) nebo `run.bat`
(spouští `pythonw`). Ikona aplikace je ze sady [Terakota](../terakota-icons)
(`assets/icons/task-master-*.ico`, terakotový disk bez pozadí; varianta podle tématu).
V hlavním panelu se zobrazuje místo ikony Pythonu: Python z Microsoft Store je MSIX balíček
a panel by jinak ukazoval logo balíčku, proto okno po zobrazení nastaví AppUserModel
vlastnosti přímo na své HWND (pywin32 `propsys`, viz `app/appicon.py`).

Při prvním spuštění se vytvoří složka `workspace/` s ukázkovým úkolem.
Jiný pracovní prostor zvolíš přes menu **Soubor → Otevřít prostor…** (`Ctrl+O`).

> **Když se aplikace „nespustí“** (run.bat proběhne a nic se neukáže): bez konzole by pád
> zmizel beze stopy, proto každou neošetřenou chybu ukáže dialog a zapíše do
> `%LOCALAPPDATA%\TaskMaster\Task Master\crash.log`. Nedostupný uložený prostor (typicky
> odpojený Google Drive) okno neshodí – nabídne jiný prostor, jinak otevře výchozí místní a
> uloženou cestu nechá pro příští start. Podrobný výpis dá `python main.py` z konzole.

## Editor popisu (Milkdown)

Popis úkolu jde psát ve dvou editorech, volba je v *Nastavení › Vzhled › Editor popisu*
(i v paletě *Nastavení: editor popisu*; projeví se po restartu):

- **Milkdown** (výchozí) – WYSIWYG editor markdownu ([Milkdown Crepe](https://milkdown.dev)) běžící
  v QtWebEngine. Lišta, menu *Editor* i zkratky `fmt.*` jsou stejné jako dřív; navíc umí tabulky,
  lomítkové menu (`/`) a plovoucí lištu nad výběrem. Markdown se neztrácí při round-tripu
  (QTextEdit nezná tabulky ani vnořené seznamy). Stejný bundle používá Android klient.
- **Qt** – původní editor nad `QTextEdit`; použije se automaticky, když QtWebEngine chybí.

QtWebEngine je v balíku `PySide6-Addons` (`pip install -r requirements.txt`). Na Windows s Pythonem
ze Storu instalace padá na limit 260 znaků v cestě – povol dlouhé cesty (`LongPathsEnabled=1`
v `HKLM\SYSTEM\CurrentControlSet\Control\FileSystem`, jako správce) a instalaci zopakuj.

Webová část je ve `webeditor/` (Vite + TypeScript): `npm install && npm run build` vyrobí jeden
soubor `app/webeditor/index.html` (je v repu, aby aplikace běžela bez Node). Rozhraní stránky
`window.TM` (`setMarkdown`, `getMarkdown`, `exec('fmt.*')`, `setTheme`) a události `TMHost.onChange`
jsou společné pro Qt (QWebChannel) i Android (WebView).

## Ovládání

Příkazy jsou v **horním menu**, v **kontextovém menu** (pravé tlačítko ve stromu),
přes **klávesové zkratky** a v **příkazové paletě** (`Ctrl+Shift+P`). Žádná lišta tlačítek.

| Akce | Jak |
|------|-----|
| Nový úkol / podúkol | `Ctrl+N` / `Ctrl+Shift+N` (dialog s metadaty) |
| Přejmenovat | `F2` – **inline** přímo v položce stromu |
| Kopírovat / vyjmout / vložit úkol | `Ctrl+C` / `Ctrl+X` / `Ctrl+V` |
| Vložit úkoly z textu | `Ctrl+Shift+V` (dialog: pod / za aktuální / na konec) |
| Přidat soubor jako odkaz | přetáhni soubor z Průzkumníka na úkol (nebo do seznamu odkazů) |
| Odkaz na jiný úkol | panel *Úkoly 🔗* → *Přidat…*; *Přejít* / dvojklik přejde na cíl |
| Přesunout úkol pod jiný | přetáhni úkol **na** cílový úkol (vnoření) |
| Změnit pořadí | přetáhni úkol **mezi** dva úkoly, nebo `Ctrl+W`/`Ctrl+Q` |
| Cokoli z palety | `Ctrl+Shift+P`, napiš část názvu (i podpříkazu), `Enter`; `Backspace` zpět o úroveň |
| Skočit na úkol | `Ctrl+Shift+P` a napiš 3+ znaky názvu, nebo `u název`, nebo položka *Přejít na úkol* |
| Zobrazení strom/seznam/karty | `Ctrl+L` (cyklit) nebo menu *Zobrazení* |
| Úsporné karty (Bez rušení) | `Ctrl+Shift+E` nebo menu *Zobrazení* (nižší karty mimo Probíhá/Ke zpracování) |
| Světlé / tmavé téma | ikona měsíce/slunce v hlavičce nebo menu *Zobrazení* |
| Zoom UI | `Ctrl+kolečko`, `Ctrl++` / `Ctrl+-`, `Ctrl+0` = 100 % |
| Filtr | combo uloženého filtru; *Kritéria ▸* rozbalí podmínky |
| Uložit / spravovat filtr | menu *Filtry* (`Ctrl+Shift+S` uložit) |
| Uložit / obnovit | `Ctrl+S` (autosave těla) / `F5` |

## Klávesové ovládání

Aplikace je **plně ovladatelná klávesnicí**. Menu mají mnemoniky (`Alt`+podtržené
písmeno), ve stromu se pohybuješ šipkami, `Enter` skočí z úkolu do editoru.

### Výchozí zkratky (lze změnit)

| Zkratka | Akce | Platí kdy |
|---------|------|-----------|
| `Ctrl+Shift+P` | **Příkazová paleta** | kdekoli |
| `Ctrl+N` / `Ctrl+Shift+N` | Nový úkol / podúkol | kdekoli |
| `F2` | Přejmenovat (inline) | fokus na stromu |
| `Del` | Smazat úkol | fokus na stromu |
| `Ctrl+C` / `Ctrl+X` / `Ctrl+V` | Kopírovat / vyjmout / vložit úkol | fokus na stromu |
| `Ctrl+Shift+V` | Vložit úkoly z textu | fokus na stromu |
| `Ctrl+Z` | Vrátit zpět (undo) | fokus na stromu / kartách |
| `Ctrl+Enter` | Přepnout hotovo | fokus na stromu / kartách |
| `Ctrl+Shift+B` | Zablokovat sourozence (i s podúkoly) | kdekoli |
| `Ctrl+Shift+J` | Pracovat na vybraném úkolu (jen hra Mravenci) | kdekoli |
| `Ctrl+Shift+U` | Ukousnout kousek z vybraného úkolu (jen hra Mravenci) | kdekoli |
| `Ctrl+Shift+K` | Dát vybraný úkol na špalek (jen hra Špalek) | kdekoli |
| `Ctrl+S` / `F5` | Uložit / obnovit | kdekoli |
| `Ctrl+O` | Otevřít prostor | kdekoli |
| `Ctrl+Shift+M` | Načíst úkoly z e-mailu (sekce `_INBOX`) | kdekoli |
| `Ctrl+L` | Cyklit zobrazení (strom→seznam→karty) | kdekoli |
| `Ctrl+Shift+D` | Režim Bez rušení (karty) | kdekoli |
| `Ctrl+Shift+E` | Úsporné karty (nižší mimo Probíhá/Ke zpracování) | kdekoli |
| `Ctrl++` / `Ctrl+-` / `Ctrl+0` | Přiblížit / oddálit / původní velikost UI (též `Ctrl+kolečko`, `Ctrl+=`) | kdekoli |
| `Ctrl+W` / `Ctrl+Q` | Posunout úkol v pořadí nahoru / dolů | fokus na stromu nebo kartách |
| `Ctrl+↑` / `Ctrl+↓` | Zvýšit / snížit prioritu | fokus na stromu nebo kartách |
| `Ctrl+T` | Přepnout vlaječku 🚩 | kdekoli |
| `Ctrl+,` | Nastavení… (jedno okno; `Ctrl+F` uvnitř hledá) | kdekoli |
| `Ctrl+F` | Přejít na hledání/filtr | kdekoli |
| `Ctrl+1` / `Ctrl+2` / `Ctrl+4` | Přejít na strom / editor / odkazy | kdekoli |
| `Ctrl+3` | Přejmenovat úkol (inline) | kdekoli |
| `Ctrl+B` `Ctrl+I` `Ctrl+Shift+X` | Tučné / kurzíva / přeškrtnuté | fokus v editoru |
| `Ctrl+Shift+C` | Inline kód | fokus v editoru |
| `Ctrl+Alt+1`…`3`, `Ctrl+Alt+0` | Nadpis 1–3 / odstavec | fokus v editoru |
| `Ctrl+Shift+8` / `Ctrl+Shift+7` | Odrážkový / číslovaný seznam | fokus v editoru |
| `Ctrl+Shift+Q` / `Ctrl+Shift+H` | Citace / vodorovná čára | fokus v editoru |
| `Ctrl+K` / `Ctrl+E` | Vložit odkaz / přepnout zdroj MD | fokus v editoru |

> Zkratky editoru a stromu jsou **kontextové** – fungují jen když má daný panel
> fokus, aby nekolidovaly s psaním textu.

**Podtržítkové zkratky menu:** `Alt+písmeno` otevře menu v liště a další písmeno spustí
položku; v **kontextovém menu** (pravé tlačítko, klávesa Menu / `Shift+F10`) stačí stisknout
podtržené písmeno – i v podnabídce *Stav*. Písmena přiděluje aplikace sama tak, aby byla
v každém menu jedinečná (sdílené položky mají všude stejné), popisky v paletě a v editoru
zkratek zůstávají bez nich.

## Nastavení

Menu **Nastavení → Nastavení…** (`Ctrl+,`) otevře **jedno okno** se sekcemi vlevo:

| Sekce | Co je v ní |
| --- | --- |
| **Vzhled** | světlé / tmavé téma, zoom celého UI (70–200 %), úsporné karty v Bez rušení |
| **Prostor** | cesta k pracovnímu prostoru (*Změnit…*, *Otevřít v Průzkumníku*) |
| **Odklad** | výchozí interval, který předvyplní dialog *Čekat do…* |
| **E-mail** | IMAP schránka, složka, interval automatické kontroly, *Otestovat připojení* (viz [Úkoly z e-mailu](#úkoly-z-e-mailu)) |
| **Hra** | výběr herního režimu a jeho pravidla |
| **Zkratky** | klávesové zkratky všech příkazů (viz níže) |
| **Ostatní** | údržba (vymazat *naposledy použité* v paletě, zapomenout polohu okna) a přehled, kde se co ukládá |

- Změny se použijí až tlačítkem **Uložit**; promítnou se i do menu *Zobrazení* a hlavičky
  (téma, zoom, úsporné karty), do časovače kontroly e-mailu a do dialogu odkladu.
- **Hledání** (pole nad sekcemi, `Ctrl+F`) má stejná pravidla jako hledání úkolů: víc slov
  musí sedět všechna, diakritika ani velikost písmen nerozhodují, název sekce se počítá jako
  kontext (`kontrola mail` najde interval v sekci E-mail). Sekce bez nálezu z levého seznamu
  zmizí, nalezené řádky se zvýrazní, ve *Zkratkách* se filtruje seznam příkazů; `Enter` skočí
  na první nález, `Esc` hledání vyčistí.
- Položky *Nastavení e-mailu…* a *Klávesové zkratky…* v menu otevírají totéž okno rovnou na
  své sekci.
- **Z příkazové palety** (`Ctrl+Shift+P`, kategorie *Nastavení*): *Nastavení…* otevře okno,
  *Nastavení: výchozí odklad* (předvolby) a *Nastavení: kontrola e-mailu* (interval) přepínají
  hodnoty rovnou a nechají paletu otevřenou; téma a zoom jsou v kategorii *Zobrazení*.

### Konfigurace zkratek

Sekce **Zkratky** (menu *Nastavení → Klávesové zkratky…*) umožní každou zkratku přepsat,
vymazat nebo vrátit na výchozí. Změny se ukládají do JSON souboru v adresáři konfigurace
aplikace (`%LOCALAPPDATA%\TaskMaster\Task Master\shortcuts.json`) a aplikují se okamžitě
po *Uložit*. Dialog upozorní na kolize ve stejném kontextu.

## Uložené filtry

Menu **Filtry**:

- **Uložit aktuální filtr…** (`Ctrl+Shift+S`) – pojmenuje a uloží aktuální nastavení
  filtrů, zobrazení (strom/seznam) a řazení jako preset.
- **Spravovat uložené filtry…** – dialog, kde u každého presetu nastavíš název,
  zobrazení, řazení a **klávesovou zkratku**, případně podmínky převezmeš z aktuálního filtru.
- Uložené filtry se objeví v menu *Filtry* (a po přiřazení fungují i přes zkratku).

Presety se ukládají do `%LOCALAPPDATA%\TaskMaster\Task Master\filters.json`.

## Úkoly z e-mailu

Menu **Soubor → Načíst úkoly z e-mailu** (`Ctrl+Shift+M`) se připojí ke schránce
přes IMAP, vezme **nepřečtené** zprávy a z každé založí úkol pod kořenovou sekcí
**`_INBOX`** (vznikne s první zprávou; existující `_Inbox` v libovolné velikosti
písmen se použije). Sekce začínající `_` nedědí metadata, úkoly tedy mají
výchozí prioritu.

- **Název** = předmět (`(bez předmětu)`, když chybí).
- **Popis** = `**Od:** odesílatel`, `**Datum:** čas` a text zprávy – přednost má
  `text/plain`, jinak se HTML převede na markdown (`app/htmlmd.py`).
- **Přílohy** (i vložené obrázky) se uloží do složky úkolu pod bezpečným názvem
  (kolize → `_2`, `_3`…) a přidají do odkazů s **relativní cestou** – stejně jako
  přílohy z Android klienta, takže fungují v obou aplikacích i po synchronizaci.
- Zpracovaná zpráva se na serveru **označí jako přečtená**; Message-ID se uloží do
  metadat jako `_mail_id`, takže se stejný e-mail nikdy nezaloží dvakrát (ani po
  ručním „označit jako nepřečtené", ani když stejný prostor sdílí desktop
  s Androidem). Import lze vrátit `Ctrl+Z`.
- Síť běží ve vlákně, okno nezamrzne; průběh a výsledek hlásí stavový řádek.

**Nastavení e-mailu…** (menu *Nastavení*; sekce *E-mail* okna Nastavení): server (výchozí `imap.seznam.cz`, port 993,
SSL), přihlašovací jméno (výchozí `dapar777_taskmaster@seznam.cz`), heslo, složka
(`INBOX`) a interval **automatické kontroly** v minutách (výchozí **1 min**, 0 = jen ručně);
kontrola proběhne i hned po startu aplikace. Tlačítko
*Otestovat připojení* ověří přihlášení a spočítá nepřečtené zprávy. Heslo se
ukládá do **Správce pověření Windows** (položka `TaskMaster/mail`), ostatní
do nastavení aplikace. Ve schránce na Seznamu musí být IMAP povolený
(Nastavení → Přístup z jiných aplikací).

## Hry

Volitelné herní režimy, které mají pomoct úkoly opravdu dokončovat. Zapnutý je vždy nejvýš
jeden; vybírá se v menu *Zobrazení → Hra*, v *Nastavení → Hra* nebo z palety a platí pro celý
prostor, tedy i pro Android. Panel pod hlavičkou je stejný ve všech zobrazeních.

Dokončení se pozná **ze stromu**, takže platí i ze zaškrtávátka, z detailu, z telefonu nebo
přes MCP, a `Ctrl+Z` ho zase vezme. Dělení úkolu vždy zakládá **skutečné podúkoly**, které po
vypnutí hry zůstanou.

### Mravenci

Úkol je sušenka: celou ji mravenci neunesou, kousek ano.

1. **Každý dokončený úkol i podúkol je jedno sousto.** Je jedno, který a kde se odškrtne.
2. **Když teď nejde dokončit nic celé, ukousne se kousek** (`Ctrl+Shift+U` nebo tlačítko na
   panelu): jedna věc, která jde udělat hned, napsaná nebo vybraná z nápadů. Vznikne z ní
   podúkol a zbytek úkolu počká. Kousek, který je pořád moc velký, jde ukousnout dál.
3. **Deset soust je nová komůrka a v ní nález.** Nic se neztrácí, ani po pauze. Kliknutím na
   kresbu se otevře mraveniště se seznamem toho, co v které komůrce leží.

**Práce se začíná a zastavuje.** *Začít* na panelu nebo *Pracovat na tomhle úkolu*
(`Ctrl+Shift+J`, kontextová nabídka) přivede k sušence pět mravenců:

- Každých pět minut, kdy se na úkolu nic neděje, jeden odejde. Když odejdou všichni, práce se
  zastaví. O sousta se nepřijde.
- **Rozdělení** úkolu na podúkoly je zdrží o pět minut, podruhé až po něčem hotovém.
- **Dokončení** úkolu nebo podúkolu přivede zpátky všechny, i když už odešli.
- Počítá se jen to, co se stane na zpracovávaném úkolu nebo pod ním, a je jedno, jestli
  z panelu, zaškrtávátkem, novým podúkolem nebo z telefonu. Nový úkol jinde nic nezmění;
  hotový úkol jinde je sousto, ale mravence nevrátí.
- *Stop* čas zastaví a *Pokračovat* naváže tam, kde se skončilo (druhý den se začíná nanovo).
- Při práci panel drží zpracovávaný úkol, i když se vybere něco jiného. Po celém dokončeném
  úkolu se z panelu pokračuje rovnou dalším.

**Jindy je na panelu úkol, který je právě vybraný.** Když žádný vybraný není, je tam nejvrchnější
z aktuálního zobrazení (podle filtru, řazení i sbalených větví), ve stromu nejvrchnější list.
Totéž platí po změně filtru, dokud si uživatel něco nevybere sám.

- *Jiný* vybere další úkol pod ním v zobrazení, za posledním zase nejvrchnější.
- Úkol s otevřenými podúkoly nabídne *Vzít první kousek*. Vybraná kořenová sekce (`TODO`,
  `_INBOX`…) znamená první úkol z ní, sama na panel nejde.
- Po dokončení z panelu se vybere další kousek téhož úkolu; když žádný nezbývá, úkol, ze
  kterého byl, a po celém úkolu zase nejvrchnější v zobrazení.

Úkol vrácený ještě týž den o sousto přijde (undo, omyl), později ne.

### Špalek

Přísnější: jeden úkol, malé kroky, nic rozdělaného.

1. **Na špalku je vždy jen jeden úkol.** Další tam jde až po dokončení. Vrátit ho
   nedokončený stojí jedno polínko.
2. **Velké se nejdřív naštípe.** Co nejde stihnout do 15 minut nebo leží déle než dva týdny,
   to se před položením rozdělí na 2 až 5 kroků. Krok, který se ukáže moc velký, jde
   *Rozštípnout* dál. Úkol s víc než 5 nedokončenými kroky na špalek nejde, vybere se některý
   z podúkolů.
3. **Polínka se počítají až za celý úkol.** Hotový krok leží u hranice čárkovaně; s posledním
   krokem se dokončí celý úkol a započítají se všechny (nerozdělený úkol dá jedno). Jedno
   polínko denně shoří, zásoba tedy říká, na kolik dní vydrží. Vypnutá hra stojí.

### Jak je to uložené a jak přidat další hru

Stav je v kořeni prostoru v `_game.yaml`: zapnutý režim a oddíl pro každý režim zvlášť. Oddíly
režimů, které tahle verze nezná, se při zápisu zachovají.

```yaml
_mode: ants             # zapnutý režim ('' = vypnuto)
ants:
  _since: '2026-12-26T18:40:00'   # od kdy se dokončení počítají
  _total: 12                      # sousta celkem
  _work:                          # poslední práce (chybí, dokud se nezačalo)
    _task: 77ab…                  # na čem se pracuje
    _fresh: '2026-12-26T19:00:00' # kdy byli u sušenky naposledy všichni
    _mark: '2026-12-26T19:00:00'  # pokrok se počítá od téhle chvíle
    _hold: ''                     # kdy je zdrželo rozdělení
    _off: ''                      # kdy se práce zastavila ('' = běží)
  _crumbs:                        # posledních 100 soust, nejnovější první
  - {_id: 0f4c…, _title: Zavolat, _at: '2026-12-26T18:52:10'}
block:
  _current: ''          # _id úkolu na špalku ('' = prázdný)
  _stock: 6             # zásoba polínek platná ke dni _day
  _day: ''              # '' = režim je vypnutý a nic neshoří
  _credited: []         # poslední započítané úkoly (kvůli vrácení)
```

Nový režim = modul v [`app/games`](app/games) (podtřída `GameMode` zapsaná v `MODES`) a modul
v [`app/gameui`](app/gameui) (`GameController` zapsaný v `CONTROLLERS`) plus popisky jeho
příkazů v `app/shortcuts.py`. Menu, paleta, nastavení i kontextové nabídky ho ukážou samy. Na
Androidu je totéž v `data/GameMode.kt` a `ui/games/GameUi.kt` a pravidla se musí chovat stejně.

## Výkon

Aplikace drží strom **v paměti**; z disku se čte jen to, co se změnilo:

- **`Workspace.load()`** přebuduje strukturu (cesty se mohou měnit), ale YAML
  parsuje jen u úkolů se změněným otiskem (`mtime`, velikost). Nezměněné uzly
  se recyklují i s odvozenými cache (`_has_body`), takže se nedopočítávají
  z disku. Změna zvenčí (jiný proces, editor) se pozná.
- **Výpis adresářů** jde přes jeden `os.scandir` průchod místo `stat()` na každý
  podadresář – na Windows byl `stat()` většinou času načítání.
- **Karty v Bez rušení** se při přebudování **recyklují**: widget se staví znovu
  jen když se změnil jeho obsah (viz `_card_stamp`). Stavba karty i její layout
  rostou s celkovým počtem úkolů, ne s počtem viditelných.
- Karty se vytvářejí **s rodičem** a plnění běží s vypnutými aktualizacemi –
  jinak Qt novou kartu na okamžik zobrazí jako samostatné okno mimo aplikaci.
- **Pořadí úkolů** (`_order`) je globálně jedinečné už při vzniku. Kolize by
  přinutila `normalize_orders()` přepsat a uložit **všechny** úkoly, což navíc
  zneplatní otisky karet a vynutí jejich kompletní přestavbu. Totéž platí pro
  zařazení nového či přesunutého úkolu (`_order_between`): pořadí se volí vůči
  **všem** obsazeným hodnotám, ne jen sousedům ve výřezu (viditelné karty,
  sourozenci) – jinak v Bez rušení s filtrem kolidovalo se skrytým úkolem
  a každé další přidání přepisovalo celý strom.
- **Filtr se vyhodnocuje z jednoho snímku** (`FilterPanel.matcher()`).
  `matches()` volaný pro každý úkol četl stav widgetů (zaškrtnuté položky
  Qt modelů) pořád znovu; při stovkách úkolů to byla většina času přebudování
  a rostlo to s celkovým počtem úkolů, ne s počtem viditelných.
  `CheckableComboBox` navíc zaškrtnuté hodnoty cachuje (zneplatnění signály
  modelu, takže funguje i při `blockSignals()`).
- **Strukturální operace nenačítají celý strom.** Přejmenování, přesun, mazání,
  vkládání i přeuspořádání udržují paměťový strom samy (`_rebase_children`,
  `move_under`, `create_subtree`), takže odpadá `load()` přes všechny úkoly.
  Načítá se jen tam, kde se disk mohl změnit zvenčí: otevření prostoru, `F5`
  a undo obnovující zálohu.
- **Undo** nekopíruje celý workspace: přejmenování a přesun ukládají jen cesty
  (`moved`), mazání zálohuje jen mazané podstromy (`deleted`), přeuspořádání
  jen metadata (`fields`) a vkládání jen id nových úkolů (`created`). Kopie
  celého prostoru (`snapshot`) zůstává jen jako fallback.
- **Zoom** přegeneruje stylesheet a přestaví všechny karty (jejich otisk
  obsahuje faktor zoomu), což stojí desítky až stovky ms. Kroky kolečka, které
  přijdou během 220 ms po přestylování, se proto slévají do jednoho dalšího
  kroku (`_zoom_timer`), první krok se ale provede hned.

Orientační čísla (medián, 750 úkolů, původní hodnoty v závorce): vytvoření
podúkolu ~160 ms (4,1 s), přeuspořádání tažením ~160 ms (3,4 s), mazání ~240 ms
(3,7 s), přesun ~250 ms (3,5 s), přejmenování ~280 ms (3,4 s), vložení ze
schránky ~270 ms (4,0 s), překreslení stromu ~50 ms, karet ~270 ms.

## Architektura

```
main.py                 spouštěč QApplication
app/
  constants.py          číselníky stavů, priorit, barvy, možnosti řazení
  storage.py            TaskNode / Workspace – čtení a zápis md+yaml, hierarchie, odkazy
  editor.py             MarkdownEditor – WYSIWYG nad QTextEdit (pojmenované příkazy)
  tasktree.py           TaskTreeWidget – strom/seznam + řazení + drag & drop
  cardview.py           CardView – režim „Bez rušení" (karty + náhled textu)
  filterpanel.py        FilterPanel – sbalený filtr, multi-select, rozmezí priority
  detailpanel.py        TaskDetailPanel – metadata + editor + odkazy
  taskdialog.py         dialog nového úkolu (metadata + zkratky) + volba pozice vkládání
  theme.py              tokeny vzhledu (Solarized světlé/tmavé), QSS, paleta, písma – JEDINÝ zdroj barev
  icons.py              kreslené SVG ikony obarvené podle tématu (místo emoji)
  widgets.py            Chip, StatusChip, PriorityPill, Badge, TitleLabel, SegmentedControl, IconButton…
  undo.py               UndoManager – hybridní undo (levné metadatové/created záznamy + snapshot)
  activitylog.py        ActivityLogger – log aktivního úkolu do _activity.log (formát: ACTIVITY_LOG_FORMAT.md)
  stats.py              Statistiky – výpočet + dialog se sloupcovými grafy (F8)
  commandpalette.py     CommandPalette – víceúrovňová příkazová paleta (Ctrl+Shift+P); strom příkazů staví MainWindow._build_palette_commands
  shortcuts.py          ShortcutManager + definice příkazů (zdroj pravdy)
  settingsdialog.py     SettingsDialog – jedno okno nastavení (sekce vlevo, hledání); hodnoty aplikuje MainWindow._apply_settings
  shortcutdialog.py     ShortcutEditor (sekce Zkratky v nastavení) + samostatný dialog
  maildialog.py         MailSettingsForm (sekce E-mail v nastavení) + samostatný dialog
  savedfilters.py       SavedFilter + FilterStore (presety v JSON)
  savedfiltersdialog.py dialog pro správu uložených filtrů
  appicon.py            ikona aplikace ze sady Terakota (assets/icons) + identita v hlavním panelu (pywin32)
  winutil.py            Windows: svolení k převzetí popředí cílem tažení (AllowSetForegroundWindow)
  mainwindow.py         MainWindow – menu, kontextové menu, navigace, propojení
tests/                  headless testy chování stromu a karet (viz níže)
run.vbs / run.bat       spuštění na Windows bez konzolového okna
```

## Testy

```
python tests/run_all.py
```

Testy běží **headless** (Qt offscreen) nad **dočasným workspace** – na `workspace/`
ani na uložené nastavení aplikace nesahají.

> **Pozor při psaní dalších testů:** `MainWindow` si dělá
> `QSettings(ORG_NAME, APP_NAME)` **natvrdo**, takže `QApplication.setOrganizationName()`
> ho neizoluje. Každý test, který vytváří `MainWindow`, musí klíč `workspace`
> v tomto úložišti přesměrovat do dočasného adresáře a původní hodnoty vrátit
> (viz `atexit` v testech) – jinak si okno načte **reálná data uživatele** a
> přepíše v nich metadata.

Testy pokrývají chování, které se snadno
rozbije při úpravách překreslování stromu i karet – **kam se po akci podívá
výběr a pohled**:

| Sada | Co hlídá |
| --- | --- |
| `test_tree_state.py` | sbalené větve a pozice rolování přežijí přebudování, přejmenování i přesun |
| `test_status_focus.py` | změna stavu ve stromu **nepřehodí výběr** na první úkol; v Bez rušení jen při odsunu aktivní karty |
| `test_reparent_rename.py` | drag & drop a `F2` přes `MainWindow` nerozbalí cizí větve |
| `test_drag_focus.py` | levý stisk myši kdekoli v okně svolí cíli tažení převzít popředí (`winutil`) |
| `test_cards_scroll.py` | Bez rušení: pohled skáče nahoru **jen** při odsunu aktivní karty |
| `test_block_siblings.py` | blokování sourozenců i s podstromy; výjimky, undo, odblokování |
| `test_cards_recycle.py` | recyklace karet **nezobrazuje zastaralý** obsah |
| `test_load_cache.py` | cache načítání pozná změnu na disku (i zvenčí); chybové cesty |
| `test_stats.py` | statistiky: počty, `_completed`, odolnost vůči poškozeným datům |
| `test_dialogs_filters.py` | dialogy se otevřou; uložené filtry přežijí uložení |
| `test_undo_ops.py` | undo přejmenování, přesunu a mazání bez kopie workspace |
| `test_status_menu.py` | stav jde nastavit z menu i v Bez rušení |
| `test_sequence.py` | sekvence: řetěz blokování, dialog, postupné odemykání |
| `test_snooze.py` | odklad: odpočet, obnovení, řazení doběhlých nahoru |
| `test_search.py` | hledání: cesta (`/`), víc slov, vzory, diakritika, historie |
| `test_context_key.py` | klávesa kontextového menu ve stromu, seznamu i kartách |
| `test_order_unique.py` | pořadí nového úkolu je **globálně** jedinečné (i vůči skrytým); `normalize_orders()` nepřepisuje strom |
| `test_theme.py` | téma: hex barvy jen v `theme.py`; karty se skupinami a strom s chipy se vykreslí ve světlém i tmavém; přepínač tématu |
| `test_zoom.py` | zoom UI: `px()`/`pt()`/`scaled()`, písmo aplikace a QSS, zkratky, `Ctrl+kolečko`, uložení do nastavení, karty a strom po zoomu; tlačítko tématu v hlavičce |
| `test_palette.py` | příkazová paleta: **žádná akce z menu nechybí**, podúrovně a návrat, hluboké hledání, naposledy použité, řazení/zobrazení/zoom/téma/filtr/priorita/odklad z palety, hledání úkolů (kořen, `u `, *Přejít na úkol*) |
| `test_mnemonics.py` | podtržítkové zkratky (`&`): přidělení (začátky slov, diakritika naposled, `&&` doslovně), jedinečnost v každém menu lišty, v kontextovém menu stromu i karty a v podnabídce Stav, sdílené akce se stejným písmenem, menu Filtry po přestavbě, paleta bez `&` |
| `test_startup.py` | start: nedostupný uložený prostor -> varování, volba jiného, jinak výchozí místní bez přepsání cesty; `main.excepthook` -> `crash.log` + dialog |
| `test_webeditor.py` | editor popisu Milkdown (QtWebEngine): načtení bundlu, most QWebChannel, obsah tam a zpět, hlášení změn, zdrojový režim, téma ze `theme.py`, volba enginu a fallback na Qt (bez QtWebEngine se přeskočí) |
| `test_settings.py` | nastavení: jedno okno se sekcemi, hledání (sekce, zvýraznění, filtr zkratek, `Enter`/`Esc`), aplikace hodnot přes akce (téma, zoom, karty, odklad, e-mail, údržba), přepínání z palety (odklad, interval e-mailu), otevření sekcí z menu, samostatné dialogy |
| `test_ants.py` | herní režim Mravenci: který úkol je na kartě (výběr, nejvrchnější v zobrazení, filtr, sbalené větve), práce a odcházení mravenců (co je pokrok, zdržení, pauza, návrat), počítání soust, undo, dvě zařízení nad jedním souborem, komůrky; `_game.yaml` s více režimy a převod z beta8; průchod `MainWindow` (výběr hry, kousek jako skutečný podúkol, komůrka, mraveniště, nastavení) |
| `test_game.py` | herní režim Špalek: zásoba a její ubývání, kdy štípat, dokončení a undo podle stromu, neúplná synchronizace, průchod `MainWindow` (panel, kroky, rozštípnutí, vrácení, téma, zoom, úzké okno, vypnutí) |
| `test_mail_import.py` | e-mail → úkoly: parsování zpráv (RFC 2047, HTML → markdown, přílohy), sekce `_INBOX` (vznik, opětovné použití, `_Inbox`), přílohy s relativní cestou, duplicity podle `_mail_id`, nastavení, průchod `MainWindow` s falešnou schránkou (vlákna, označení jako přečtené, aktivní úkol, chyba, timer, undo) |
