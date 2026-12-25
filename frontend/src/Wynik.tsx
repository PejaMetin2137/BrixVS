import type { WynikWyceny } from './api'
import { formatProcent, formatZl, nazwaWady, opisDanych } from './etykiety'

const zrodloKary = (z: string) => (z === 'slownik' ? 'słownik' : z.replace('wiek', 'kara wiekowa,'))

function nazwaBraku(nazwa: string) {
  if (/^sw\d/i.test(nazwa)) {
    const [numer, ...reszta] = nazwa.split(' ')
    return `Minifigurka: ${reszta.join(' ').split(' - ')[0]} (${numer})`
  }
  return nazwaWady(nazwa)
}

export default function Wynik({ wynik, nieaktualny }: { wynik: WynikWyceny; nieaktualny: boolean }) {
  const { wycena: w, przedmiot: p, przedzial } = wynik
  // Bez dolnej granicy wynik modelu to wycena; z granica - liczymy go z zaokraglonych skladnikow
  const model = w.dolna_granica_zastosowana
    ? w.cena_referencyjna * w.iloczyn_wad * (1 - w.udzial_brakow)
    : w.wycena_algorytmu

  return (
    <section className={nieaktualny ? 'karta wynik nieaktualny' : 'karta wynik'} aria-live="polite">
      <p className="wynik-etykieta">Wycena egzemplarza</p>
      <p className="wynik-kwota">{formatZl(w.wycena_algorytmu)}</p>
      {przedzial && (
        <p className="wynik-przedzial">
          Przedział: {formatZl(przedzial.od)} – {formatZl(przedzial.do)}
        </p>
      )}
      <p className="wynik-przedmiot">
        {p.nazwa} <span>({p.numer})</span>
      </p>

      {nieaktualny && <div className="alert">Zmieniono stan egzemplarza – kliknij „Wyceń egzemplarz” ponownie.</div>}
      {p.cena.zrodlo === 'oferty' && (
        <div className="alert">Brak transakcji – cena oparta na aktualnych ofertach, wycena orientacyjna.</div>
      )}
      {p.cena.liczba_transakcji < 10 && p.cena.zrodlo !== 'oferty' && (
        <div className="alert">Mało danych: tylko {p.cena.liczba_transakcji} transakcji.</div>
      )}

      <h4>Jak powstała wycena</h4>
      <table className="rozbicie">
        <tbody>
          <tr>
            <td>
              Mediana BrickLink
              <small>{opisDanych(p.cena.liczba_transakcji, p.cena.zrodlo)}</small>
            </td>
            <td>{formatZl(w.cena_bazowa)}</td>
          </tr>
          <tr>
            <td>
              Korekta bazowa ×{w.korekta_bazowa.toLocaleString('pl-PL')}
              <small>egzemplarz kompletny, bez wad ({p.typ === 'SET' ? 'zestawy' : 'minifigurki'})</small>
            </td>
            <td>{formatZl(w.cena_referencyjna)}</td>
          </tr>
          {w.wady.map((d) => (
            <tr key={d.kod_wady} className="minus">
              <td>
                {nazwaWady(d.kod_wady)}
                <small>{zrodloKary(d.zrodlo_kary)}</small>
              </td>
              <td>−{formatProcent(d.kara)}</td>
            </tr>
          ))}
          {w.braki.map((b) => (
            <tr key={b.nazwa} className="minus">
              <td>
                {nazwaBraku(b.nazwa)}
                <small>{b.cena != null ? `cena rynkowa ${formatZl(b.cena)}` : zrodloKary(b.zrodlo)}</small>
              </td>
              <td>−{formatProcent(b.udzial)}</td>
            </tr>
          ))}
          {(w.wady.length > 0 || w.braki.length > 0) && (
            <tr>
              <td>Po korektach</td>
              <td>{formatZl(model)}</td>
            </tr>
          )}
          <tr className={w.dolna_granica_zastosowana ? 'granica' : 'drobny'}>
            <td>
              Dolna granica
              <small>
                {w.zrodlo_w_min === 'minifigurki' ? 'wartość obecnych minifigurek' : '10% ceny referencyjnej'}
                {w.dolna_granica_zastosowana ? ' – zastosowana' : ''}
              </small>
            </td>
            <td>{formatZl(w.w_min)}</td>
          </tr>
        </tbody>
      </table>
      {w.wiek_lat != null && (
        <p className="podpowiedz">
          Wiek przedmiotu: {w.wiek_lat} lat (wydany w {w.rok_wydania}). Ceny bez kosztów wysyłki.
        </p>
      )}
    </section>
  )
}
