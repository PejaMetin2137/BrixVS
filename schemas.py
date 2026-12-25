from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class AgePenaltyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    wiek_od: int
    wiek_do: int
    kara: float


class DefectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kod_wady: str
    nazwa_wady: str
    typ_przedmiotu: str
    kara_procentowa: float
    opis: Optional[str] = None
    kary_wiekowe: List[AgePenaltyOut] = []


class DefectShort(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kod_wady: str
    nazwa_wady: str


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kod_przedmiotu: str
    typ: str
    nazwa: str
    stan: str
    rok_wydania: Optional[int] = None
    cena_bazowa: float
    wspolczynnik_kary: float
    wycena_algorytmu: float
    wady: List[DefectShort] = []


# Dane wejsciowe do wyceny
class EvaluateRequest(BaseModel):
    cena_bazowa: float = Field(..., gt=0, description="Mediana cen uzywanych z BrickLink w PLN")
    kody_wad: List[str] = Field(default_factory=list, description="Kody ze slownika, np. ['TORSO_CRACK', 'MISSING_BOX']")
    rok_wydania: Optional[int] = Field(None, ge=1975, le=2100, description="Rok wydania przedmiotu")
    ceny_brakow: Dict[str, float] = Field(default_factory=dict, description="Ceny rynkowe brakujacych czesci, np. {'MISSING_BOX': 45.0}")
    ceny_minifigurek: List[float] = Field(default_factory=list, description="Ceny minifigurek obecnych w zestawie (W_min)")
    korekta_bazowa: Optional[float] = Field(None, gt=0, description="Wspolczynnik korekty bazowej; domyslnie z .env")
    typ_przedmiotu: Optional[Literal["SET", "MINIFIG"]] = Field(None, description="Typ przedmiotu - wybiera korekte bazowa z .env")


class DefectApplied(BaseModel):
    kod_wady: str
    kara: float
    zrodlo_kary: str


class MissingApplied(BaseModel):
    nazwa: str
    cena: Optional[float] = None
    udzial: float
    zrodlo: str


class EvaluateResponse(BaseModel):
    cena_bazowa: float
    korekta_bazowa: float
    cena_referencyjna: float
    rok_wydania: Optional[int] = None
    wiek_lat: Optional[int] = None
    wady: List[DefectApplied]
    braki: List[MissingApplied]
    iloczyn_wad: float
    udzial_brakow: float
    w_min: float
    zrodlo_w_min: str
    dolna_granica_zastosowana: bool
    wycena_algorytmu: float


# Porownanie wyceny recznej z algorytmem
class ComparisonRow(BaseModel):
    kod_przedmiotu: str
    nazwa: str
    wycena_reczna: float
    wycena_algorytmu: float
    roznica: float


# Katalog BrickLink i wycena automatyczna (frontend)
class CenaRynkowa(BaseModel):
    mediana: Optional[float] = None
    liczba_transakcji: int
    zrodlo: str
    q1: Optional[float] = None
    q3: Optional[float] = None


class MinifigurkaZestawu(BaseModel):
    numer: str
    nazwa: str
    ilosc: int
    cena: Optional[float] = None


class PrzedmiotKatalog(BaseModel):
    typ: Literal["SET", "MINIFIG"]
    numer: str
    nazwa: str
    rok_wydania: Optional[int] = None
    obrazek_url: Optional[str] = None
    cena: CenaRynkowa
    minifigurki: List[MinifigurkaZestawu] = []


class EvaluateAutoRequest(BaseModel):
    typ: Literal["SET", "MINIFIG"]
    numer: str = Field(..., min_length=2, max_length=30, description="Numer katalogowy BrickLink, np. 7869-1 albo sw0202")
    kody_wad: List[str] = Field(default_factory=list)
    brakujace_minifigurki: List[str] = Field(default_factory=list, description="Numery brakujacych minifigurek zestawu")


class PrzedzialWyceny(BaseModel):
    od: float
    do: float


class EvaluateAutoResponse(BaseModel):
    przedmiot: PrzedmiotKatalog
    wycena: EvaluateResponse
    przedzial: Optional[PrzedzialWyceny] = None
