import argparse
import csv
import html
import json
import math
import os
import statistics
import sys

from csv_utils import clear_percent
from pricing import czy_brak, mediana_odporna, oblicz_wycene, wyznacz_korekte_bazowa

# Ewaluacja: (a) mediana BrickLink, (b) algorytm z korekta osobno dla SET i MINIFIG, (b wspolna) - porownanie

PLIK_ZBIOR = os.path.join("dane", "zbior_badawczy.csv")
PLIK_CACHE = os.path.join("dane", "cache_bricklink.json")
PLIK_WYNIKI = os.path.join("dane", "wyniki_wyceny.csv")
PLIK_PODSUMOWANIE = os.path.join("dane", "podsumowanie_ewaluacji.csv")
PLIK_WILCOXON = os.path.join("dane", "test_wilcoxona.csv")
PLIK_WADY = os.path.join("dane", "damage_table_badanie.csv")
PLIK_KARY = "kary_wiekowe.csv"

PROG_PRZEDMIOT = 5
PROG_CZESC = 2
ZRODLA = [("sold", "europe", "sprzedaz_europa"), ("sold", None, "sprzedaz_swiat"), ("stock", None, "oferty")]


class DaneBrickLink:
    def __init__(self, online):
        self.online = online
        self.klient = None
        self.nowe = 0
        self.brak_w_cache = 0
        self.cache = {}
        if os.path.exists(PLIK_CACHE):
            with open(PLIK_CACHE, encoding="utf-8") as f:
                self.cache = json.load(f)

    def zapisz(self):
        with open(PLIK_CACHE, "w", encoding="utf-8") as f:
            json.dump(self.cache, f, ensure_ascii=False)

    # Odpowiedz z cache albo z API (tylko w trybie --pobierz)
    def _dane(self, klucz, funkcja):
        if klucz in self.cache:
            return self.cache[klucz]
        if not self.online:
            self.brak_w_cache += 1
            return None
        if self.klient is None:
            from bricklink_client import BrickLinkClient

            self.klient = BrickLinkClient()
        wynik = funkcja(self.klient)
        self.cache[klucz] = wynik
        self.nowe += 1
        if self.nowe % 10 == 0:
            self.zapisz()
        return wynik

    def ceny(self, typ, numer, rodzaj, region):
        def pobierz(k):
            params = {"guide_type": rodzaj, "new_or_used": "U", "currency_code": k.waluta}
            if region:
                params["region"] = region
            dane = k._get(f"/items/{typ}/{numer}/price", params)
            if not dane:
                return []
            return [float(t["unit_price"]) for t in dane.get("price_detail", []) if t.get("unit_price")]

        return self._dane(f"ceny|{typ}|{numer}|{rodzaj}|{region or 'swiat'}", pobierz)

    def rok(self, typ, numer):
        def pobierz(k):
            dane = k._get(f"/items/{typ}/{numer}")
            return dane.get("year_released") if dane else None

        return self._dane(f"rok|{typ}|{numer}", pobierz)

    def minifigurki(self, numer):
        def pobierz(k):
            figurki = {}
            for grupa in k._get(f"/items/SET/{numer}/subsets") or []:
                for poz in grupa.get("entries", []):
                    item = poz.get("item", {})
                    if item.get("type") != "MINIFIG" or poz.get("is_alternate") or poz.get("is_counterpart"):
                        continue
                    f = figurki.setdefault(item["no"], {"numer": item["no"], "nazwa": html.unescape(item.get("name", "")), "ilosc": 0})
                    f["ilosc"] += int(poz.get("quantity") or 1)
            return list(figurki.values())

        return self._dane(f"minifigurki|{numer}", pobierz)


def cena_rynkowa(bl, typ, numer, prog, z_ofertami=True):
    for rodzaj, region, nazwa in ZRODLA:
        if rodzaj == "stock" and not z_ofertami:
            break
        ceny = bl.ceny(typ, numer, rodzaj, region)
        if ceny and len(ceny) >= (prog if rodzaj == "sold" else 1):
            return mediana_odporna(ceny), len(ceny), nazwa
    return None, 0, "brak"


