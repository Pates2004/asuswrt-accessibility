# ASUSWRT Accessibility

Dodatek NVDA ułatwiający obsługę panelu [ASUSWRT](https://www.asus.com/content/asuswrt/) klawiaturą i czytnikiem ekranu. Powstał dla ASUS ROG Strix GS-BE7200 z polskim interfejsem. Obsługuje Firefox, Chrome i Edge. Próby z działającym NVDA obejmowały Firefox i Chrome.

## Instalacja

1. Pobierz plik `.nvda-addon` z [wydań na GitHubie](https://github.com/Pates2004/asuswrt-accessibility/releases/latest).
2. Otwórz pobrany plik, potwierdź instalację w NVDA i uruchom ponownie NVDA. Dodatek wymaga NVDA 2025.1 lub nowszego. Wersję 0.4.0 sprawdzono na NVDA 2026.3.1.
3. Otwórz panel routera przez HTTP lub HTTPS w przeglądarce. Odśwież kartę, jeśli była już otwarta. Dodatek uruchamia się automatycznie pod `192.168.50.1`, `asusrouter.com` i `www.asusrouter.com`. Wystarczy sama instalacja dodatku NVDA.

## Ustawienia i własny skrót

- Wejdź w menu NVDA → **Preferencje → Ustawienia → ASUSWRT Accessibility**.
- Jeśli router ma inny adres, wpisz go w polu **Adres routera** i zatwierdź przez **OK** lub **Zastosuj**. Przykładowy adres HTTPS z niestandardowym portem to `https://192.168.50.1:8443/`.
- Przycisk **Otwórz panel ASUS** korzysta z adresu w polu i wybranej przeglądarki. Możesz wybrać też domyślną przeglądarkę systemu.
- Własną kombinację przypiszesz w **Preferencje → Zdarzenia wejścia → ASUSWRT Accessibility → Otwiera ustawienia ASUSWRT Accessibility**. Zaznacz polecenie, wybierz **Dodaj**, naciśnij kombinację, a potem zapisz zmiany. Polecenie początkowo nie ma przypisanego skrótu.

## Nawigacja po routerze

W trybie przeglądania NVDA:

| Klawisz | Działanie |
| --- | --- |
| `H` | Następny nagłówek |
| `K` | Następny link, w tym pozycje menu i zakładki |
| `B` | Następny przycisk lub przełącznik |
| `E` | Następne pole edycji |
| `D` | Następny punkt orientacyjny |
| `NVDA+F7` | Lista elementów |

`Tab` i `Shift+Tab` przechodzą zgodnie z kolejnością fokusu NVDA i przeglądarki. Na ekranie logowania dodatek zapewnia dodatkowe przejście z ostatniego pola do **Zaloguj się**. `Enter` wysyła formularz. Początek strony logowania pomija dwa techniczne komunikaty `about:blank`.

W kreatorze pierwszej konfiguracji dodatek nazywa pola administratora i sieci Wi-Fi oraz pomaga odczytać komunikaty walidacji. Ustawienia Aura RGB są na pulpicie. Diody systemowe mają osobny przełącznik w **AiMesh → Ustawienia systemowe**.

## Jak to działa

Dodatek korzysta z IAccessible2 i uzupełnia informacje w buforze trybu przeglądania NVDA. Dodaje role, nazwy i stany wybranym elementom ASUSWRT. Zatwierdzenie elementu wywołuje jego oryginalną akcję, a walidację oraz zapis wykonuje router. Obsługa obrazu CAPTCHA, dostęp do danych wykresów i dostępność niektórych ekranów zależą od wersji firmware'u i przeglądarki.

Więcej szczegółów jest w [instrukcji obsługi](addon/doc/pl/readme.html), dostępnej również w kategorii ustawień dodatku.

## Budowanie i zgłaszanie problemów

Pobierz źródła i uruchom `python build.py` w katalogu projektu. Skrypt zapisze paczkę w `Installfiles`.

W [zgłoszeniu problemu](https://github.com/Pates2004/asuswrt-accessibility/issues/new) podaj model routera, wersję firmware'u, przeglądarkę, wersję NVDA, nazwę ekranu i kroki odtworzenia. Przy formularzach wystarczą nazwy pól i komunikat błędu. Dane logowania zachowaj u siebie.
