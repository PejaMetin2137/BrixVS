import html
import json
import os
import statistics
import threading
import time
from typing import Dict, List, Optional

from bricklink_client import BrickLinkError
from ewaluacja import PROG_CZESC, PROG_PRZEDMIOT, ZRODLA, DaneBrickLink
from pricing import czy_brak, mediana_odporna, oblicz_wycene

# Dane z BrickLink dla frontendu: cena rynkowa z progiem i zrodlami zastepczymi, inwentarz minifigurek, wycena

CZESCI = {"MISSING_BOX": "ORIGINAL_BOX", "MISSING_MANUAL": "INSTRUCTION"}
KOD_BRAKU_FIGUREK = "MISSING_MINIFIGURES"

_blokada = threading.Lock()
_dane = None


class DaneKatalogu(DaneBrickLink):
    # Cache aplikacji: Redis z TTL (cache-aside), a gdy Redis nie dziala - pamiec procesu
    def __init__(self):
        self.online = True
        self.klient = None
        self.nowe = 0
        self.brak_w_cache = 0
        self.ttl = int(os.getenv("BL_CACHE_TTL", 24 * 3600))
        self.pamiec = {}
        self.redis = None
        try:
            import redis

            self.redis = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"), socket_timeout=1)
            self.redis.ping()
        except Exception:
            self.redis = None
        # Opcjonalnie: dane z badania (cache_bricklink.json) jako zapas, np. bez dostepu do API
        self.zapas = {}
        plik = os.getenv("BL_CACHE_SEED")
        if plik and os.path.exists(plik):
            with open(plik, encoding="utf-8") as f:
                self.zapas = json.load(f)

    def zapisz(self):
        pass

    def _dane(self, klucz, funkcja):
        if self.redis is not None:
            try:
                trafienie = self.redis.get(f"bl:{klucz}")
                if trafienie is not None:
                    return json.loads(trafienie)
            except Exception:
                self.redis = None
        wpis = self.pamiec.get(klucz)
        if wpis and time.time() - wpis[0] < self.ttl:
            return wpis[1]
        if klucz in self.zapas:
            return self.zapas[klucz]
        if self.klient is None:
            from bricklink_client import BrickLinkClient

            self.klient = BrickLinkClient()
        wynik = funkcja(self.klient)
        self.pamiec[klucz] = (time.time(), wynik)
        if self.redis is not None:
            try:
                self.redis.set(f"bl:{klucz}", json.dumps(wynik), ex=self.ttl)
            except Exception:
                self.redis = None
        return wynik

    def info(self, typ, numer):
        def pobierz(k):
            dane = k._get(f"/items/{typ}/{numer}")
            if not dane:
                return None
            obrazek = dane.get("image_url") or dane.get("thumbnail_url") or ""
            if obrazek.startswith("//"):
                obrazek = "https:" + obrazek
            return {"nazwa": html.unescape(dane.get("name", "")), "rok": dane.get("year_released"), "obrazek": obrazek}

        return self._dane(f"info|{typ}|{numer}", pobierz)


def dane_bricklink() -> DaneKatalogu:
    global _dane
    if _dane is None:
        _dane = DaneKatalogu()
    return _dane


def normalizuj_numer(typ: str, numer: str) -> str:
    numer = numer.strip()
    if typ == "SET" and "-" not in numer:
        return f"{numer}-1"
    return numer.lower() if typ == "MINIFIG" else numer


def cena_z_przedzialem(bl, typ, numer, prog, z_ofertami=True) -> Dict:
    for rodzaj, region, nazwa in ZRODLA:
        if rodzaj == "stock" and not z_ofertami:
            break
        ceny = bl.ceny(typ, numer, rodzaj, region)
        if ceny and len(ceny) >= (prog if rodzaj == "sold" else 1):
            q1 = q3 = None
            if len(ceny) >= 4:
                q1, _, q3 = statistics.quantiles(sorted(ceny), n=4, method="inclusive")
            return {"mediana": mediana_odporna(ceny), "liczba_transakcji": len(ceny), "zrodlo": nazwa, "q1": q1, "q3": q3}
    return {"mediana": None, "liczba_transakcji": 0, "zrodlo": "brak", "q1": None, "q3": None}


