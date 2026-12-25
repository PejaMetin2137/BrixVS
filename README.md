# BrixVS – Brix-V&S by nitrobrix.pl
System wspomagania wyceny i obrotu kolekcjonerskimi zestawami, minifigurkami oraz przedmiotami powiązanymi z LEGO Star Wars.

Projekt realizowany w ramach inżynierskiej pracy dyplomowej „Algorytmiczna wycena używanych zestawów i minifigurek LEGO na podstawie danych transakcyjnych – projekt i implementacja aplikacji internetowej” (Uniwersytet WSB Merito Wrocław, Informatyka).

Aplikacja wycenia używane zestawy i minifigurki na podstawie cen transakcyjnych z BrickLink, z uwzględnieniem wad fizycznych, braków (pudełko, instrukcja, minifigurki) i wieku zestawu.

## Model wyceny (wzór 2.1 w pracy)
```
W = max(P_ref · Π(1 − k_i) · (1 − b), W_min)
```
- `P_ref` – mediana cen transakcji używanych z BrickLink (po odrzuceniu wartości odstających regułą Tukeya) × korekta bazowa (`KOREKTA_BAZOWA` w `.env`),
- `k_i` – współczynniki wad fizycznych ze słownika (mnożone),
- `b` – udział braków: cena rynkowa brakującej części / `P_ref`; bez ceny – kara zależna od wieku z `kary_wiekowe.csv` albo kara domyślna ze słownika; `b ≤ 0,95`,
- `W_min` – suma cen minifigurek obecnych w egzemplarzu (nie więcej niż `P_ref`); bez cen – 10% `P_ref`.

## Struktura plików
| Plik | Opis |
|---|---|
| `database.py` | Połączenie z bazą danych (adres z `.env`), sesja `SessionLocal`, `get_db()` dla FastAPI. |
| `models.py` | Tabele SQLAlchemy: `ConditionDefect` (słownik wad), `AgePenalty` (kary zależne od wieku), `MarketplaceItem` (przedmioty) i tabela łącząca `przedmiot_wady` (wiele wad na przedmiot). |
| `schemas.py` | Schematy Pydantic (dane wejściowe i wyjściowe API). |
| `main.py` | Serwer API (FastAPI) – lista endpointów niżej. |
| `pricing.py` | Model wyceny (wzór 2.1), mediana odporna na wartości odstające, kalibracja korekty bazowej. |
| `test_pricing.py` | Testy jednostkowe modelu wyceny. |
| `csv_utils.py` | Czyszczenie danych z CSV (kwoty, procenty, kody wad). |
| `data_import.py` | Skrypt ETL: import `damage_table.csv`, `kary_wiekowe.csv` i `PoF.csv` do bazy (aktualizuje istniejące rekordy, można uruchamiać wielokrotnie). |
| `katalog.py` | Dane dla frontendu: nazwa, rok, cena rynkowa (Europa → świat → oferty, próg 5 transakcji), minifigurki zestawu i wycena po numerze BrickLink. Cache w Redis z TTL (domyślnie 24 h). |
| `frontend/` | Aplikacja React + Vite + TypeScript (wycena, słownik wad, opis metody) w stylu nitrobrix.pl. |
| `bricklink_client.py` | Klient BrickLink API (OAuth 1.0) – ceny z Price Guide, mediana z pojedynczych transakcji po odrzuceniu wartości odstających. |
| `pobierz_liste_zestawow.py` | Analiza kar, krok 1: lista zestawów Star Wars 1999–2026 z Rebrickable i losowa próba z każdego roku. |
| `analiza_pudelek.py` | Analiza kar, krok 2: ceny zestawu, pudełka i instrukcji z BrickLink, udział pudełka i instrukcji w cenie zestawu, mediany roczne, wykres. |
| `wyznacz_kary_wiekowe.py` | Analiza kar, krok 3: kary za brak pudełka i instrukcji w przedziałach wieku 0–10, 11–15 i 16+ lat → `kary_wiekowe.csv` (z pominięciem zestawów ze zbioru testowego). |
| `docker-compose.yml` | PostgreSQL 15 i Redis 7 w kontenerach Docker. |
| `requirements.txt` | Biblioteki Pythona. |
| `.env.example` | Wzór pliku `.env` (adres bazy, klucze API, korekta bazowa). |
| `dane/` | Dane i wyniki analizy kar (`zestawy_sw.csv`, `ceny_bricklink.csv`, `kary_rocznie.csv`, `wykres_kar.png`). |

## Pliki CSV
Wymagane ustawienia: kodowanie **UTF-8**, separator **średnik**.

- `damage_table.csv` – słownik wad: `kod_wady;nazwa_wady;typ_przedmiotu;kara_procentowa;opis`
  - kody zaczynające się od `MISSING_` oraz `INCOMPLETE` są traktowane jako braki, pozostałe jako wady fizyczne
