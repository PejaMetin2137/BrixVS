import { useEffect, useState } from 'react'
import { pobierzSlownikWad, type Wada } from './api'
import Wycena from './Wycena'
import Slownik from './Slownik'
import JakLiczymy from './JakLiczymy'

type Widok = 'wycena' | 'slownik' | 'metoda'

const MENU: { id: Widok; nazwa: string }[] = [
  { id: 'wycena', nazwa: 'Wycena' },
  { id: 'slownik', nazwa: 'Słownik wad' },
  { id: 'metoda', nazwa: 'Jak liczymy' },
]

function widokZAdresu(): Widok {
  const h = window.location.hash.replace('#', '')
  return h === 'slownik' || h === 'metoda' ? h : 'wycena'
}

export default function App() {
  const [widok, setWidok] = useState<Widok>(widokZAdresu)
  const [slownik, setSlownik] = useState<Wada[]>([])
  const [bladSlownika, setBladSlownika] = useState<string | null>(null)

  useEffect(() => {
    const zmiana = () => setWidok(widokZAdresu())
    window.addEventListener('hashchange', zmiana)
    return () => window.removeEventListener('hashchange', zmiana)
  }, [])

  useEffect(() => {
    pobierzSlownikWad()
      .then(setSlownik)
      .catch((e: Error) => setBladSlownika(e.message))
  }, [])

  return (
    <div className="strona">
      <header className="naglowek">
        <div className="naglowek-wnetrze">
          <a href="#wycena" className="logo" aria-label="Brix V&S – strona główna">
            <img src="/logo.png" alt="Nitro Brix" />
          </a>
          <nav className="menu">
            {MENU.map((m) => (
              <a key={m.id} href={`#${m.id}`} className={widok === m.id ? 'aktywny' : undefined}>
                {m.nazwa}
              </a>
            ))}
          </nav>
          <span className="znaczek">Brix V&amp;S</span>
        </div>
      </header>

      <section className="hero">
        <div className="hero-wnetrze">
          <h1>Wycena używanych LEGO Star Wars</h1>
          <p>
            Podaj numer z katalogu BrickLink, zaznacz wady i braki egzemplarza, a algorytm wyliczy cenę na podstawie
            rzeczywistych transakcji z ostatnich sześciu miesięcy.
          </p>
        </div>
      </section>

      <main className="tresc">
        {bladSlownika && (
          <div className="alert blad">
            Nie udało się wczytać słownika wad: {bladSlownika}
          </div>
        )}
        {widok === 'wycena' && <Wycena slownik={slownik} />}
        {widok === 'slownik' && <Slownik slownik={slownik} />}
        {widok === 'metoda' && <JakLiczymy />}
      </main>

      <footer className="stopka">
        <div className="stopka-wnetrze">
          <div>
            <h3>Brix V&amp;S</h3>
            <p>Prototyp aplikacji do wyceny używanych zestawów i minifigurek LEGO Star Wars.</p>
            <p>Praca inżynierska, Uniwersytet WSB Merito Wrocław, 2026.</p>
          </div>
          <div>
            <h3>Źródło danych</h3>
            <p>
              Ceny pochodzą z przewodnika cenowego{' '}
              <a href="https://www.bricklink.com" target="_blank" rel="noreferrer">
                BrickLink
              </a>{' '}
              i służą wyłącznie do obliczenia wyceny.
            </p>
          </div>
          <div>
            <h3>Nitro Brix</h3>
            <p>
              <a href="https://www.nitrobrix.pl" target="_blank" rel="noreferrer">
                www.nitrobrix.pl
              </a>
            </p>
            <p className="drobny">
              LEGO i Star Wars są znakami towarowymi LEGO Group i Lucasfilm Ltd. Aplikacja nie jest z nimi powiązana.
            </p>
          </div>
        </div>
      </footer>
    </div>
  )
}