def opis_przedmiotu(typ: str, numer: str) -> Dict:
    typ = typ.upper()
    numer = normalizuj_numer(typ, numer)
    with _blokada:
        bl = dane_bricklink()
        try:
            info = bl.info(typ, numer)
        except BrickLinkError:
            info = None
        rok = (info or {}).get("rok") or bl.rok(typ, numer)
        cena = cena_z_przedzialem(bl, typ, numer, PROG_PRZEDMIOT)
        figurki = []
        if typ == "SET":
            for f in bl.minifigurki(numer) or []:
                figurki.append({**f, "cena": cena_z_przedzialem(bl, "MINIFIG", f["numer"], PROG_CZESC)["mediana"]})
        bl.zapisz()
    if info is None and cena["mediana"] is None:
        raise LookupError(f"Nie znaleziono przedmiotu {numer} w katalogu BrickLink")
    return {
        "typ": typ,
        "numer": numer,
        "nazwa": (info or {}).get("nazwa") or numer,
        "rok_wydania": rok,
        "obrazek_url": (info or {}).get("obrazek") or None,
        "cena": cena,
        "minifigurki": figurki,
    }


def wycen_przedmiot(db, typ: str, numer: str, kody_wad: List[str], brakujace_minifigurki: List[str]) -> Dict:
    from models import ConditionDefect

    przedmiot = opis_przedmiotu(typ, numer)
    typ, numer, cena = przedmiot["typ"], przedmiot["numer"], przedmiot["cena"]
    if cena["mediana"] is None:
        raise ValueError(f"Brak transakcji i ofert dla {numer} - nie da sie wyznaczyc ceny referencyjnej")

    kody = list(dict.fromkeys(k.strip().upper() for k in kody_wad if k.strip() and k.strip().upper() != "NO_FLAW"))
    rekordy = {r.kod_wady: r for r in db.query(ConditionDefect).filter(ConditionDefect.kod_wady.in_(kody + [KOD_BRAKU_FIGUREK]))}
    nieznane = [k for k in kody if k not in rekordy]
    if nieznane:
        raise ValueError(f"Nieznane kody wad: {', '.join(nieznane)}")

    wady, braki = [], []
    with _blokada:
        bl = dane_bricklink()
        for kod in kody:
            if kod == KOD_BRAKU_FIGUREK and typ == "SET":
                continue
            r = rekordy[kod]
            wpis = {"kod_wady": kod, "kara_domyslna": r.kara_procentowa, "przedzialy": [(p.wiek_od, p.wiek_do, p.kara) for p in r.kary_wiekowe]}
            if not czy_brak(kod):
                wady.append(wpis)
                continue
            if kod in CZESCI and typ == "SET":
                wpis["cena"] = cena_z_przedzialem(bl, CZESCI[kod], numer, PROG_CZESC, z_ofertami=False)["mediana"]
            braki.append(wpis)
        bl.zapisz()

    figurki = przedmiot["minifigurki"]
    brakujace = {n.strip().lower() for n in brakujace_minifigurki}
    kara_figurek = rekordy[KOD_BRAKU_FIGUREK].kara_procentowa if KOD_BRAKU_FIGUREK in rekordy else 0.4
    suma_ilosci = sum(f["ilosc"] for f in figurki) or 1
    for f in figurki:
        if f["numer"].lower() in brakujace:
            braki.append({
                "kod_wady": f"{f['numer']} {f['nazwa']}",
                "cena": f["cena"] * f["ilosc"] if f["cena"] else None,
                "kara_domyslna": kara_figurek * f["ilosc"] / suma_ilosci,
            })
    ceny_mf = [f["cena"] * f["ilosc"] for f in figurki if f["numer"].lower() not in brakujace and f["cena"]]

    wycena = oblicz_wycene(cena["mediana"], wady, braki, ceny_mf, rok_wydania=przedmiot["rok_wydania"], typ_przedmiotu=typ)

    przedzial = None
    if cena["q1"] and cena["q3"] and not wycena["dolna_granica_zastosowana"]:
        skala = wycena["wycena_algorytmu"] / cena["mediana"]
        przedzial = {"od": round(cena["q1"] * skala, 2), "do": round(cena["q3"] * skala, 2)}

    return {"przedmiot": przedmiot, "wycena": wycena, "przedzial": przedzial}