def wczytaj_csv(sciezka, kodowanie="utf-8-sig"):
    with open(sciezka, newline="", encoding=kodowanie) as f:
        return list(csv.DictReader(f, delimiter=";"))


def zapisz_csv(sciezka, wiersze):
    with open(sciezka, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(wiersze[0].keys()), delimiter=";")
        w.writeheader()
        w.writerows(wiersze)


def wczytaj_slowniki():
    slownik = {r["kod_wady"].strip().upper(): clear_percent(r["kara_procentowa"]) for r in wczytaj_csv(PLIK_WADY)}
    kary = {}
    if os.path.exists(PLIK_KARY):
        for r in wczytaj_csv(PLIK_KARY):
            kary.setdefault(r["kod_wady"].strip().upper(), []).append((int(r["wiek_od"]), int(r["wiek_do"]), float(r["kara"])))
    return slownik, kary


def dopasuj_brakujace(figurki, opis):
    opis = (opis or "").strip()
    if not opis:
        return [], []
    if opis.upper() == "ALL":
        return list(figurki), []
    wyjatek = opis.upper().startswith("ALL_EXCEPT:")
    tekst = opis.split(":", 1)[1] if wyjatek else opis
    slowa = [s.strip().lower() for s in tekst.split("|") if s.strip()]
    pasuje = lambda f: any(s in f["nazwa"].lower() for s in slowa)
    niedopasowane = [s for s in slowa if not any(s in f["nazwa"].lower() for f in figurki)]
    brakujace = [f for f in figurki if pasuje(f) != wyjatek]
    return brakujace, niedopasowane


def przygotuj(bl, rekordy, prog, slownik, kary):
    dane, uwagi = [], []
    for i, r in enumerate(rekordy, 1):
        typ, numer = r["typ"], r["numer_bl"]
        if bl.online:
            print(f"  [{i}/{len(rekordy)}] {numer} {r['nazwa'][:40]}")
            for rodzaj, region, _ in ZRODLA:
                bl.ceny(typ, numer, rodzaj, region)
        mediana, n, zrodlo = cena_rynkowa(bl, typ, numer, prog)
        d = {"r": r, "mediana": mediana, "n": n, "zrodlo": zrodlo, "rok": None, "wady": [], "braki": [], "ceny_mf": None, "brak_mf": []}
        dane.append(d)
        if r["zbior"] == "kalibracyjny":
            continue

        d["rok"] = bl.rok(typ, numer)
        kody = [k.strip().upper() for k in r["kody_wad"].split(",") if k.strip()]
        for kod in kody:
            if kod not in slownik:
                raise SystemExit(f"Wiersz {r['wiersz_arkusza']}: kodu {kod} nie ma w {PLIK_WADY}")
            wpis = {"kod_wady": kod, "kara_domyslna": slownik[kod], "przedzialy": kary.get(kod, [])}
            if not czy_brak(kod):
                d["wady"].append(wpis)
                continue
            czesc = {"MISSING_BOX": "ORIGINAL_BOX", "MISSING_MANUAL": "INSTRUCTION"}.get(kod)
            if czesc and typ == "SET":
                wpis["cena"] = cena_rynkowa(bl, czesc, numer, PROG_CZESC, z_ofertami=False)[0]
            d["braki"].append(wpis)

        if typ != "SET":
            continue
        figurki = bl.minifigurki(numer) or []
        for f in figurki:
            f["cena"] = cena_rynkowa(bl, "MINIFIG", f["numer"], PROG_CZESC)[0]
        brakujace, niedopasowane = dopasuj_brakujace(figurki, r["brakujace_minifigurki"])
        if niedopasowane:
            uwagi.append(f"Wiersz {r['wiersz_arkusza']} ({numer}): nie znaleziono minifigurek dla: {', '.join(niedopasowane)}")
        suma_ilosci = sum(f["ilosc"] for f in figurki) or 1
        for f in brakujace:
            d["braki"].append({
                "kod_wady": f"MINIFIG {f['numer']}",
                "cena": f["cena"] * f["ilosc"] if f["cena"] else None,
                "kara_domyslna": slownik.get("MISSING_MINIFIGURES", 0.4) * f["ilosc"] / suma_ilosci,
            })
        numery_brakujacych = {f["numer"] for f in brakujace}
        d["ceny_mf"] = [f["cena"] * f["ilosc"] for f in figurki if f["numer"] not in numery_brakujacych and f["cena"]]
        d["brak_mf"] = [f"{f['numer']} {f['nazwa'][:30]}" for f in brakujace]
    return dane, uwagi


