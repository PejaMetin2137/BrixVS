import { useMemo, useState, type FormEvent } from 'react'
import { pobierzPrzedmiot, wycen, type Przedmiot, type TypPrzedmiotu, type Wada, type WynikWyceny } from './api'
import { formatProcent, formatZl, nazwaWady, opisDanych } from './etykiety'
import Wynik from './Wynik'

// Braki obslugiwane osobnymi przelacznikami, a nie z listy
const OSOBNE = new Set(['MISSING_BOX', 'MISSING_MANUAL', 'MISSING_MINIFIGURES'])
const czyBrak = (kod: string) => kod.startsWith('MISSING_') || kod === 'INCOMPLETE'

export default function Wycena({ slownik }: { slownik: Wada[] }) {
  const [typ, setTyp] = useState<TypPrzedmiotu>('SET')
  const [numer, setNumer] = useState('')
  const [przedmiot, setPrzedmiot] = useState<Przedmiot | null>(null)
  const [kody, setKody] = useState<Set<string>>(new Set())
  const [pudelko, setPudelko] = useState(true)
  const [instrukcja, setInstrukcja] = useState(true)
  const [brakujace, setBrakujace] = useState<Set<string>>(new Set())
  const [wynik, setWynik] = useState<WynikWyceny | null>(null)
  const [nieaktualny, setNieaktualny] = useState(false)
  const [ladowanie, setLadowanie] = useState<'szukanie' | 'wycena' | null>(null)
  const [blad, setBlad] = useState<string | null>(null)

  const dostepne = useMemo(
    () => slownik.filter((w) => (w.typ_przedmiotu === typ || w.typ_przedmiotu === 'ALL') && !OSOBNE.has(w.kod_wady)),
    [slownik, typ],
  )
  const wadyFizyczne = dostepne.filter((w) => !czyBrak(w.kod_wady))
  const inneBraki = dostepne.filter((w) => czyBrak(w.kod_wady))

  function zmienTyp(nowy: TypPrzedmiotu) {
    if (nowy === typ) return
    setTyp(nowy)
    setPrzedmiot(null)
    setWynik(null)
    setBlad(null)
  }

  function wyczyscStan() {
    setKody(new Set())
    setPudelko(true)
    setInstrukcja(true)
    setBrakujace(new Set())
    setWynik(null)
  }

  function oznaczZmiane() {
    if (wynik) setNieaktualny(true)
  }

  async function szukaj(e: FormEvent) {
    e.preventDefault()
    if (!numer.trim()) return
    setLadowanie('szukanie')
    setBlad(null)
    try {
      const p = await pobierzPrzedmiot(typ, numer)
      setPrzedmiot(p)
      wyczyscStan()
    } catch (err) {
      setPrzedmiot(null)
      setBlad((err as Error).message)
    } finally {
      setLadowanie(null)
    }
  }

  async function policz() {
    if (!przedmiot) return
    const wybrane = [...kody]
    if (typ === 'SET' && !pudelko) wybrane.push('MISSING_BOX')
    if (typ === 'SET' && !instrukcja) wybrane.push('MISSING_MANUAL')
    setLadowanie('wycena')
    setBlad(null)
    try {
      setWynik(await wycen(typ, przedmiot.numer, wybrane, [...brakujace]))
      setNieaktualny(false)
    } catch (err) {
      setBlad((err as Error).message)
    } finally {
      setLadowanie(null)
    }
  }

  function przelacz(zbior: Set<string>, ustaw: (s: Set<string>) => void, kod: string) {
    const nowy = new Set(zbior)
    if (nowy.has(kod)) nowy.delete(kod)
    else nowy.add(kod)
    ustaw(nowy)
    oznaczZmiane()
  }

  const brakCeny = przedmiot?.cena.mediana == null

  return (
    <div className="uklad">
      <div className="kolumna">
        <section className="karta">
          <h2>
            <span className="krok">1</span> Przedmiot
          </h2>
          <div className="przelacznik" role="radiogroup" aria-label="Typ przedmiotu">
            {(['SET', 'MINIFIG'] as const).map((t) => (
              <button
                key={t}
                type="button"
                role="radio"
                aria-checked={typ === t}
                className={typ === t ? 'wybrany' : undefined}
                onClick={() => zmienTyp(t)}
              >
                {t === 'SET' ? 'Zestaw' : 'Minifigurka'}
              </button>
            ))}
          </div>
          <form className="szukaj" onSubmit={szukaj}>
            <label htmlFor="numer">Numer katalogowy BrickLink</label>
            <div className="szukaj-wiersz">
              <input
                id="numer"
                value={numer}
                onChange={(e) => setNumer(e.target.value)}
                placeholder={typ === 'SET' ? 'np. 7869 albo 7869-1' : 'np. sw0515'}
                autoComplete="off"
                spellCheck={false}
              />
              <button className="przycisk" type="submit" disabled={ladowanie !== null || !numer.trim()}>
                {ladowanie === 'szukanie' ? 'Szukam…' : 'Szukaj'}
              </button>
            </div>
            <p className="podpowiedz">
              Pierwsze wyszukanie przedmiotu pobiera dane z BrickLink i może potrwać kilkanaście sekund.
            </p>
          </form>

          {przedmiot && (
            <div className="przedmiot">
              <div className="przedmiot-obrazek">
                <img
                  src={przedmiot.obrazek_url || '/helm.png'}
                  alt=""
                  onError={(e) => {
                    e.currentTarget.src = '/helm.png'
                  }}
                />
              </div>
              <div>
                <h3>{przedmiot.nazwa}</h3>
                <p className="meta">
                  {przedmiot.numer}
                  {przedmiot.rok_wydania ? ` · ${przedmiot.rok_wydania}` : ''}
                </p>
                <p className="mediana">
                  Mediana BrickLink: <strong>{formatZl(przedmiot.cena.mediana)}</strong>
                </p>
                <p className="meta">{opisDanych(przedmiot.cena.liczba_transakcji, przedmiot.cena.zrodlo)}</p>
              </div>
            </div>
          )}
        </section>

        {przedmiot && (
          <section className="karta">
            <h2>
              <span className="krok">2</span> Stan egzemplarza
            </h2>

            {typ === 'SET' && (
              <>
                <h4>Kompletność</h4>
                <div className="lista-przelacznikow">
                  <label className="opcja">
                    <input
                      type="checkbox"
                      checked={pudelko}
                      onChange={(e) => {
                        setPudelko(e.target.checked)
                        oznaczZmiane()
                      }}
                    />
                    Oryginalne pudełko
                  </label>
                  <label className="opcja">
                    <input
                      type="checkbox"
                      checked={instrukcja}
                      onChange={(e) => {
                        setInstrukcja(e.target.checked)
                        oznaczZmiane()
                      }}
                    />
                    Instrukcja
                  </label>
                </div>

                {przedmiot.minifigurki.length > 0 && (
                  <>
                    <h4>Minifigurki w egzemplarzu</h4>
                    <p className="podpowiedz">Odznacz figurki, których brakuje.</p>
                    <ul className="figurki">
                      {przedmiot.minifigurki.map((f) => (
                        <li key={f.numer}>
                          <label className={brakujace.has(f.numer) ? 'opcja brak' : 'opcja'}>
                            <input
                              type="checkbox"
                              checked={!brakujace.has(f.numer)}
                              onChange={() => przelacz(brakujace, setBrakujace, f.numer)}
                            />
                            <span className="figurka-nazwa">
                              {f.ilosc > 1 && <b>{f.ilosc}× </b>}
                              {f.nazwa}
                              <small>{f.numer}</small>
                            </span>
                            <span className="cena">{formatZl(f.cena != null ? f.cena * f.ilosc : null)}</span>
                          </label>
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </>
            )}

            <h4>Wady fizyczne</h4>
            <div className="chipy">
              {wadyFizyczne.map((w) => (
                <button
                  key={w.kod_wady}
                  type="button"
                  className={kody.has(w.kod_wady) ? 'chip wybrany' : 'chip'}
                  aria-pressed={kody.has(w.kod_wady)}
                  onClick={() => przelacz(kody, setKody, w.kod_wady)}
                  title={w.opis ?? undefined}
                >
                  {nazwaWady(w.kod_wady, w.nazwa_wady)} <span>−{formatProcent(w.kara_procentowa)}</span>
                </button>
              ))}
            </div>

            {inneBraki.length > 0 && (
              <>
                <h4>Inne braki</h4>
                <div className="chipy">
                  {inneBraki.map((w) => (
                    <button
                      key={w.kod_wady}
                      type="button"
                      className={kody.has(w.kod_wady) ? 'chip wybrany' : 'chip'}
                      aria-pressed={kody.has(w.kod_wady)}
                      onClick={() => przelacz(kody, setKody, w.kod_wady)}
                      title={w.opis ?? undefined}
                    >
                      {nazwaWady(w.kod_wady, w.nazwa_wady)}
                    </button>
                  ))}
                </div>
              </>
            )}

            <button className="przycisk duzy" type="button" onClick={policz} disabled={ladowanie !== null || brakCeny}>
              {ladowanie === 'wycena' ? 'Liczę…' : 'Wyceń egzemplarz'}
            </button>
            {brakCeny && (
              <p className="podpowiedz">Brak transakcji i ofert w BrickLink – nie da się wyznaczyć ceny.</p>
            )}
          </section>
        )}
      </div>

      <aside className="kolumna boczna">
        {blad && <div className="alert blad">{blad}</div>}
        {wynik ? (
          <Wynik wynik={wynik} nieaktualny={nieaktualny} />
        ) : (
          <section className="karta pusta">
            <img src="/helm.png" alt="" />
            <p>
              {przedmiot
                ? 'Zaznacz stan egzemplarza i kliknij „Wyceń egzemplarz”.'
                : 'Wyszukaj zestaw lub minifigurkę, aby rozpocząć wycenę.'}
            </p>
          </section>
        )}
      </aside>
    </div>
  )
}
