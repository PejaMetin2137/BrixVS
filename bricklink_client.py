import os
import time
from typing import Dict, List, Optional

import requests
from dotenv import load_dotenv
from requests_oauthlib import OAuth1

load_dotenv()

BASE_URL = "https://api.bricklink.com/api/store/v1"

SET = "SET"
ORIGINAL_BOX = "ORIGINAL_BOX"
INSTRUCTION = "INSTRUCTION"
MINIFIG = "MINIFIG"


class BrickLinkError(Exception):
    pass


class BrickLinkClient:
    def __init__(self, pauza_s: float = 0.5):
        klucze = {
            nazwa: os.getenv(nazwa)
            for nazwa in ("BL_CONSUMER_KEY", "BL_CONSUMER_SECRET", "BL_TOKEN_VALUE", "BL_TOKEN_SECRET")
        }
        brakujace = [nazwa for nazwa, wartosc in klucze.items() if not wartosc]
        if brakujace:
            raise BrickLinkError(f"Brak kluczy w pliku .env: {', '.join(brakujace)}")

        # Logowanie do API BrickLink (OAuth 1.0)
        self.auth = OAuth1(
            klucze["BL_CONSUMER_KEY"],
            klucze["BL_CONSUMER_SECRET"],
            klucze["BL_TOKEN_VALUE"],
            klucze["BL_TOKEN_SECRET"],
        )
        self.pauza_s = pauza_s
        self.waluta = os.getenv("BL_CURRENCY", "PLN")
        self.region = os.getenv("BL_REGION", "europe")

    def _get(self, sciezka: str, params: Optional[Dict] = None) -> Optional[Dict]:
        # Przerwa miedzy zapytaniami
        time.sleep(self.pauza_s)
        odp = requests.get(f"{BASE_URL}{sciezka}", params=params, auth=self.auth, timeout=30)

        try:
            tresc = odp.json()
        except ValueError:
            raise BrickLinkError(f"Niepoprawna odpowiedz API ({odp.status_code}): {odp.text[:200]}")

        meta = tresc.get("meta", {})
        kod = meta.get("code", odp.status_code)
        if kod == 404:
            return None
        if kod != 200:
            raise BrickLinkError(f"BrickLink API blad {kod}: {meta.get('message')} - {meta.get('description')}")
        return tresc.get("data")

    # Ceny z Price Guide: 'U' - uzywane, 'sold' - sprzedaz z ostatnich 6 miesiecy
    def price_guide(self, typ: str, numer: str, stan: str = "U", rodzaj: str = "sold") -> Optional[Dict]:
        dane = self._get(
            f"/items/{typ}/{numer}/price",
            params={
                "guide_type": rodzaj,
                "new_or_used": stan,
                "currency_code": self.waluta,
                "region": self.region,
            },
        )
        if dane is None:
            return None
        return {
            "srednia_cena": float(dane.get("avg_price") or 0),
            "srednia_wazona": float(dane.get("qty_avg_price") or 0),
            "min_cena": float(dane.get("min_price") or 0),
            "max_cena": float(dane.get("max_price") or 0),
            "liczba_transakcji": int(dane.get("unit_quantity") or 0),
            "liczba_sztuk": int(dane.get("total_quantity") or 0),
            "waluta": dane.get("currency_code", self.waluta),
        }

    # Pojedyncze transakcje i mediana po odrzuceniu wartosci odstajacych
    def ceny_transakcji(self, typ: str, numer: str, stan: str = "U") -> List[float]:
        dane = self._get(
            f"/items/{typ}/{numer}/price",
            params={
                "guide_type": "sold",
                "new_or_used": stan,
                "currency_code": self.waluta,
                "region": self.region,
            },
        )
        if not dane:
            return []
        return [float(t["unit_price"]) for t in dane.get("price_detail", []) if t.get("unit_price")]

    def mediana(self, typ: str, numer: str, stan: str = "U", min_transakcji: int = 1) -> Dict:
        from pricing import mediana_odporna

        ceny = self.ceny_transakcji(typ, numer, stan)
        return {"mediana": mediana_odporna(ceny, min_transakcji), "liczba_transakcji": len(ceny), "waluta": self.waluta}


if __name__ == "__main__":
    klient = BrickLinkClient()
    print("Slave I (7144-1), uzywany, sprzedaz z 6 miesiecy:")
    print(klient.price_guide(SET, "7144-1"))
    print("Mediana z pojedynczych transakcji:", klient.mediana(SET, "7144-1"))