def miary(pary):
    if not pary:
        return {"n": 0, "MAPE": None, "MdAPE": None, "MAE": None}
    ape = [abs(w - c) / c for w, c in pary]
    return {
        "n": len(pary),
        "MAPE": round(100 * statistics.mean(ape), 1),
        "MdAPE": round(100 * statistics.median(ape), 1),
        "MAE": round(statistics.mean(abs(w - c) for w, c in pary), 2),
    }


# Test Wilcoxona dla par (aproksymacja normalna z poprawka na remisy i ciaglosc)
def test_wilcoxona(a, b):
    roznice = [x - y for x, y in zip(a, b) if x != y]
    n = len(roznice)
    if n < 6:
        return None
    kolejnosc = sorted(range(n), key=lambda i: abs(roznice[i]))
    rangi, i, poprawka = [0.0] * n, 0, 0.0
    while i < n:
        j = i
        while j + 1 < n and abs(roznice[kolejnosc[j + 1]]) == abs(roznice[kolejnosc[i]]):
            j += 1
        for k in range(i, j + 1):
            rangi[kolejnosc[k]] = (i + j + 2) / 2
        t = j - i + 1
        poprawka += t ** 3 - t
        i = j + 1
    w_plus = sum(r for r, d in zip(rangi, roznice) if d > 0)
    srednia = n * (n + 1) / 4
    odchylenie = math.sqrt(n * (n + 1) * (2 * n + 1) / 24 - poprawka / 48)
    z = (w_plus - srednia - math.copysign(0.5, w_plus - srednia)) / odchylenie if odchylenie else 0.0
    p = math.erfc(abs(z) / math.sqrt(2))
    try:
        from scipy.stats import wilcoxon

        p_scipy = round(float(wilcoxon(a, b).pvalue), 4)
    except ImportError:
        p_scipy = ""
    return {"n_par": n, "W_plus": w_plus, "z": round(z, 3), "p": round(p, 4), "p_scipy": p_scipy}


