# Jaźwiec Legacy — Greaseweazle pod Windows XP

**Gałąź:** `legacy-xp` · **Status:** wstrzymane 29.12.2026 — ocena
i ewentualne wdrożenie po instalacji Debiana na DIAG · **Audyt z:**
29.12.2026

Wstrzymanie nie jest samym odłożeniem terminu. Instalacja Debiana
odpowiada na pytanie, którym ten dokument się kończy: dopiero gdy Jaźwiec
będzie czytał dyskietki na DIAG pod Debianem, będzie wiadomo, czego
wersja pod XP miałaby jeszcze dowieść. Do tego czasu implementacja
odpowiadałaby na niepostawione pytanie.

Wersja współczesna na `main` nie jest tym projektem dotykana. Nic z tej
gałęzi nie trafia do `main` bez osobnej decyzji.

## Cel

Odczyt dyskietek Greaseweazle V4.1 z poziomu Windows XP Professional SP3
x86, docelowo z interfejsem w duchu Jaźwca. Maszyna DIAG ma sprawny
sterownik (USB Serial CDC, COM3, bez ostrzeżenia w Menedżerze urządzeń),
natomiast nie ma żadnego oprogramowania, które z tym portem rozmawia.

## Czego ten dokument nie obejmuje

Plan wyjściowy mieszał dwa przedsięwzięcia. Do tego projektu **nie**
należą: konfiguracja sieci (ZacharySieć, RETRO-GATEWAY, udziały R: i W:),
brakujące sterowniki XP (kontroler magazynu masowego, kontroler USB, port
równoległy PCI), dual boot z Debianem i wzorcowy obraz Clonezilla. To
uruchamianie maszyny DIAG — warunek wstępny, nie część Jaźwca.

Zostaje tu wyłącznie to, co dotyczy kodu.

## Wynik audytu

### 1. Kod Jaźwca nie skompiluje się pod Pythonem 3.4

Python 3.4 jest ostatnią wersją działającą na XP; 3.5 i nowsze wymagają
Visty. Narzędzie `legacy/zgodnosc34.py` przeszło 39 plików i 22 558
wierszy repozytorium i policzyło użycia składni oraz modułów, których 3.4
nie zna:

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

Trafienia ma 32 z 39 plików — czyli praktycznie cały projekt. Najwięcej
`diskset.py` (137), `gwbridge.py` (121), `optical.py` (75), `fat12.py`
(74), `fat16.py` (73), `usbfloppy.py` (73).

Większość to zamiana mechaniczna: f-stringi i adnotacje to ponad 90 %
trafień. Ale `dataclasses` i wyrażenia przypisania trzeba przemyśleć, a nie
podmienić, i dotyczy to każdego pliku z osobna.

### 2. Tkinter nie jest przeszkodą

Z `ttk` interfejs używa wyłącznie `Scrollbar`, `Treeview` i `Style` —
wszystkie są w 3.4. Gdyby kod był zgodny składniowo, GUI by ruszyło.
To jedyna dobra wiadomość tego audytu.

### 3. Prawdziwą przeszkodą jest backend, nie Python

`gwbridge.py` szuka programu przez `shutil.which("gw")` i uruchamia go
przez `subprocess.Popen`. Na XP tego programu nie ma i nie będzie:
`gw.exe` jest budowane PyInstallerem na Pythonie ≥ 3.8, stąd komunikat
„nie jest prawidłową aplikacją Win32".

Port Jaźwca na 3.4 nic by tu nie zmienił — przeniósłby tylko wywołanie
programu, którego brakuje. Klienta protokołu trzeba napisać tak czy
inaczej, a to jest główna praca tego projektu.

### 4. Własny klient protokołu jest wykonalny

Greaseweazle zgłasza się jako zwykły port szeregowy (CDC), co na DIAG już
potwierdzono. Protokół to proste pakiety bajtowe: komendy `Reset`,
`SetBusType`, zapytanie o firmware zwracające prędkość USB, typ i takt
mikrokontrolera, ilość SRAM i rozmiar bufora USB. Istnieje niezależna
implementacja w Ruście, nieafiliowana z projektem Keira Frasera — dowód,
że da się to napisać poza oficjalnymi narzędziami. FluxEngine rozmawia
z Greaseweazle tak samo, przez wskazany port COM.

