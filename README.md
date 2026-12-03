# ASUSWRT Accessibility

[English](README.en.md)

Dodatek NVDA ułatwiający obsługę panelu [ASUSWRT](https://www.asus.com/content/asuswrt/) klawiaturą i czytnikiem ekranu. Obsługuje Firefox, Chrome i Edge.

## Zgodność z routerami

Dodatek opracowano i testowano na routerze **ASUS ROG Strix GS-BE7200**. Testy z NVDA obejmowały Firefox i Chrome.

Dodatek powinien działać także na innych routerach z ASUSWRT, jeśli ich panel ma podobną strukturę menu i formularzy. Zakres obsługi zależy od modelu i wersji firmware'u. Zgodność kolejnych modeli wymaga potwierdzenia na urządzeniu. Jeśli panel ma inny adres, wpisz go w ustawieniach dodatku.

## Instalacja

1. Pobierz plik `.nvda-addon` z [wydań na GitHubie](https://github.com/Pates2004/asuswrt-accessibility/releases/latest).
2. Otwórz pobrany plik, potwierdź instalację w NVDA i uruchom ponownie NVDA. Dodatek wymaga NVDA 2025.1 lub nowszego. Jedna paczka zawiera polski i angielski. Język ustawień oraz pomocy jest dobierany na podstawie języka NVDA.
3. Otwórz panel routera przez HTTP lub HTTPS w przeglądarce. Odśwież kartę, jeśli była już otwarta. Dodatek uruchamia się automatycznie pod `192.168.50.1`, `asusrouter.com` i `www.asusrouter.com`. Wystarczy sama instalacja dodatku NVDA.

## Ustawienia i własny skrót

- Wejdź w menu NVDA → **Preferencje → Ustawienia → ASUSWRT Accessibility**.
- W polu **Adresy routera** wpisuj po jednym adresie w wierszu, bez `http://` i `https://`. Domyślne wpisy to `192.168.50.1` i `asusrouter.com`. Możesz dopisać port, np. `router.home:8443`.
- W polu **Uwzględniane protokoły** wybierz **HTTP i HTTPS** (domyślnie), **Tylko HTTP** albo **Tylko HTTPS**.
- Domyślnie zaznaczona opcja **Automatycznie włączaj dostępność w obsługiwanych przeglądarkach** obejmuje wszystkie przeglądarki ze zgodnym trybem przeglądania NVDA. Po jej odznaczeniu wybierz Chrome, Firefox lub Edge w grupie **Przeglądarki w trybie ręcznym**. Wybór jest zapamiętywany. **Otwórz panel ASUS** używa pierwszego adresu. Otwiera go w domyślnej przeglądarce Windows w trybie automatycznym albo w pierwszej zaznaczonej, zainstalowanej przeglądarce w trybie ręcznym.
- **Nazwy linków w menu** pozwalają używać nazw z dodatku, nazw z ASUSWRT albo obu, gdy się różnią. Jeśli dodatek nie ma własnej nazwy, NVDA czyta nazwę panelu.
- **Czytaj grupy menu routera jako nagłówki** dodaje „Ogólne” i „Ustawienia Zaawansowane” do nawigacji klawiszem `H` i listy nagłówków. Domyślnie oba napisy są czytane jako zwykły tekst. Nagłówki treści, w tym pulpitu, są dostępne w obu trybach.
- **Zapobiegaj samoczynnym ruchom kursora czytania** zachowuje miejsce na stronach ASUSWRT, gdy aktualizacja przesuwa ten sam fragment. Pomija też powrót fokusu do poprzedniego przycisku lub linku w trakcie czytania, gdy nie wykonano nowej akcji. Opcja jest domyślnie włączona. Tab, otwieranie okien i fokus w formularzach działają jak zwykle.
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

`Tab` i `Shift+Tab` uwzględniają pozycje menu i zakładek ASUSWRT. Kiedy pozycja nie obsługuje fizycznego fokusu, NVDA przechodzi do niej w trybie przeglądania. Na logowaniu `Tab` prowadzi z ostatniego pola do **Zaloguj się**, a `Enter` wysyła formularz. Dwie techniczne ramki na początku logowania są odczytywane zgodnie z ustawieniami NVDA.

W Szybkiej konfiguracji Internetu użyj `Tab` i `Shift+Tab`, aby przechodzić po polach oraz przyciskach kreatora, w tym „Poprzedni” i „Następny”. Wciśnij `Enter`, aby użyć przycisku. Dodatek nazywa pola administratora i sieci Wi-Fi, także przy rozdzieleniu pasm, oraz odczytuje komunikaty walidacji. Ustawienia Aura RGB są na pulpicie. Diody systemowe mają osobny przełącznik w **AiMesh → Ustawienia systemowe**.

Na Mapie sieci, w AiMesh, Open NAT i AdGuard DNS użyj `H`, aby przejść do treści. Na pulpicie wybierz **Otwórz listę klientów** i naciśnij `Enter`. Gdy lista się pojawi, NVDA przejdzie do jej nagłówka. `Tab` prowadzi stamtąd do przycisku zamykania.

Ręczne włączenie trybu fokusu klawiszami `NVDA+Spacja` zatrzymuje Tab, Shift+Tab i strzałki w panelu routera. Naciśnij tę samą kombinację, aby wrócić do nawigacji.

Na pulpicie, w monitorze przepustowości, analizatorze ruchu i monitorze ruchu w czasie rzeczywistym użyj `B`, aby znaleźć przycisk z pomiarami. `Enter` otwiera listę z aktualnie dostępnymi wartościami. Na pulpicie lista obejmuje też próbki wysyłania i pobierania z czasem pomiaru, kiedy wykres udostępnia tabelę danych. W monitorze ruchu w czasie rzeczywistym lista zawiera oznaczenia skali wykresu. Czytaj kolejne pomiary strzałkami i zamknij listę klawiszem `Esc`.

Na stronie serwerów VPN klawisze `B`, `Tab` i `Shift+Tab` przechodzą po kontrolkach poszczególnych protokołów w trybie przeglądania. Gdy przełącznik jest widoczny i dodatek rozpozna jego stan, NVDA zgłasza również, czy serwer jest włączony.

W topologii AiMesh klawisze `Tab` i `Shift+Tab` przechodzą między zakładkami Klienci, Informacje o sieci i Zarządzanie. NVDA zgłasza wybraną zakładkę.

## Jak to działa

Dodatek korzysta z IAccessible2 i uzupełnia informacje w buforze trybu przeglądania NVDA. Dodaje role, nazwy i stany wybranym elementom ASUSWRT. Kontrolki konfiguracji uruchamiają oryginalne akcje panelu. Walidację oraz zapis wykonuje router. Obsługa obrazu CAPTCHA, dostęp do danych wykresów i dostępność niektórych ekranów zależą od wersji firmware'u i przeglądarki.

W przypadku graficznych przełączników serwerów VPN dodatek odczytuje kolory małego obszaru ekranu odpowiadającego widocznej kontrolce. Analiza odbywa się lokalnie, w pamięci.

Więcej szczegółów jest w [instrukcji obsługi](addon/doc/pl/readme.html), dostępnej również w kategorii ustawień dodatku.

## Budowanie i zgłaszanie problemów

Pobierz źródła, zainstaluj zależności przez `python -m pip install -r requirements-build.txt` i uruchom `python build.py`. Skrypt skompiluje katalog tłumaczeń i zapisze paczkę w `Installfiles`.

W [zgłoszeniu problemu](https://github.com/Pates2004/asuswrt-accessibility/issues/new) podaj model routera, wersję firmware'u, przeglądarkę, wersję NVDA, nazwę ekranu i kroki odtworzenia. Przy formularzach wystarczą nazwy pól i komunikat błędu. Dane logowania zachowaj u siebie.
