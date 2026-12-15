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
