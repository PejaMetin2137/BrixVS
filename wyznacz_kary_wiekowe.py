import csv
import os
import statistics
from datetime import date

PLIK_CENY = os.path.join("dane", "ceny_bricklink.csv")
PLIK_WYNIK = "kary_wiekowe.csv"
PRZEDZIALY = [(0, 10), (11, 15), (16, 99)]
MIN_TRANSAKCJI_ZESTAW, MIN_TRANSAKCJI_ELEMENT = 3, 2

# Zestawy ze zbioru testowego pracy - nie moga wplywac na kary
ZESTAWY_TESTOWE = {
    f"{n}-1" for n in (
        "4504 6205 7256 7259 7656 7657 7669 7670 7675 7748 7749 7869 7930 7931 "
        "7957 7959 8014 8016 8018 8039 8085 8091 8096 8129 75309"
    ).split()
}


def udzial(cena, transakcje, cena_zestawu, transakcje_zestawu):
    cena, transakcje = float(cena or 0), float(transakcje or 0)
    cena_zestawu, transakcje_zestawu = float(cena_zestawu or 0), float(transakcje_zestawu or 0)
    if transakcje_zestawu < MIN_TRANSAKCJI_ZESTAW or cena_zestawu <= 0:
        return None
    if transakcje < MIN_TRANSAKCJI_ELEMENT or cena <= 0:
        return None
    return cena / cena_zestawu


def main():
    with open(PLIK_CENY, newline="", encoding="utf-8") as f:
        ceny = [c for c in csv.DictReader(f, delimiter=";") if c["numer"] not in ZESTAWY_TESTOWE]

    rok = date.today().year
    wyniki = []
    for kod, kol_cena, kol_tr in (
        ("MISSING_BOX", "cena_pudelka", "transakcje_pudelka"),
        ("MISSING_MANUAL", "cena_instrukcji", "transakcje_instrukcji"),
    ):
        punkty = []
        for c in ceny:
            u = udzial(c[kol_cena], c[kol_tr], c["cena_zestawu"], c["transakcje_zestawu"])
            if u is not None:
                punkty.append((rok - int(c["rok_wydania"]), u))
        for wiek_od, wiek_do in PRZEDZIALY:
            wartosci = [u for w, u in punkty if wiek_od <= w <= wiek_do]
            if wartosci:
                kara = round(statistics.median(wartosci), 3)
                wyniki.append({"kod_wady": kod, "wiek_od": wiek_od, "wiek_do": wiek_do, "kara": kara})
                print(f"{kod:15} {wiek_od:2d}-{wiek_do:2d} lat: {kara * 100:5.1f}%  (n={len(wartosci)})")

    with open(PLIK_WYNIK, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["kod_wady", "wiek_od", "wiek_do", "kara"], delimiter=";")
        w.writeheader()
        w.writerows(wyniki)
    print(f"Zapisano {PLIK_WYNIK}")


if __name__ == "__main__":
    main()
