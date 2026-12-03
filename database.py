import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

# Adres bazy danych (z pliku .env albo domyslny)
SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://admin:secretpassword@localhost:5432/lego_db",
)

# Polaczenie z baza i sesja
engine = create_engine(SQLALCHEMY_DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


# Sesja bazy dla endpointow API
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
