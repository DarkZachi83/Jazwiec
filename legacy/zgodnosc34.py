"""
Audyt zgodnosci kodu Jazwca z Pythonem 3.4 - ostatnia wersja dzialajaca na XP.

Python 3.5 i nowsze wymagaja Visty, wiec gdyby Jazwiec mial ruszyc na XP
w obecnej postaci, caly kod musialby sie skompilowac pod 3.4. Skrypt liczy,
ile razy kod uzywa skladni i modulow, ktorych 3.4 nie zna.

Nie uruchamia kodu - czyta drzewo skladniowe. Interesuje nas skala pracy,
nie lista bledow do poprawienia po kolei.
"""

import ast
import os
import sys
from collections import Counter, defaultdict

# Moduly biblioteki standardowej, ktorych w 3.4 nie ma
MODULY_PO_34 = {
    "typing": "3.5",
    "dataclasses": "3.7",
    "secrets": "3.6",
    "contextvars": "3.7",
    "zoneinfo": "3.9",
    "graphlib": "3.9",
    "importlib.metadata": "3.8",
    "tomllib": "3.11",
}

# Nazwy wbudowane, ktore w adnotacjach daja skladnie PEP 585 (3.9)
WBUDOWANE_GENERYKI = {"list", "dict", "set", "tuple", "frozenset", "type"}


class Audytor(ast.NodeVisitor):
    def __init__(self):
        self.znaleziska = Counter()
        self.przyklady = defaultdict(list)

    def zapisz(self, cecha, wersja, wezel, tresc=""):
        klucz = f"{cecha} (od {wersja})"
        self.znaleziska[klucz] += 1
        if len(self.przyklady[klucz]) < 2:
            self.przyklady[klucz].append((wezel.lineno, tresc))

    # --- skladnia ---

    def visit_JoinedStr(self, wezel):
        self.zapisz("f-string", "3.6", wezel)
        self.generic_visit(wezel)

    def visit_AnnAssign(self, wezel):
        self.zapisz("adnotacja zmiennej", "3.6", wezel)
        self.generic_visit(wezel)

    def visit_NamedExpr(self, wezel):
        self.zapisz("wyrazenie przypisania :=", "3.8", wezel)
        self.generic_visit(wezel)

    def visit_Match(self, wezel):
        self.zapisz("instrukcja match", "3.10", wezel)
        self.generic_visit(wezel)

    def visit_AsyncFunctionDef(self, wezel):
        self.zapisz("async def", "3.5", wezel)
        self.generic_visit(wezel)

    def visit_Await(self, wezel):
        self.zapisz("await", "3.5", wezel)
        self.generic_visit(wezel)

    def visit_arguments(self, wezel):
        if getattr(wezel, "posonlyargs", None):
            self.zapisz("argumenty tylko pozycyjne /", "3.8", wezel.posonlyargs[0])
        self.generic_visit(wezel)

    def visit_FunctionDef(self, wezel):
        # adnotacje w sygnaturze istnieja od 3.0, ale ich tresc moze byc nowa
        for adnotacja in [a.annotation for a in wezel.args.args if a.annotation]:
            self._sprawdz_adnotacje(adnotacja)
        if wezel.returns:
            self._sprawdz_adnotacje(wezel.returns)
        self.generic_visit(wezel)

    def _sprawdz_adnotacje(self, wezel):
        for pod in ast.walk(wezel):
            if isinstance(pod, ast.Subscript):
                podstawa = pod.value
                if isinstance(podstawa, ast.Name) and podstawa.id in WBUDOWANE_GENERYKI:
                    self.zapisz("generyk wbudowany w adnotacji (list[str])",
                                "3.9", pod, podstawa.id)
            if isinstance(pod, ast.BinOp) and isinstance(pod.op, ast.BitOr):
                self.zapisz("unia w adnotacji (X | Y)", "3.10", pod)

    # --- rozpakowywanie PEP 448 ---

    def visit_Dict(self, wezel):
        if any(k is None for k in wezel.keys):
            self.zapisz("rozpakowanie slownika {**a}", "3.5", wezel)
        self.generic_visit(wezel)

    def visit_Call(self, wezel):
        gwiazdki = sum(1 for a in wezel.args if isinstance(a, ast.Starred))
        if gwiazdki > 1:
            self.zapisz("kilka *args w jednym wywolaniu", "3.5", wezel)
        self.generic_visit(wezel)

    # --- importy ---

    def visit_Import(self, wezel):
        for nazwa in wezel.names:
            self._sprawdz_modul(nazwa.name, wezel)
        self.generic_visit(wezel)

    def visit_ImportFrom(self, wezel):
        if wezel.module:
            self._sprawdz_modul(wezel.module, wezel)
        self.generic_visit(wezel)

    def _sprawdz_modul(self, nazwa, wezel):
        for modul, wersja in MODULY_PO_34.items():
            if nazwa == modul or nazwa.startswith(modul + "."):
                self.zapisz(f"import {modul}", wersja, wezel, nazwa)


def zbadaj(katalog):
    wyniki = {}
    laczne = Counter()
    przyklady = defaultdict(list)
    wiersze_razem = 0

    for korzen, katalogi, pliki in os.walk(katalog):
        katalogi[:] = [k for k in katalogi if k not in (".git", "__pycache__")]
        for plik in sorted(pliki):
            if not plik.endswith(".py"):
                continue
            sciezka = os.path.join(korzen, plik)
            with open(sciezka, encoding="utf-8") as uchwyt:
                zrodlo = uchwyt.read()
            wiersze = zrodlo.count("\n")
            wiersze_razem += wiersze
            audytor = Audytor()
            audytor.visit(ast.parse(zrodlo, filename=sciezka))
            wzgledna = os.path.relpath(sciezka, katalog)
            wyniki[wzgledna] = (wiersze, sum(audytor.znaleziska.values()))
            laczne.update(audytor.znaleziska)
            for klucz, lista in audytor.przyklady.items():
                for numer, tresc in lista:
                    if len(przyklady[klucz]) < 3:
                        przyklady[klucz].append(f"{wzgledna}:{numer} {tresc}".strip())

    return wyniki, laczne, przyklady, wiersze_razem


def main():
    katalog = sys.argv[1]
    wyniki, laczne, przyklady, wiersze_razem = zbadaj(katalog)

    print(f"Przebadano {len(wyniki)} plikow, {wiersze_razem} wierszy\n")

    print("=== Uzycia skladni i modulow nieznanych Pythonowi 3.4 ===")
    for klucz, ile in laczne.most_common():
        print(f"{ile:6}  {klucz}")
        for przyklad in przyklady[klucz][:2]:
            print(f"          {przyklad}")
    print(f"\nRazem: {sum(laczne.values())} miejsc do przepisania\n")

    print("=== Rozklad na pliki (tylko te z trafieniami) ===")
    posortowane = sorted(wyniki.items(), key=lambda p: -p[1][1])
    for nazwa, (wiersze, trafienia) in posortowane:
        if trafienia:
            print(f"{trafienia:6}  {nazwa}  ({wiersze} wierszy)")
    czyste = [n for n, (_, t) in wyniki.items() if not t]
    print(f"\nBez trafien: {len(czyste)} plikow")


if __name__ == "__main__":
    main()
