export default function JakLiczymy() {
  return (
    <section className="karta szeroka metoda">
      <h2>Jak liczymy wycenę</h2>
      <div className="wzor" aria-label="W = max(P_ref · Π(1 − k_i) · (1 − b), W_min)">
        W = max( P<sub>ref</sub> · Π(1 − k<sub>i</sub>) · (1 − b), W<sub>min</sub> )
      </div>
      <ol className="kroki">
        <li>
          <h3>Cena rynkowa</h3>
          <p>
            Z przewodnika cenowego BrickLink pobierane są transakcje używanych egzemplarzy z ostatnich sześciu miesięcy.
            Po odrzuceniu wartości odstających (reguła Tukeya) liczona jest mediana. Gdy w Europie jest mniej niż 5
            transakcji, używane są transakcje z całego świata, a w ostateczności aktualne oferty.
          </p>
        </li>
        <li>
          <h3>Cena referencyjna P<sub>ref</sub></h3>
          <p>
            Mediana BrickLink obejmuje egzemplarze w różnym stanie, dlatego mnoży się ją przez korektę bazową, osobną dla
            zestawów i minifigurek. Korektę wyznaczono na sprzedażach egzemplarzy kompletnych i bez wad.
          </p>
        </li>
        <li>
          <h3>Wady fizyczne k<sub>i</sub></h3>
          <p>
            Każda zaznaczona wada mnoży cenę przez (1 − k<sub>i</sub>). Kolejne wady obniżają cenę już pomniejszoną, więc
            wynik nigdy nie spada poniżej zera.
          </p>
        </li>
        <li>
          <h3>Braki b</h3>
          <p>
            Brakujące pudełko, instrukcja i minifigurki są wyceniane ich własną ceną rynkową z BrickLink. Gdy jej brak,
            stosuje się współczynnik zależny od wieku zestawu albo wartość ze słownika.
          </p>
        </li>
        <li>
          <h3>Dolna granica W<sub>min</sub></h3>
          <p>
            Nawet mocno niekompletny zestaw ma wartość jako źródło części: wycena nie spada poniżej wartości obecnych w nim
            minifigurek (albo 10% ceny referencyjnej).
          </p>
        </li>
      </ol>
      <p className="podpowiedz">
        Przedział wyceny wynika z rozrzutu cen transakcji (pierwszy i trzeci kwartyl). Ceny nie obejmują kosztów
        wysyłki.
      </p>
    </section>
  )
}
