import pandas as pd

# Kody oznaczajace brak wad
KODY_BEZ_WAD = {"", "NO_FLAW", "BRAK", "NONE", "-"}


# Zamiana kwoty z CSV na liczbe, np. '1 809,00 PLN' -> 1809.0
def clear_amount(value):
    if value is None or pd.isna(value):
        return 0.0
    s = (
        str(value)
        .replace("PLN", "")
        .replace("zł", "")
        .replace("\xa0", "")
        .replace(" ", "")
        .replace(",", ".")
        .strip()
    )
    try:
        return float(s)
    except ValueError:
        return 0.0


# Zamiana procentu na ulamek, np. '20%' -> 0.2
def clear_percent(value):
    if value is None or pd.isna(value):
        return 0.0
    s = str(value).strip()
    if s.endswith("%"):
        return clear_amount(s[:-1]) / 100
    liczba = clear_amount(s)
    return liczba / 100 if liczba > 1 else liczba


def clear_int(value):
    if value is None or pd.isna(value):
        return None
    try:
        return int(float(str(value).replace(",", ".").strip()))
    except ValueError:
        return None


def normalize_code(value):
    if value is None or pd.isna(value):
        return ""
    czesci = str(value).strip().split()
    return czesci[0].strip().upper() if czesci else ""


# Rozdzielenie kilku kodow wad z jednej komorki
def split_defect_codes(value):
    if value is None or pd.isna(value):
        return []
    kody = []
    for fragment in str(value).replace("|", ",").replace("/", ",").split(","):
        kod = normalize_code(fragment)
        if kod not in KODY_BEZ_WAD and kod not in kody:
            kody.append(kod)
    return kody


def find_column(df, prefix):
    for col in df.columns:
        if col.startswith(prefix):
            return col
    return None


# Wczytanie pliku CSV (UTF-8, separator ;)
def load_csv_data(path, required_column):
    df = pd.read_csv(path, sep=";", encoding="utf-8-sig", on_bad_lines="skip", dtype=str)
    df.columns = [str(col).strip().lower() for col in df.columns]

    if required_column.lower() not in df.columns:
        raise ValueError(f"BLAD: Kolumna '{required_column}' nie zostala znaleziona w pliku {path}.")
    return df
