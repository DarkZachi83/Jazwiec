# Jaźwiec Legacy — proste narzędzie do dyskietek pod Windows XP

**Gałąź:** `legacy-xp` · **Status:** wstrzymane 29.12.2026 — ocena
i ewentualne wdrożenie po instalacji Debiana na DIAG · **Audyt z:**
29.12.2026

Wersja współczesna na `main` nie jest tym projektem dotykana. Nic z tej
gałęzi nie trafia do `main` bez osobnej decyzji.

## Cel

DIAG jest stanowiskiem do odczytu starych nośników: dyskietek, dysków
Zip, CD, DVD i Blu-Ray. Jaźwiec ma być tam uzupełnieniem po stronie
dyskietek — i warunkiem jest, że **nie będzie to skomplikowany projekt**.

Zakres, dokładnie trzy rzeczy:

1. zgrywanie dyskietki do obrazu,
2. formatowanie,
3. wielokrotny odczyt uszkodzonych sektorów i składanie obrazu z kilku
   przejść — tak jak w wersji współczesnej.

Nic poza tym. Bez VHD, ISO, dysków twardych, kompletu dyskietek
i edytora plików tekstowych — na XP nie mają zastosowania.

## Czego ten dokument nie obejmuje

Plan wyjściowy mieszał dwa przedsięwzięcia. Do tego projektu **nie**
należą: konfiguracja sieci (ZacharySieć, RETRO-GATEWAY, udziały R: i W:),
brakujące sterowniki XP (kontroler magazynu masowego, kontroler USB, port
równoległy PCI), dual boot z Debianem i wzorcowy obraz Clonezilla. To
uruchamianie maszyny DIAG — warunek wstępny, nie część Jaźwca.

## Najważniejsze ustalenie: Greaseweazle nie jest do tego potrzebny

Wszystkie trzy wymagane funkcje istnieją już w kodzie Jaźwca i **żadna
z nich nie przechodzi przez Greaseweazle**:

| Funkcja | Gdzie jest | Przez co działa |
| --- | --- | --- |
| zgrywanie do obrazu | `usbfloppy.py` → `read_to_image`, `read_stream` | zwykła stacja dyskietek |
| izolacja uszkodzonych sektorów | `usbfloppy.py` → `bad_sectors`, ponawianie po sektorze | zwykła stacja dyskietek |
| formatowanie | `usbfloppy.py` → `format_media`, `low_level_format` | zwykła stacja dyskietek |
| składanie z kilku przejść | `gwbridge.py` → `merge_images`, `missing_sectors`, `coverage`, `report_name` | nic — czysta arytmetyka na bajtach |
| tworzenie obrazów i formaty | `fat12.py` → `format_image` | nic — czysty Python |

Dwie rzeczy warte podkreślenia.

`usbfloppy.py` **już działa na Windowsie**: otwiera napęd przez
`kernel32.CreateFileW` na `\\.\A:`, rozpoznaje napędy przez
`GetDriveTypeW` i `DeviceIoControl`. Nie trzeba tego pisać — trzeba to
przenieść na starszego Pythona. Na XP jest przy tym łatwiej niż na
Windows 7 i nowszych, bo konto użytkownika zwykle ma prawa
administratora, których surowy dostęp do napędu wymaga.

Funkcje scalania w `gwbridge.py` **nie dotykają sprzętu** — sprawdzone:
zero wywołań `subprocess`, portu szeregowego czy `gw` w ich ciałach.
Mieszkają w module od Greaseweazle tylko dlatego, że tam powstały.
Operują na bajtach obrazu i przenoszą się bez zmian.

Wniosek: projekt w wersji, o którą chodzi, **nie wymaga klienta protokołu
Greaseweazle ani dekodera MFM** — czyli odpada cała ta część, która
czyniła go skomplikowanym.

## Czego taka wersja nie przeczyta

Uczciwie, bo to jest cena tej prostoty. Zwykła stacja PC przeczyta
dyskietki PC: 360 KB, 720 KB, 1,2 MB i 1,44 MB. Nie przeczyta dyskietek
Amigi, Atari ST ani C64 — ich zapis ma inną strukturę, której kontroler
PC nie rozumie. Nie da też odczytu na poziomie strumienia flux, czyli
przy mocno uszkodzonej dyskietce ma mniej szans niż Greaseweazle.

Jeśli na warsztat trafiają głównie dyskietki PC, to narzędzie obsłuży
prawie wszystko, co przyjdzie. Greaseweazle zostaje dla reszty i może
zostać dołożony później jako drugi backend — ale nie jest warunkiem
startu i nie powinien nim być.

## Wynik audytu zgodności z Pythonem 3.4

