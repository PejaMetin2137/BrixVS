import pytest

from pricing import mediana_odporna, oblicz_wycene, wyznacz_korekte_bazowa

# Testy modelu wyceny (wzor 2.1). Uruchomienie: python -m pytest -q


def test_bez_wad_rowna_sie_cenie_referencyjnej():
    w = oblicz_wycene(100.0, [], korekta_bazowa=1.2)
    assert w["cena_referencyjna"] == 120.0
    assert w["wycena_algorytmu"] == 120.0


def test_wady_mnoza_sie():
    wady = [{"kod_wady": "A", "kara_domyslna": 0.2}, {"kod_wady": "B", "kara_domyslna": 0.1}]
    w = oblicz_wycene(100.0, wady, korekta_bazowa=1.0)
    assert w["wycena_algorytmu"] == pytest.approx(72.0)


def test_brak_wyceniony_cena_rynkowa():
    braki = [{"kod_wady": "MISSING_BOX", "cena": 30.0}]
    w = oblicz_wycene(200.0, [], braki, korekta_bazowa=1.0)
    assert w["udzial_brakow"] == pytest.approx(0.15)
    assert w["wycena_algorytmu"] == pytest.approx(170.0)


def test_brak_bez_ceny_uzywa_przedzialu_wiekowego():
    braki = [{"kod_wady": "MISSING_BOX", "kara_domyslna": 0.15, "przedzialy": [(15, 30, 0.25)]}]
    w = oblicz_wycene(100.0, [], braki, korekta_bazowa=1.0, rok_wydania=2005, rok_biezacy=2026)
    assert w["braki"][0]["zrodlo"] == "wiek 15-30 lat"
    assert w["wycena_algorytmu"] == pytest.approx(75.0)


def test_dolna_granica_z_minifigurek():
    wady = [{"kod_wady": "DAMAGED_PARTS", "kara_domyslna": 0.5}]
    braki = [{"kod_wady": "INCOMPLETE", "kara_domyslna": 0.6}]
    w = oblicz_wycene(100.0, wady, braki, ceny_minifigurek=[15.0, 10.0], korekta_bazowa=1.0)
    assert w["dolna_granica_zastosowana"] is True
    assert w["wycena_algorytmu"] == 25.0


def test_udzial_brakow_ograniczony():
    braki = [{"kod_wady": "X", "cena": 500.0}]
    w = oblicz_wycene(100.0, [], braki, korekta_bazowa=1.0)
    assert w["udzial_brakow"] == 0.95
    assert w["wycena_algorytmu"] >= 0


def test_mediana_odporna_odrzuca_odstajace():
    assert mediana_odporna([10, 11, 12, 13, 500]) == 11.5


def test_korekta_bazowa():
    assert wyznacz_korekte_bazowa([(120, 100), (90, 100), (110, 100)]) == pytest.approx(1.1)


def test_korekta_osobno_dla_typu(monkeypatch):
    monkeypatch.setenv("KOREKTA_BAZOWA", "1.0")
    monkeypatch.setenv("KOREKTA_BAZOWA_SET", "1.4")
    monkeypatch.setenv("KOREKTA_BAZOWA_MINIFIG", "0.9")
    assert oblicz_wycene(100.0, [], typ_przedmiotu="SET")["cena_referencyjna"] == 140.0
    assert oblicz_wycene(100.0, [], typ_przedmiotu="MINIFIG")["cena_referencyjna"] == 90.0
    assert oblicz_wycene(100.0, [])["cena_referencyjna"] == 100.0
