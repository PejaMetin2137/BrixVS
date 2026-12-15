from typing import List

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

import models
import schemas
from database import Base, engine, get_db
from pricing import wycen_z_bazy

# Tworzenie tabel w bazie danych na podstawie modeli
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="LEGO Star Wars Pricing API",
    description="API do wyceny przedmiotow LEGO Star Wars na podstawie ich stanu i ewentualnych wad.",
    version="1.2.0",
)


@app.get("/")
def read_root():
    return {"status": "ok", "message": "Serwer jest uruchomiony, tabele zostaly utworzone pomyslnie."}


@app.get("/defects", response_model=List[schemas.DefectOut])
def list_defects(db: Session = Depends(get_db)):
    return db.query(models.ConditionDefect).order_by(models.ConditionDefect.typ_przedmiotu).all()


@app.get("/items", response_model=List[schemas.ItemOut])
def list_items(db: Session = Depends(get_db)):
    return db.query(models.MarketplaceItem).all()


@app.get("/items/{kod_przedmiotu}", response_model=schemas.ItemOut)
def get_item(kod_przedmiotu: str, db: Session = Depends(get_db)):
    item = db.query(models.MarketplaceItem).filter(models.MarketplaceItem.kod_przedmiotu == kod_przedmiotu).first()
    if item is None:
        raise HTTPException(status_code=404, detail=f"Nie znaleziono przedmiotu {kod_przedmiotu}")
    return item


# Wycena przedmiotu
@app.post("/evaluate", response_model=schemas.EvaluateResponse)
def evaluate(request: schemas.EvaluateRequest, db: Session = Depends(get_db)):
    try:
        return wycen_z_bazy(
            db,
            request.cena_bazowa,
            request.kody_wad,
            request.rok_wydania,
            ceny_brakow=request.ceny_brakow,
            ceny_minifigurek=request.ceny_minifigurek,
            korekta_bazowa=request.korekta_bazowa,
            typ_przedmiotu=request.typ_przedmiotu,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


# Porownanie wyceny recznej z wycena algorytmu
@app.get("/evaluate/compare", response_model=List[schemas.ComparisonRow])
def compare_with_manual(db: Session = Depends(get_db)):
    wynik = []
    for item in db.query(models.MarketplaceItem).all():
        algorytm = wycen_z_bazy(
            db, item.cena_bazowa, [w.kod_wady for w in item.wady], item.rok_wydania, korekta_bazowa=1.0
        )
        wynik.append(
            schemas.ComparisonRow(
                kod_przedmiotu=item.kod_przedmiotu,
                nazwa=item.nazwa,
                wycena_reczna=item.wycena_algorytmu,
                wycena_algorytmu=algorytm["wycena_algorytmu"],
                roznica=round(algorytm["wycena_algorytmu"] - item.wycena_algorytmu, 2),
            )
        )
    return wynik
