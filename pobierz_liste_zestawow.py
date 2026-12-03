import argparse
import csv
import os
import random
import time

import requests
from dotenv import load_dotenv

load_dotenv()

API = "https://rebrickable.com/api/v3/lego"
ROK_OD, ROK_DO = 1999, 2026
# Pomijamy male zestawy i polybagi
MIN_ELEMENTOW = 100
# Stale ziarno, zeby losowanie bylo powtarzalne
ZIARNO_LOSOWANIA = 42
WYNIK = os.path.join("dane", "zestawy_sw.csv")


def pobierz_wszystko(sciezka, params, klucz):
    url = f"{API}{sciezka}"
    wyniki = []
    while url:
        odp = requests.get(url, params=params, headers={"Authorization": f"key {klucz}"}, timeout=30)
        odp.raise_for_status()
        dane = odp.json()
        wyniki.extend(dane["results"])
        url, params = dane.get("next"), None
        time.sleep(1.1)
    return wyniki


# Motyw Star Wars razem z podmotywami
def motywy_star_wars(klucz):
    motywy = pobierz_wszystko("/themes/", {"page_size": 1000}, klucz)
    glowne = [m["id"] for m in motywy if m["name"] == "Star Wars" and not m["parent_id"]]
    if not glowne:
        raise SystemExit("Nie znaleziono motywu 'Star Wars' w Rebrickable")

    ids = set(glowne)
    zmiana = True
    while zmiana:
        zmiana = False
        for m in motywy:
            if m["parent_id"] in ids and m["id"] not in ids:
                ids.add(m["id"])
                zmiana = True
    return ids


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--na-rok", type=int, default=6, help="ile zestawow losowac z kazdego roku")
    args = parser.parse_args()

    klucz = os.getenv("REBRICKABLE_API_KEY")
    if not klucz:
        raise SystemExit("Brak REBRICKABLE_API_KEY w pliku .env")

    print("Pobieranie motywow Star Wars...")
    ids = motywy_star_wars(klucz)
    print(f"  {len(ids)} motywow (glowny + podmotywy)")

    zestawy = []
    for theme_id in sorted(ids):
        zestawy += pobierz_wszystko(
            "/sets/",
            {"theme_id": theme_id, "min_year": ROK_OD, "max_year": ROK_DO, "page_size": 1000},
            klucz,
        )

    zestawy = {z["set_num"]: z for z in zestawy if z["set_num"].endswith("-1") and z["num_parts"] >= MIN_ELEMENTOW}
    print(f"  {len(zestawy)} zestawow spelniajacych kryteria")

    # Losowanie probki zestawow z kazdego roku
    losowanie = random.Random(ZIARNO_LOSOWANIA)
    wybrane = []
    for rok in range(ROK_OD, ROK_DO + 1):
        z_roku = sorted((z for z in zestawy.values() if z["year"] == rok), key=lambda z: z["set_num"])
        proba = losowanie.sample(z_roku, min(args.na_rok, len(z_roku)))
        wybrane += proba
        print(f"  {rok}: {len(z_roku):3d} zestawow, wylosowano {len(proba)}")

    os.makedirs("dane", exist_ok=True)
    with open(WYNIK, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["numer", "nazwa", "rok_wydania", "liczba_elementow"])
        for z in sorted(wybrane, key=lambda z: (z["year"], z["set_num"])):
            w.writerow([z["set_num"], z["name"], z["year"], z["num_parts"]])

    print(f"Zapisano {len(wybrane)} zestawow do {WYNIK}")


if __name__ == "__main__":
    main()
