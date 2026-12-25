// Komunikacja z backendem FastAPI
export const API_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://127.0.0.1:8000'

export type TypPrzedmiotu = 'SET' | 'MINIFIG'

export interface CenaRynkowa {
  mediana: number | null
  liczba_transakcji: number
  zrodlo: string
  q1: number | null
  q3: number | null
}

export interface MinifigurkaZestawu {
  numer: string
  nazwa: string
  ilosc: number
  cena: number | null
}

export interface Przedmiot {
  typ: TypPrzedmiotu
  numer: string
  nazwa: string
  rok_wydania: number | null
  obrazek_url: string | null
  cena: CenaRynkowa
  minifigurki: MinifigurkaZestawu[]
}

export interface KaraWiekowa {
  wiek_od: number
  wiek_do: number
  kara: number
}

export interface Wada {
  kod_wady: string
  nazwa_wady: string
  typ_przedmiotu: string
  kara_procentowa: number
  opis: string | null
  kary_wiekowe: KaraWiekowa[]
}

export interface Wycena {
  cena_bazowa: number
  korekta_bazowa: number
  cena_referencyjna: number
  rok_wydania: number | null
  wiek_lat: number | null
  wady: { kod_wady: string; kara: number; zrodlo_kary: string }[]
  braki: { nazwa: string; cena: number | null; udzial: number; zrodlo: string }[]
  iloczyn_wad: number
  udzial_brakow: number
  w_min: number
  zrodlo_w_min: string
  dolna_granica_zastosowana: boolean
  wycena_algorytmu: number
}

export interface WynikWyceny {
  przedmiot: Przedmiot
  wycena: Wycena
  przedzial: { od: number; do: number } | null
}

async function zapytanie<T>(sciezka: string, init?: RequestInit): Promise<T> {
  let odp: Response
  try {
    odp = await fetch(`${API_URL}${sciezka}`, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
    })
  } catch {
    throw new Error(`Brak połączenia z serwerem (${API_URL}). Czy backend jest uruchomiony?`)
  }
  if (!odp.ok) {
    let opis = `Błąd ${odp.status}`
    try {
      const tresc = await odp.json()
      if (typeof tresc.detail === 'string') opis = tresc.detail
    } catch {
      /* odpowiedz bez JSON */
    }
    throw new Error(opis)
  }
  return odp.json() as Promise<T>
}

export const pobierzSlownikWad = () => zapytanie<Wada[]>('/defects')

export const pobierzPrzedmiot = (typ: TypPrzedmiotu, numer: string) =>
  zapytanie<Przedmiot>(`/catalog/${typ}/${encodeURIComponent(numer.trim())}`)

export const wycen = (typ: TypPrzedmiotu, numer: string, kody_wad: string[], brakujace_minifigurki: string[]) =>
  zapytanie<WynikWyceny>('/evaluate/auto', {
    method: 'POST',
    body: JSON.stringify({ typ, numer, kody_wad, brakujace_minifigurki }),
  })
