import os
import statistics
from datetime import date
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

# Model wyceny (wzor 2.1): W = max(P_ref * prod(1 - k_i) * (1 - b), W_min)

UDZIAL_W_MIN_DOMYSLNY = 0.10
MAKS_UDZIAL_BRAKOW = 0.95
PREFIKSY_BRAKOW = ("MISSING_", "INCOMPLETE")

Przedzial = Tuple[int, int, float]


def korekta_bazowa_z_env(typ_przedmiotu: Optional[str] = None) -> float:
    nazwy = [f"KOREKTA_BAZOWA_{typ_przedmiotu.upper()}"] if typ_przedmiotu else []
    for nazwa in nazwy + ["KOREKTA_BAZOWA"]:
        try:
            wartosc = os.getenv(nazwa)
            if wartosc:
                return float(wartosc)
        except ValueError:
            pass
    return 1.0


def czy_brak(kod_wady: str) -> bool:
    return kod_wady.upper().startswith(PREFIKSY_BRAKOW)


def wiek_przedmiotu(rok_wydania: Optional[int], rok_biezacy: Optional[int] = None) -> Optional[int]:
    if rok_wydania is None:
        return None
    rok_biezacy = rok_biezacy or date.today().year
    return max(rok_biezacy - rok_wydania, 0)


def kara_dla_wady(
    kara_domyslna: float, przedzialy: Sequence[Przedzial], wiek: Optional[int]
) -> Tuple[float, str]:
    if wiek is not None:
        for wiek_od, wiek_do, kara in przedzialy:
            if wiek_od <= wiek <= wiek_do:
                return kara, f"wiek {wiek_od}-{wiek_do} lat"
    return kara_domyslna, "slownik"


# Mediana po usunieciu obserwacji odstajacych (regula Tukeya, 1.5 IQR)
def mediana_odporna(ceny: Iterable[float], min_obserwacji: int = 1) -> Optional[float]:
    dane = sorted(float(c) for c in ceny if c is not None and float(c) > 0)
    if len(dane) < min_obserwacji or not dane:
        return None
    if len(dane) >= 4:
        q1, _, q3 = statistics.quantiles(dane, n=4, method="inclusive")
        iqr = q3 - q1
        dane = [c for c in dane if q1 - 1.5 * iqr <= c <= q3 + 1.5 * iqr]
    return statistics.median(dane)


# Kalibracja: mediana stosunku ceny sprzedazy do mediany BrickLink (osobno SET i MINIFIG w .env)
def wyznacz_korekte_bazowa(pary: Iterable[Tuple[float, float]]) -> Optional[float]:
    ilorazy = [sprzedaz / mediana for sprzedaz, mediana in pary if sprzedaz and mediana]
    return statistics.median(ilorazy) if ilorazy else None


def oblicz_wycene(
    cena_bazowa: float,
    wady: List[Dict],
    braki: Optional[List[Dict]] = None,
    ceny_minifigurek: Optional[List[float]] = None,
    korekta_bazowa: Optional[float] = None,
    rok_wydania: Optional[int] = None,
    rok_biezacy: Optional[int] = None,
    typ_przedmiotu: Optional[str] = None,
) -> Dict:
    braki = braki or []
    korekta = korekta_bazowa if korekta_bazowa is not None else korekta_bazowa_z_env(typ_przedmiotu)
    wiek = wiek_przedmiotu(rok_wydania, rok_biezacy)
    p_ref = cena_bazowa * korekta

    szczegoly_wad = []
    iloczyn = 1.0
    for wada in wady:
        k, zrodlo = kara_dla_wady(wada["kara_domyslna"], wada.get("przedzialy", []), wiek)
        iloczyn *= 1 - k
        szczegoly_wad.append({"kod_wady": wada["kod_wady"], "kara": round(k, 4), "zrodlo_kary": zrodlo})

    szczegoly_brakow = []
    b = 0.0
    for brak in braki:
        nazwa = brak.get("kod_wady") or brak.get("opis") or "brak"
        cena = brak.get("cena")
        if cena is not None and p_ref > 0:
            udzial, zrodlo = cena / p_ref, "cena rynkowa"
        else:
            udzial, zrodlo = kara_dla_wady(brak.get("kara_domyslna", 0.0), brak.get("przedzialy", []), wiek)
        b += udzial
        szczegoly_brakow.append({
            "nazwa": nazwa,
            "cena": round(cena, 2) if cena is not None else None,
            "udzial": round(udzial, 4),
            "zrodlo": zrodlo,
        })
    b = min(b, MAKS_UDZIAL_BRAKOW)

    # Dolna granica: minifigurki obecne w egzemplarzu albo staly ulamek P_ref
    ceny_mf = [c for c in (ceny_minifigurek or []) if c]
    if ceny_mf:
        w_min, zrodlo_w_min = min(sum(ceny_mf), p_ref), "minifigurki"
    else:
        w_min, zrodlo_w_min = UDZIAL_W_MIN_DOMYSLNY * p_ref, "ulamek P_ref"

    w_model = p_ref * iloczyn * (1 - b)
    granica = w_model < w_min
    wycena = w_min if granica else w_model

    return {
        "cena_bazowa": round(cena_bazowa, 2),
        "korekta_bazowa": round(korekta, 4),
        "cena_referencyjna": round(p_ref, 2),
        "rok_wydania": rok_wydania,
        "wiek_lat": wiek,
        "wady": szczegoly_wad,
        "braki": szczegoly_brakow,
        "iloczyn_wad": round(iloczyn, 4),
        "udzial_brakow": round(b, 4),
        "w_min": round(w_min, 2),
        "zrodlo_w_min": zrodlo_w_min,
        "dolna_granica_zastosowana": granica,
        "wycena_algorytmu": round(wycena, 2),
    }


# Pobranie wspolczynnikow z bazy i wycena
def wycen_z_bazy(
    db,
    cena_bazowa: float,
    kody_wad: List[str],
    rok_wydania: Optional[int] = None,
    ceny_brakow: Optional[Dict[str, float]] = None,
    ceny_minifigurek: Optional[List[float]] = None,
    korekta_bazowa: Optional[float] = None,
    typ_przedmiotu: Optional[str] = None,
) -> Dict:
    from models import ConditionDefect

    ceny_brakow = {k.upper(): v for k, v in (ceny_brakow or {}).items()}
    kody = list(dict.fromkeys(k.strip().upper() for k in kody_wad if k and k.strip() and k.strip().upper() != "NO_FLAW"))
    rekordy = db.query(ConditionDefect).filter(ConditionDefect.kod_wady.in_(kody)).all() if kody else []
    znalezione = {r.kod_wady: r for r in rekordy}

    nieznane = [k for k in kody if k not in znalezione]
    if nieznane:
        raise ValueError(f"Nieznane kody wad: {', '.join(nieznane)}")

    wady, braki = [], []
    for kod in kody:
        r = znalezione[kod]
        wpis = {
            "kod_wady": kod,
            "kara_domyslna": r.kara_procentowa,
            "przedzialy": [(p.wiek_od, p.wiek_do, p.kara) for p in r.kary_wiekowe],
        }
        if czy_brak(kod):
            wpis["cena"] = ceny_brakow.get(kod)
            braki.append(wpis)
        else:
            wady.append(wpis)

    return oblicz_wycene(
        cena_bazowa, wady, braki, ceny_minifigurek, korekta_bazowa, rok_wydania, typ_przedmiotu=typ_przedmiotu
    )