def licz(dane, uwagi, prog):
    kalibracja = [(d["r"]["typ"], float(d["r"]["cena_sprzedazy_pln"]), d["mediana"]) for d in dane
                  if d["r"]["zbior"] == "kalibracyjny" and d["mediana"] and d["zrodlo"] != "oferty"]
    korekta_wspolna = wyznacz_korekte_bazowa([(c, m) for _, c, m in kalibracja]) or 1.0
    korekty = {typ: wyznacz_korekte_bazowa([(c, m) for t, c, m in kalibracja if t == typ]) or korekta_wspolna
               for typ in ("SET", "MINIFIG")}

    wyniki = []
    for d in dane:
        r = d["r"]
        cena = float(r["cena_sprzedazy_pln"])
        wiersz = {
            "wiersz_arkusza": r["wiersz_arkusza"], "numer_bl": r["numer_bl"], "nazwa": r["nazwa"], "typ": r["typ"],
            "zbior": r["zbior"], "cena_sprzedazy": cena, "mediana_bl": d["mediana"] and round(d["mediana"], 2),
            "liczba_transakcji": d["n"], "zrodlo_ceny": d["zrodlo"], "rok_wydania": d["rok"] or "",
            "kody_wad": r["kody_wad"], "brakujace_minifigurki": " / ".join(d["brak_mf"]),
            "liczba_wad_i_brakow": len([k for k in r["kody_wad"].split(",") if k.strip()]) + (1 if d["brak_mf"] else 0),
            "wycena_a": "", "wycena_b": "", "ape_a": "", "ape_b": "", "wycena_b_wspolna": "", "ape_b_wspolna": "",
            "iloczyn_wad": "", "udzial_brakow": "", "w_min": "", "dolna_granica": "",
        }
        if d["mediana"]:
            rok_sprzedazy = int(r["data_sprzedazy"][:4])
            b = oblicz_wycene(d["mediana"], d["wady"], d["braki"], d["ceny_mf"], korekty[r["typ"]], d["rok"], rok_sprzedazy)
            b_wsp = oblicz_wycene(d["mediana"], d["wady"], d["braki"], d["ceny_mf"], korekta_wspolna, d["rok"], rok_sprzedazy)
            wiersz.update({
                "wycena_a": round(d["mediana"], 2), "wycena_b": b["wycena_algorytmu"],
                "ape_a": round(abs(d["mediana"] - cena) / cena, 4),
                "ape_b": round(abs(b["wycena_algorytmu"] - cena) / cena, 4),
                "wycena_b_wspolna": b_wsp["wycena_algorytmu"],
                "ape_b_wspolna": round(abs(b_wsp["wycena_algorytmu"] - cena) / cena, 4),
                "iloczyn_wad": b["iloczyn_wad"], "udzial_brakow": b["udzial_brakow"],
                "w_min": b["w_min"], "dolna_granica": "tak" if b["dolna_granica_zastosowana"] else "nie",
            })
        wyniki.append(wiersz)
    zapisz_csv(PLIK_WYNIKI, wyniki)

    test = [w for w in wyniki if w["zbior"] != "kalibracyjny" and w["wycena_a"] != ""]
    grupy = [
        ("testowe - razem", test),
        ("testowy bez wad", [w for w in test if w["zbior"] == "testowy_bez_wad"]),
        ("testowy z wadami lub brakami", [w for w in test if w["zbior"] == "testowy_z_wadami"]),
        ("testowe - zestawy", [w for w in test if w["typ"] == "SET"]),
        ("testowe - minifigurki", [w for w in test if w["typ"] == "MINIFIG"]),
    ]
    for liczba, etykieta in ((0, "0"), (1, "1"), (2, "2"), (3, "3 i wiecej")):
        grupy.append((f"testowe - wady i braki: {etykieta}",
                      [w for w in test if min(w["liczba_wad_i_brakow"], 3) == liczba]))
    for _, _, nazwa in ZRODLA:
        grupy.append((f"testowe - cena z: {nazwa}", [w for w in test if w["zrodlo_ceny"] == nazwa]))
    grupy.append(("kalibracyjny (w probie)", [w for w in wyniki if w["zbior"] == "kalibracyjny" and w["wycena_a"] != ""]))

    podsumowanie = []
    for nazwa, wiersze in grupy:
        a = miary([(w["wycena_a"], w["cena_sprzedazy"]) for w in wiersze])
        b = miary([(w["wycena_b"], w["cena_sprzedazy"]) for w in wiersze])
        bw = miary([(w["wycena_b_wspolna"], w["cena_sprzedazy"]) for w in wiersze])
        podsumowanie.append({"grupa": nazwa, "n": a["n"], "MAPE_a": a["MAPE"], "MdAPE_a": a["MdAPE"], "MAE_a": a["MAE"],
                             "MAPE_b": b["MAPE"], "MdAPE_b": b["MdAPE"], "MAE_b": b["MAE"],
                             "MAPE_b_wspolna": bw["MAPE"], "MdAPE_b_wspolna": bw["MdAPE"], "MAE_b_wspolna": bw["MAE"]})
    zapisz_csv(PLIK_PODSUMOWANIE, podsumowanie)

    testy = []
    for nazwa, wiersze in grupy[:3]:
        wynik = test_wilcoxona([w["ape_a"] for w in wiersze], [w["ape_b"] for w in wiersze])
        if wynik:
            lepsze_b = sum(1 for w in wiersze if w["ape_b"] < w["ape_a"])
            testy.append({"grupa": nazwa, "n": len(wiersze), "b_lepsze_niz_a": lepsze_b, **wynik})
    if testy:
        zapisz_csv(PLIK_WILCOXON, testy)

    pominiete = [w for w in wyniki if w["wycena_a"] == ""]
    print(f"\nProg liczby transakcji: n >= {prog}")
    for typ in ("SET", "MINIFIG"):
        n = sum(1 for t, _, _ in kalibracja if t == typ)
        print(f"Korekta bazowa {typ}: {korekty[typ]:.4f} (z {n} rekordow) - wpisz do .env jako KOREKTA_BAZOWA_{typ}")
    print(f"Korekta wspolna (porownanie): {korekta_wspolna:.4f} (z {len(kalibracja)} rekordow) - KOREKTA_BAZOWA")
    print(f"\n{'Grupa':42} {'n':>3} | {'MAPE a':>7} {'MdAPE a':>8} {'MAE a':>8} | {'MAPE b':>7} {'MdAPE b':>8} {'MAE b':>8}"
          f" | {'b wspolna: MAPE':>15} {'MdAPE':>6}")
    for p in podsumowanie:
        if p["n"]:
            print(f"{p['grupa']:42} {p['n']:>3} | {p['MAPE_a']:>6}% {p['MdAPE_a']:>7}% {p['MAE_a']:>8} | "
                  f"{p['MAPE_b']:>6}% {p['MdAPE_b']:>7}% {p['MAE_b']:>8} | {p['MAPE_b_wspolna']:>14}% {p['MdAPE_b_wspolna']:>5}%")
    print("\nTest Wilcoxona (APE a vs APE b):")
    for t in testy:
        print(f"  {t['grupa']:32} n={t['n']:>2}, b lepsze w {t['b_lepsze_niz_a']}, z={t['z']}, p={t['p']}"
              + (f" (SciPy: {t['p_scipy']})" if t["p_scipy"] != "" else ""))
    for u in uwagi:
        print(f"UWAGA: {u}")
    for w in pominiete:
        print(f"UWAGA: brak ceny BrickLink dla wiersza {w['wiersz_arkusza']} ({w['numer_bl']}) - pominiety")
    print(f"\nZapisano: {PLIK_WYNIKI}, {PLIK_PODSUMOWANIE}, {PLIK_WILCOXON}")