Python 3.4 jest ostatnią wersją działającą na XP; 3.5 i nowsze wymagają
Visty. Narzędzie `legacy/zgodnosc34.py` liczy, ile razy kod używa
składni i modułów, których 3.4 nie zna. Dla całego repozytorium — 39
plików, 22 558 wierszy — wychodzi **821 miejsc w 32 plikach**:

| Konstrukcja | Od wersji | Wystąpień |
| --- | --- | ---: |
| f-string | 3.6 | 364 |
| adnotacja zmiennej | 3.6 | 259 |
| generyk wbudowany w adnotacji (`list[str]`) | 3.9 | 86 |
| unia w adnotacji (`X \| Y`) | 3.10 | 84 |
| `import dataclasses` | 3.7 | 10 |
| `import typing` | 3.5 | 9 |
| wyrażenie przypisania `:=` | 3.8 | 9 |
| **Razem** | | **821** |

Ale przy zakresie z tego dokumentu liczy się tylko to, co trzeba
przenieść:

| Moduł | Wierszy | Trafień |
| --- | ---: | ---: |
| `usbfloppy.py` (tylko część windowsowa) | 1646 | 73 |
| `fat12.py` | 1628 | 74 |
| cztery funkcje scalania z `gwbridge.py` | ~90 | kilka |

Czyli rząd **3300 wierszy i około 150 miejsc** zamiast 22 558 i 821.
Większość to zamiana mechaniczna — f-stringi i adnotacje to ponad 90 %
trafień. Przemyślenia wymagają `dataclasses` i wyrażenia przypisania.

Z części linuksowej `usbfloppy.py` (sysfs, punkty montowania, reguły
udev) nie przenosi się nic.

`ttk` nie jest przeszkodą: interfejs używa tylko `Scrollbar`, `Treeview`
i `Style`, a wszystkie są w 3.4.

## Założenie do potwierdzenia

Całość opiera się na tym, że **DIAG ma zwykłą stację dyskietek 3,5" na
kontrolerze płyty głównej** i że XP ją widzi jako `A:`. Dla maszyny o tym
przeznaczeniu to niemal pewne, ale nie było sprawdzone w rozmowie. Jeśli
stacji nie ma albo nie działa, cały ten plan upada i wraca pytanie
o Greaseweazle.

Drugie, mniejsze: czy w planie są dyskietki 5,25". Jeśli tak, potrzebny
jest napęd 5,25" i kontroler, który go obsłuży — co jest kwestią sprzętu
DIAG, nie kodu.

## Etapy

1. **`fat12.py` na 3.4.** Formaty i tworzenie obrazów. Testowalne bez
   sprzętu, na samych plikach — dobry pierwszy krok, bo od razu widać,
   czy przenoszenie w ogóle idzie gładko.
2. **Windowsowa część `usbfloppy.py` plus cztery funkcje scalania.**
   Część linuksowa wycięta.
3. **CLI: zgrywanie z ponawianiem, scalanie kilku przejść, raport.**
   Raport z tą samą zasadą co w wersji współczesnej — PASS nie dlatego,
   że uszkodzonych sektorów jest zero, tylko po sprawdzeniu kodu
   zakończenia i kompletności odczytu.
4. **Formatowanie**, z tymi samymi zabezpieczeniami przed pomyłką
   napędu co w wersji współczesnej.
5. **Proste GUI**, jeśli CLI okaże się niewygodne w pracy przy warsztacie.
6. **Greaseweazle jako drugi backend** — osobny projekt, podejmowany
   tylko wtedy, gdy na warsztat zaczną trafiać nośniki, których zwykła
   stacja nie czyta.

## Zasady

Bez podmieniania bibliotek systemowych, nieoficjalnych rozszerzeń jądra,
zmiany firmware i wyłączania zabezpieczeń. Firmware Greaseweazle 1.6
zostaje bez zmian — w tym zakresie i tak nie jest używany.

Wersja współczesna bez regresji. `legacy/zgodnosc34.py` uruchamiany po
każdej zmianie na `main`, żeby wiedzieć, czy rozjazd rośnie.

Weryfikacja przez porównanie: ten sam egzemplarz dyskietki zgrany tym
narzędziem na XP i Jaźwcem pod Debianem musi dać identyczny obraz.
To jedyny test, który naprawdę coś mówi — i jest wykonalny, bo oba
systemy stoją na tej samej maszynie.

## Dlaczego wstrzymane

Instalacja Debiana odpowiada na pytanie, od którego zależy sens całości:
dopiero gdy Jaźwiec będzie czytał dyskietki na DIAG pod Debianem, będzie
wiadomo, ile naprawdę przeszkadza przełączanie systemu w trakcie pracy
przy warsztacie. Jeśli przeszkadza — narzędzie pod XP ma sens i ten
dokument mówi, jak je zrobić małym kosztem. Jeśli nie przeszkadza —
nie ma po co.
