import type { Wada } from './api'
import { formatProcent, nazwaWady } from './etykiety'

const NAGLOWKI: Record<string, string> = { MINIFIG: 'Minifigurki', SET: 'Zestawy', ALL: 'Zestawy i minifigurki' }

export default function Slownik({ slownik }: { slownik: Wada[] }) {
  const grupy = ['MINIFIG', 'SET', 'ALL']
    .map((typ) => ({ typ, wady: slownik.filter((w) => w.typ_przedmiotu === typ) }))
    .filter((g) => g.wady.length > 0)

  return (
    <section className="karta szeroka">
      <h2>Słownik wad i braków</h2>
      <p className="wstep">
        Wady fizyczne obniżają cenę o stały współczynnik. Brak pudełka, instrukcji lub minifigurek jest wyceniany ceną
        rynkową brakującej części, a gdy jej brak – współczynnikiem zależnym od wieku zestawu albo wartością ze słownika.
      </p>
      {grupy.map((g) => (
        <div key={g.typ} className="grupa-slownika">
          <h3>{NAGLOWKI[g.typ]}</h3>
          <table className="tabela">
            <thead>
              <tr>
                <th>Kod</th>
                <th>Wada lub brak</th>
                <th>Współczynnik</th>
                <th>Kary wiekowe</th>
              </tr>
            </thead>
            <tbody>
              {g.wady.map((w) => (
                <tr key={w.kod_wady}>
                  <td>
                    <code>{w.kod_wady}</code>
                  </td>
                  <td>
                    {nazwaWady(w.kod_wady, w.nazwa_wady)}
                    {w.opis && <small>{w.opis}</small>}
                  </td>
                  <td className="liczba">{formatProcent(w.kara_procentowa)}</td>
                  <td>
                    {w.kary_wiekowe.length === 0
                      ? '—'
                      : w.kary_wiekowe
                          .map((k) => `${k.wiek_do >= 99 ? `${k.wiek_od}+` : `${k.wiek_od}–${k.wiek_do}`} lat: ${formatProcent(k.kara)}`)
                          .join(', ')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
    </section>
  )
}