def main():
    parser = argparse.ArgumentParser(description="Ewaluacja modelu wyceny na zbiorze badawczym")
    tryb = parser.add_mutually_exclusive_group(required=True)
    tryb.add_argument("--pobierz", action="store_true", help="pobierz dane z BrickLink do cache")
    tryb.add_argument("--licz", action="store_true", help="policz wyceny i miary bledu z cache")
    parser.add_argument("--prog", type=int, default=PROG_PRZEDMIOT, help="minimalna liczba transakcji (domyslnie 5)")
    args = parser.parse_args()

    rekordy = wczytaj_csv(PLIK_ZBIOR, "utf-8")
    slownik, kary = wczytaj_slowniki()
    bl = DaneBrickLink(online=args.pobierz)

    if args.pobierz:
        from bricklink_client import BrickLinkError

        print(f"Pobieranie danych dla {len(rekordy)} rekordow (w cache: {len(bl.cache)} odpowiedzi)")
        try:
            przygotuj(bl, rekordy, args.prog, slownik, kary)
        except (BrickLinkError, KeyboardInterrupt) as e:
            bl.zapisz()
            print(f"\nPrzerwano: {e}")
            if "TOKEN_IP" in str(e):
                print("Zmien IP tokenu na stronie BrickLink API i uruchom ponownie.")
            print(f"Zapisano {len(bl.cache)} odpowiedzi - ponowne uruchomienie dokonczy pobieranie.")
            sys.exit(1)
        bl.zapisz()
        print(f"\nGotowe: {bl.nowe} nowych zapytan, {len(bl.cache)} odpowiedzi w {PLIK_CACHE}")
        print("Teraz uruchom: python ewaluacja.py --licz")
        return

    dane, uwagi = przygotuj(bl, rekordy, args.prog, slownik, kary)
    if bl.brak_w_cache:
        print(f"UWAGA: {bl.brak_w_cache} danych brakuje w cache - najpierw uruchom: python ewaluacja.py --pobierz")
    licz(dane, uwagi, args.prog)


if __name__ == "__main__":
    main()
