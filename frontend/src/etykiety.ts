// Polskie nazwy kodow ze slownika wad i zrodel cen
export const NAZWY_WAD: Record<string, string> = {
  LOOSE_HELMET: 'Luźny hełm',
  TORSO_CRACK: 'Pęknięcia na torsie',
  ARM_CRACK: 'Pęknięcia na rączce',
  BITE_MARKS: 'Ślady ugryzień',
  LOOSE_JOINTS: 'Luźne, wyrobione stawy',
  YELLOWED_PARTS_MINIFIGS: 'Pożółkłe elementy figurki',
  YELLOWED_PARTS_SETS: 'Pożółkłe elementy zestawu',
  MISSING_BOX: 'Brak oryginalnego pudełka',
  MISSING_MANUAL: 'Brak instrukcji',
  MISSING_MINIFIGURES: 'Brak minifigurek',
  MISSING_PARTS_EXCL: 'Brak elementów unikatowych dla zestawu',
  MISSING_PARTS1: 'Braki do 10% elementów',
  MISSING_PARTS2: 'Braki 10–20% elementów',
  MISSING_PARTS3: 'Braki 20–30% elementów',
  MISSING_PARTS4: 'Braki ponad 30% elementów',
  INCOMPLETE: 'Zestaw niekompletny',
  DAMAGED_PARTS: 'Mocne ślady używania elementów',
  BOX_WORN: 'Lekko zużyte pudełko',
  BOX_DAMAGED: 'Uszkodzone pudełko (rozdarcia, klapki)',
  MANUAL_WORN: 'Zużyta instrukcja',
  PARTS_SCRATCHED: 'Porysowane elementy',
  WORN_PRINT: 'Przetarty nadruk',
  STAINS: 'Przebarwienia, zabrudzenia',
  MISSING_ACCESSORY: 'Brak akcesorium',
}

export const nazwaWady = (kod: string, zapasowa?: string) => NAZWY_WAD[kod] ?? zapasowa ?? kod

export const ZRODLA_CEN: Record<string, string> = {
  sprzedaz_europa: 'sprzedaż w Europie',
  sprzedaz_swiat: 'sprzedaż na całym świecie',
  oferty: 'aktualne oferty – wycena orientacyjna',
  brak: 'brak danych',
}

export const TYPY: Record<string, string> = { SET: 'Zestaw', MINIFIG: 'Minifigurka', ALL: 'Oba' }

const zl = new Intl.NumberFormat('pl-PL', { style: 'currency', currency: 'PLN', maximumFractionDigits: 2 })
export const formatZl = (kwota: number | null | undefined) => (kwota == null ? '—' : zl.format(kwota))
export const formatProcent = (udzial: number) =>
  `${(udzial * 100).toLocaleString('pl-PL', { maximumFractionDigits: 1 })}%`

export const opisDanych = (n: number, zrodlo: string) =>
  `${n} ${zrodlo === 'oferty' ? 'ofert' : 'transakcji'} · ${ZRODLA_CEN[zrodlo] ?? zrodlo}`