- `kary_wiekowe.csv` – kary zależne od wieku: `kod_wady;wiek_od;wiek_do;kara` (opcjonalny – wady bez wpisu używają kary domyślnej ze słownika)
- `PoF.csv` – przedmioty testowe: `kod_przedmiotu;typ;nazwa;stan;rok_wydania;cena_bazowa;kod_wady;wspolczynnik_kary;wycena_algorytmu`
  - kilka wad w jednej komórce oddzielamy przecinkiem, np. `MISSING_BOX, MISSING_MANUAL`
  - brak wad: pusta komórka lub `NO_FLAW`

## Uruchomienie środowiska lokalnego (macOS)
Wymagania: Python 3.13, Docker Desktop (musi być włączony).

Pierwsze uruchomienie:
```bash
cd ~/BrixVS
docker-compose up -d
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # i uzupełnij klucze API
```

Każde kolejne uruchomienie:
```bash
cd ~/BrixVS
source .venv/bin/activate
docker-compose up -d
```

### Klucze API (`.env`)
- **BrickLink** – `BL_CONSUMER_KEY`, `BL_CONSUMER_SECRET`, `BL_TOKEN_VALUE`, `BL_TOKEN_SECRET`. Token BrickLink jest przypisany do adresu IP. Przy błędzie `TOKEN_IP_MISMATCHED` trzeba zmienić IP tokenu na stronie BrickLink API.
- **Rebrickable** – `REBRICKABLE_API_KEY` (potrzebny tylko do `pobierz_liste_zestawow.py`).
- `KOREKTA_BAZOWA` – współczynnik korekty bazowej wyznaczony na zbiorze kalibracyjnym (domyślnie `1.0`).

## Import danych i start aplikacji
```bash
python data_import.py
uvicorn main:app --reload
```
Dokumentacja API: http://127.0.0.1:8000/docs

### Endpointy
| Metoda | Adres | Opis |
|---|---|---|
| GET | `/` | Sprawdzenie, czy serwer działa. |
| GET | `/defects` | Słownik wad. |
| GET | `/items` | Lista przedmiotów z `PoF.csv`. |
| GET | `/items/{kod_przedmiotu}` | Jeden przedmiot. |
| POST | `/evaluate` | Wycena przedmiotu (cena bazowa, kody wad, rok wydania, ceny braków, ceny minifigurek, korekta bazowa). |
| GET | `/catalog/{typ}/{numer}` | Przedmiot z katalogu BrickLink (`SET` albo `MINIFIG`): nazwa, rok, mediana cen z liczbą transakcji i kwartylami, minifigurki zestawu z cenami. |
| POST | `/evaluate/auto` | Wycena po numerze BrickLink – ceny przedmiotu, pudełka, instrukcji i minifigurek pobierane automatycznie; zwraca rozbicie wyceny i przedział (Q1–Q3). |
| GET | `/evaluate/compare` | Porównanie wyceny ręcznej z wyceną algorytmu dla przedmiotów z bazy. |

## Frontend (React + Vite)
Wymaga Node.js 20+ (`node -v`). W osobnym oknie terminala, przy uruchomionym backendzie:
```bash
cd ~/BrixVS/frontend
npm install        # tylko za pierwszym razem
npm run dev
```
Aplikacja: http://localhost:5173. Adres backendu można zmienić w `frontend/.env` (`VITE_API_URL`, wzór w `.env.example`).

Bez dostępu do BrickLink API (np. na prezentacji) można uruchomić backend na danych z badania:
```bash
BL_CACHE_SEED=dane/cache_bricklink.json uvicorn main:app --reload
```
Wtedy działają przedmioty ze zbioru badawczego (ceny z 15.12.2026).

## Testy
```bash
python -m pytest -q
```

## Analiza kar za brak pudełka i instrukcji
```bash
python pobierz_liste_zestawow.py --na-rok 15   # lista zestawów z Rebrickable
python analiza_pudelek.py                      # ceny z BrickLink (dłuższe; --tylko-analiza przelicza zapisane dane bez API)
python wyznacz_kary_wiekowe.py                 # kary w przedziałach wieku → kary_wiekowe.csv
python data_import.py                          # import kar do bazy
```
Wyniki pośrednie w folderze `dane/`: `zestawy_sw.csv`, `ceny_bricklink.csv`, `kary_rocznie.csv` i `wykres_kar.png`.

## Zmiany w modelu bazy danych
`create_all` tworzy tylko brakujące tabele i nie zmienia istniejących. Po zmianie kolumn w `models.py` należy wyczyścić bazę:
```bash
docker-compose down -v
docker-compose up -d
python data_import.py
```