Zastrzeżenie z dokumentacji tej biblioteki warto wziąć poważnie: surowy
protokół wymaga głębszej wiedzy niż oficjalny wiersz poleceń i bez
dostrajania wejść i wyjść prawdopodobnie nie da zadowalających wyników.
Czyli rozmowa z urządzeniem to część łatwa. Trudna to dekodowanie
strumienia flux na sektory — i to ona zdecyduje o powodzeniu.

## Trzy drogi i rekomendacja

Plan wyjściowy stawiał wybór: adaptacja źródeł do 3.4 albo natywny backend
C/C++. Audyt pokazuje, że właściwa jest trzecia.

**1. Port całego Jaźwca na 3.4.** 821 miejsc w 32 plikach, a potem
utrzymywanie dwóch wersji każdego modułu bez końca — każda zmiana na
`main` rozjeżdża port. Odpada nie z powodu nakładu jednorazowego, tylko
kosztu stałego.

**2. Natywny backend C/C++.** Oznacza napisanie od zera protokołu,
dekodera MFM i interfejsu. Więcej pracy niż w Pythonie, bez korzyści:
wąskim gardłem nie jest wydajność kodu, tylko USB i obroty napędu.

**3. Osobne małe narzędzie — rekomendacja.** Python 3.4 plus `pyserial`
plus własny klient protokołu. Nie port Jaźwca, lecz program, który dzieli
z nim format obrazów i raportów, a nie kod. MVP z planu wyjściowego — CLI
`info` na COM3, wyłącznie zapytania diagnostyczne, bez zapisu i bez
zmiany firmware — jest dokładnie właściwym pierwszym krokiem.

Jeden moduł wart przeniesienia to `fat12.py`: czysty Python bez
zależności, 74 trafienia na 1628 wierszy. Reszta Jaźwca na XP nie jest
potrzebna — VHD, ISO i dyski twarde nie mają tam zastosowania.

## Pytanie do rozstrzygnięcia przed implementacją

Plan przewiduje na tym samym DIAG dual boot z Debianem XFCE, gdzie Jaźwiec
działa natywnie i bez żadnej z powyższych prac. Odczyt dyskietek na tej
maszynie jest więc już rozwiązany — innym systemem, ale na tym samym
sprzęcie i z tym samym Greaseweazle.

To zmienia pytanie. Czy celem jest **czytać dyskietki na DIAG** (wtedy
projekt jest zbędny), czy **żeby Jaźwiec działał pod XP** (wtedy jest to
projekt sam w sobie, robiony dla samej rzeczy, i to jest w porządku — ale
zakres powinien być wtedy mały i świadomie taki).

Przy drugiej odpowiedzi rozsądny zakres to: odczyt dyskietki do obrazu
i raport. Bez zapisu, bez formatowania, bez kompletu dyskietek.

## Zasady

Bez podmieniania bibliotek systemowych, nieoficjalnych rozszerzeń jądra,
zmiany firmware i wyłączania zabezpieczeń. Firmware 1.6 zostaje bez zmian.
Narzędzia pobierane z oficjalnych źródeł przez HTTPS, z weryfikacją
podpisów i sum kontrolnych.

Rozdzielenie kodu interfejsu od backendu utrzymane. Wersja współczesna bez
regresji — `legacy/zgodnosc34.py` uruchamiany po każdej zmianie, żeby
wiedzieć, czy rozjazd rośnie.

Raport nie oznacza PASS dlatego, że liczba uszkodzonych sektorów wynosi
zero. Weryfikowany jest kod zakończenia i kompletność odczytu — ta sama
zasada, która w wersji współczesnej wyszła dopiero na prawdziwych
dyskietkach.

## Etapy

1. MVP: CLI `info` — otwarcie COM3, zapytanie o firmware, wypisanie
   odpowiedzi. Same zapytania, nic destrukcyjnego.
2. Diagnostyka napędu: obroty, indeks, seek, głowice.
3. Odczyt strumienia flux i dekodowanie do sektorów; FAT12 i formaty PC
   360 KB, 720 KB, 1,2 MB, 1,44 MB.
4. Raporty: mapa ścieżek i sektorów, wielokrotny odczyt i scalanie.
5. Interfejs, kompilacja x86 offline, testy regresji.
6. Porównanie obrazów i raportów z oficjalnym `gw` pod Debianem na tym
   samym sprzęcie i tych samych dyskietkach. Wydanie dopiero po
   potwierdzeniu zgodności.

Zapis na nośnik dopiero po punkcie 6, jeśli w ogóle.
