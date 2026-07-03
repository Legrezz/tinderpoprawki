"""7-day onboarding drip course.

When someone subscribes to the newsletter we start them on a 7-day mini course.
Each day they receive one lesson (Day 1 → Day 7). After Day 7 they roll over to
the regular daily-tip rotation.

Each lesson: id, day (1..7), lang, title, body (markdown allowed), cta.
"""
COURSE_LESSONS: list[dict] = [
    # ---------------- PL ----------------
    {"id": "pl-drip-1", "day": 1, "lang": "pl",
     "title": "Dzień 1/7: Najczęstszy błąd w pierwszej wiadomości",
     "body": (
         "Witaj w mini-kursie „7 dni do lepszych match'ów”. Pierwszy temat: dlaczego twoja "
         "pierwsza wiadomość ginie wśród 47 innych.\n\n"
         "**Złota zasada**: nie zaczynaj od „cześć” ani od pytania o samopoczucie. To prosi się "
         "o krótkie „też cześć” i ciszę. Zacznij od **konkretu z jej profilu** + **otwartego "
         "pytania w 2 opcjach**.\n\n"
         "Zamiast: „Hej, jak weekend?”\n"
         "Lepiej: „Widzę latte art na pierwszym zdjęciu — pijesz na stojąco czy lubisz wolne "
         "poranki?”\n\n"
         "Czemu to działa? Mózg woli wybierać niż się zastanawiać. Plus pokazujesz że **patrzysz "
         "na profil** zanim klikniesz „lubię to”.\n\n"
         "**Twoje zadanie na dziś**: wybierz 1 osobę z którą wczoraj zmatchowałeś/aś i napisz "
         "wiadomość według schematu: [obserwacja z profilu] + [pytanie zamknięte z 2 opcjami]. "
         "Jutro: jak czytać między wierszami w bio."
     ),
     "cta": "Wrzuć profil i wygeneruj otwarcie dopasowane do osoby"},
    {"id": "pl-drip-2", "day": 2, "lang": "pl",
     "title": "Dzień 2/7: Czytanie bio między wierszami (3 ukryte sygnały)",
     "body": (
         "Bio Tinderowe to nie jest streszczenie osobowości — to **negocjacja sygnałami**. Oto "
         "3 wzorce które większość ludzi przegapia:\n\n"
         "**1) „Szukam czegoś prawdziwego”** = wcześniej raniona, ostrożna. Nie idź na agresywny "
         "flirt w 1. wiadomości. Buduj zaufanie.\n\n"
         "**2) „Lubię proste przyjemności”** = często introwertyk, zmęczony performansem. Zaproś "
         "na coś kameralnego (kawa, spacer), nie na imprezę.\n\n"
         "**3) Lista konkretów (Krk, ENFP, pies)** = wyselekcjonowana — chce by ktoś **pasował**, "
         "nie tylko polubił. Możesz odnieść się do 1 punktu i pokazać że masz wspólny grunt.\n\n"
         "**Czerwona flaga**: bio puste + tylko zdjęcia grupowe = niska gotowość, prawdopodobnie "
         "konto „back-burner”.\n\n"
         "**Zadanie**: znajdź 3 profile i zapisz po 1 zdaniu interpretacji bio dla każdego. "
         "Jutro: audyt twoich zdjęć — co zostawić, co wywalić."
     ),
     "cta": "Sprawdź jak AI czyta konkretne bio (premium analiza)"},
    {"id": "pl-drip-3", "day": 3, "lang": "pl",
     "title": "Dzień 3/7: Audyt twoich zdjęć — checklista 1-5",
     "body": (
         "Algorytm Tindera ocenia zdjęcia osobno. Pierwsze ma 80% wpływu na swipe-right. "
         "Optymalna kolejność:\n\n"
         "**1. Solo, ostre, naturalne światło, lekki uśmiech (zamknięte usta).** Nie selfie "
         "z lustra. Zdjęcie przez kogoś, oczy w obiektyw.\n\n"
         "**2. Aktywność.** Sport, podróż, scena, sztuka — coś co krzyczy „mam pasję”.\n\n"
         "**3. Social proof.** Z grupą przyjaciół na evencie. Ale: **stojąc w środku**, nie z boku.\n\n"
         "**4. Ze zwierzęciem.** Tinder data: +14% match rate. Najlepiej pies, kot OK, papuga "
         "działa zaskakująco dobrze.\n\n"
         "**5. Pełna sylwetka.** Jedno zdjęcie pokazujące postawę. Bez kombinezonu narciarskiego.\n\n"
         "**Wywal natychmiast**: 1) selfie z lustra w toalecie, 2) zdjęcia w okularach przeciw"
         "słonecznych (brak oczu = brak zaufania), 3) zdjęcia z ex-partnerem nawet zamazane, "
         "4) zdjęcia sprzed 4+ lat.\n\n"
         "**Zadanie**: ułóż swoje 5 zdjęć w tej kolejności i porównaj z obecną. Jutro: red flagi "
         "vs. green flagi w bio."
     ),
     "cta": "Wrzuć zdjęcia — AI oceni które zostawić"},
    {"id": "pl-drip-4", "day": 4, "lang": "pl",
     "title": "Dzień 4/7: 7 red flagów i 7 green flagów które rozróżnisz w 30 sekund",
     "body": (
         "Szybki test profilowy. Patrzysz na bio + 5 zdjęć przez 30 sekund.\n\n"
         "**🚩 7 red flagów (każdy = -10 pkt zaufania):**\n"
         "1. „Nie szukam gier umysłowych”\n"
         "2. „Tylko poważne osoby”\n"
         "3. Zdjęcia tylko z imprezy / alkohol w 3+ kadrach\n"
         "4. „Nie pytaj o szczegóły — sam zobaczysz”\n"
         "5. Brak zdjęć twarzy w 4 pierwszych kadrach\n"
         "6. „Mam swój świat, nie chcę nikogo w nim zmieniać”\n"
         "7. Lista czego NIE chcesz (vs. czego chcesz)\n\n"
         "**🟢 7 green flagów (każdy = +10):**\n"
         "1. Bio kończy się pytaniem do czytelnika\n"
         "2. Jedno zdjęcie z hobby (czytanie, gotowanie, taniec)\n"
         "3. Wymieniona konkretna książka/film/płyta\n"
         "4. Zdjęcie z rodziną/dzieciakiem siostry — pokazuje stabilność emocjonalną\n"
         "5. Humor self-deprecating ale nie autodestrukcyjny\n"
         "6. „W weekend jadę…” (proaktywny język czasu przyszłego)\n"
         "7. Zdjęcie z aktywności którą **uprawia regularnie** (nie one-shot „kiedyś byłem na "
         "Mont Blanc”).\n\n"
         "**Zadanie**: oceń 3 ostatnie profile po tej skali. Jutro: jak zaprosić na pierwszą "
         "randkę bez ryzyka odrzucenia."
     ),
     "cta": "Pełna red/green flag analiza profilu w premium"},
    {"id": "pl-drip-5", "day": 5, "lang": "pl",
     "title": "Dzień 5/7: Jak zaprosić na pierwszą randkę bez ryzyka odrzucenia",
     "body": (
         "Większość ludzi pyta „chcesz się spotkać?” po 50 wiadomościach. Albo po 3. Oba błędne.\n\n"
         "**Złota proporcja**: 12-20 wiadomości w 2-4 dniach. Ani za szybko (brak zaufania), "
         "ani za wolno (rozmowa się rozcieńcza).\n\n"
         "**Schemat zaproszenia w 3 częściach**:\n"
         "1. **Mostek** — odwołaj się do tematu z rozmowy: „skoro tak narzekałaś na słabą kawę "
         "w pracy…”\n"
         "2. **Konkret** — czas + miejsce + co: „w środę po 19. mam ulubioną kawiarnię na "
         "Kazimierzu, espresso jest tam zbrodnia”\n"
         "3. **Wyjście dla niej** — daje opcję bez utraty twarzy: „daj znać czy ten tydzień "
         "Ci pasuje, jak nie to umówimy się na inny”\n\n"
         "**Czego unikać**: „masz wolny weekend?” (pytanie otwarte = niski commitment), „może "
         "kiedyś?” (vague = nigdy), „jak masz ochotę” (przerzuca decyzję na nią).\n\n"
         "**Jeśli odmówi konkretu** → to nie jest „nie”, to często „nie teraz”. Wróć za 5 dni "
         "z pytaniem o coś niezwiązanego.\n\n"
         "**Zadanie**: zaplanuj jedno zaproszenie według schematu i wyślij dziś. Jutro: kiedy "
         "ghostowanie naprawdę znaczy „brak zainteresowania”."
     ),
     "cta": "Premium pokaże optymalny moment zaproszenia w twojej rozmowie"},
    {"id": "pl-drip-6", "day": 6, "lang": "pl",
     "title": "Dzień 6/7: Kiedy ghostowanie znaczy „nie”, a kiedy „nie teraz”",
     "body": (
         "Nie wszystkie ciche zniknięcia są takie same. Oto dekoder:\n\n"
         "**Rzeczywiste odrzucenie (~30%)** — oznaki:\n"
         "- Odpowiedzi w jednym słowie przez ostatnie 3 wiadomości\n"
         "- Brak pytań zwrotnych z jej strony\n"
         "- Czasy odpowiedzi rosną wykładniczo (10 min → 6 h → 2 dni → cisza)\n"
         "→ **Nie wracaj.** Energia w nową osobę.\n\n"
         "**Przeładowanie (~41%)** — oznaki:\n"
         "- Rozmowa była **żywa** do ostatniej wiadomości\n"
         "- Ona pisała tyle co Ty albo więcej\n"
         "- Tinder Year-in-Swipe 2024: średni user ma 12-18 aktywnych konwersacji\n"
         "→ **Wróć za 5-7 dni** z neutralną wiadomością (mem, link do czegoś związanego z jej "
         "zainteresowaniem). Bez wyrzutów.\n\n"
         "**Życiowy reset (~29%)** — oznaki:\n"
         "- Wspominała stres (egzamin, projekt, przeprowadzka, rodzina)\n"
         "- Cisza zaczęła się raptownie po długiej fazie aktywnej\n"
         "→ **Wróć za 10-14 dni** z empatią („mam nadzieję że projekt się skończył”) bez "
         "presji ani romantycznego ciężaru.\n\n"
         "**Zasada metaregulacyjna**: maksymalnie **jedna próba odzyskania**. Druga = "
         "desperacja, którą czuć na kilometr.\n\n"
         "**Zadanie**: przejrzyj 3 ostatnie ghostnięcia i zaklasyfikuj je po tej skali. Jutro: "
         "ostatni dzień + złożenie wszystkiego w jedną strategię."
     ),
     "cta": "AI rozpozna typ ghostingu w twojej konkretnej rozmowie"},
    {"id": "pl-drip-7", "day": 7, "lang": "pl",
     "title": "Dzień 7/7: Złożenie wszystkiego + bonus -30%",
     "body": (
         "Gratulacje — przeszedłeś przez kompletny framework. Twoja **mapa działania**:\n\n"
         "**Faza 0 — Profil** (dni 3-4)\n"
         "Twoje zdjęcia ułożone 1→5. Bio zakończone pytaniem. Brak red flagów.\n\n"
         "**Faza 1 — Match → 1. wiadomość** (dni 1-2)\n"
         "[obserwacja z profilu] + [pytanie zamknięte z 2 opcjami]. Personalizacja > "
         "objętość.\n\n"
         "**Faza 2 — Rozmowa → zaproszenie** (dni 5-6)\n"
         "12-20 wiadomości w 2-4 dniach. Schemat 3-częściowy. Konkret + wyjście dla niej.\n\n"
         "**Faza 3 — Po randce / po ghostingu**\n"
         "Czytasz typy ghostingu jak w dniu 6. Maksymalnie 1 próba odzyskania.\n\n"
         "**🎁 Twój bonus za ukończenie kursu**\n"
         "Wygenerowaliśmy dla Ciebie **osobisty kod -30%** na pierwszą premium analizę:\n\n"
         "**KOD: {{coupon_code}}**\n"
         "Ważny przez 48h. Jednorazowy. Aktywuj w 1 kliknięciu: {{coupon_url}}\n\n"
         "Co dostajesz w premium: pełna psychologiczna analiza — MBTI, styl przywiązania, "
         "red/green flagi, kompatybilność z TWOIM stylem, predykcja długoterminowa, gotowa "
         "wiadomość otwierająca dopasowana do osoby. 30 sekund analizy warte godzin domysłów.\n\n"
         "Od jutra dostajesz codzienny tip — krótki, konkretny. Możesz się wypisać "
         "w stopce maila.\n\n"
         "Powodzenia. — AI Dating Coach"
     ),
     "cta": "Aktywuj -30% i odpal premium analizę"},

    # ---------------- EN ----------------
    {"id": "en-drip-1", "day": 1, "lang": "en",
     "title": "Day 1/7: The most common opener mistake",
     "body": (
         "Welcome to '7 days to better matches'. Topic 1: why your first message dies among 47 others.\n\n"
         "**Golden rule**: don't open with 'hey' or 'how's your day'. That begs for a one-word 'too' "
         "and silence. Open with **a specific observation from her profile** + **a closed-ended "
         "question with 2 options**.\n\n"
         "Instead of: 'hey, how was the weekend?'\n"
         "Try: 'I see latte art in your first pic — do you take espresso standing, or are you a slow "
         "morning kind?'\n\n"
         "Why it works: brains prefer picking to thinking. Plus you show **you actually read the "
         "profile** before tapping 'like'.\n\n"
         "**Today's task**: pick one recent match and write a message using [observation] + [closed "
         "question with 2 options]. Tomorrow: reading bios between the lines."
     ),
     "cta": "Drop her profile and we'll generate the perfect opener"},
    {"id": "en-drip-2", "day": 2, "lang": "en",
     "title": "Day 2/7: Reading bios between the lines (3 hidden signals)",
     "body": (
         "A bio is not a personality summary — it's a **signal negotiation**. 3 patterns most people miss:\n\n"
         "**1) 'Looking for something real'** = previously hurt, cautious. Don't push aggressive flirt "
         "in the first message. Build trust.\n\n"
         "**2) 'I like simple pleasures'** = often introvert, tired of performing. Invite to something "
         "low-key (coffee, walk), not a party.\n\n"
         "**3) A list of specifics (city, MBTI, dog)** = curated — they want someone who **fits**, not "
         "just likes. Reference one point to show common ground.\n\n"
         "**Red flag**: empty bio + only group photos = low intent, likely a 'back-burner' account.\n\n"
         "**Task**: find 3 profiles and write one-sentence interpretations of each bio. Tomorrow: audit "
         "your own photos."
     ),
     "cta": "See how AI reads a specific bio (premium analysis)"},
    {"id": "en-drip-3", "day": 3, "lang": "en",
     "title": "Day 3/7: Photo audit — the 1-5 checklist",
     "body": (
         "Tinder's algorithm rates photos individually. The first carries 80% of swipe-right weight. "
         "Optimal order:\n\n"
         "**1. Solo, sharp, natural light, closed-mouth smile.** Not a mirror selfie. Taken by someone "
         "else, eyes into lens.\n\n"
         "**2. Activity.** Sport, travel, stage, art — something that screams 'I have a passion'.\n\n"
         "**3. Social proof.** With friends at an event. But: **standing center**, not on the edge.\n\n"
         "**4. With an animal.** Tinder data: +14% match rate. Dog best, cat OK, parrots work "
         "surprisingly well.\n\n"
         "**5. Full body.** One shot showing posture. No full ski suit.\n\n"
         "**Delete immediately**: 1) bathroom mirror selfie, 2) sunglasses-on photos (no eyes = no "
         "trust), 3) photos with an ex even blurred, 4) photos older than 4 years.\n\n"
         "**Task**: arrange your 5 photos in this order. Tomorrow: red flags vs. green flags."
     ),
     "cta": "Drop your pics — AI will say which to keep"},
    {"id": "en-drip-4", "day": 4, "lang": "en",
     "title": "Day 4/7: 7 red flags & 7 green flags you can spot in 30 seconds",
     "body": (
         "Quick profile test. You scan bio + 5 photos for 30 seconds.\n\n"
         "**🚩 7 red flags (each = -10 trust):**\n"
         "1. 'No mind games'\n"
         "2. 'Serious only'\n"
         "3. Only party photos / alcohol in 3+ frames\n"
         "4. 'Don't ask, you'll see'\n"
         "5. No face shots in the first 4 frames\n"
         "6. 'I have my own world, don't try to change me'\n"
         "7. List of what they DON'T want (vs. what they do)\n\n"
         "**🟢 7 green flags (each = +10):**\n"
         "1. Bio ends with a question to the reader\n"
         "2. One photo of a hobby (reading, cooking, dance)\n"
         "3. A specific book/movie/album named\n"
         "4. Photo with family / sister's kid — shows emotional stability\n"
         "5. Self-deprecating humor that isn't self-destructive\n"
         "6. 'This weekend I'm…' (proactive future-tense language)\n"
         "7. Photo of an activity they **practice regularly** (not a one-shot 'I climbed Mont Blanc once').\n\n"
         "**Task**: rate your last 3 profiles on this scale. Tomorrow: the date invite."
     ),
     "cta": "Full red/green flag analysis in premium"},
    {"id": "en-drip-5", "day": 5, "lang": "en",
     "title": "Day 5/7: Asking for the first date without rejection risk",
     "body": (
         "Most people ask 'wanna meet?' after 50 messages. Or after 3. Both wrong.\n\n"
         "**Sweet spot**: 12-20 messages over 2-4 days. Too fast = no trust; too slow = the chat dilutes.\n\n"
         "**3-part invite formula**:\n"
         "1. **Bridge** — reference a topic from the chat: 'since you were complaining about bad office "
         "coffee…'\n"
         "2. **Specific** — time + place + what: 'I have a favorite cafe in Kazimierz, Wednesday after 7. "
         "Their espresso is a crime'\n"
         "3. **Her out** — gives an option without losing face: 'lmk if this week works, otherwise we "
         "find another'\n\n"
         "**Avoid**: 'free this weekend?' (open question = low commitment), 'maybe sometime?' (vague = "
         "never), 'if you feel like it' (offloads the decision).\n\n"
         "**If she rejects the specific** → that's often 'not now', not 'no'. Come back in 5 days with "
         "something unrelated.\n\n"
         "**Task**: plan one invite using the formula and send it today. Tomorrow: decoding ghosting."
     ),
     "cta": "Premium shows the optimal invite moment in your chat"},
    {"id": "en-drip-6", "day": 6, "lang": "en",
     "title": "Day 6/7: When ghosting means 'no' vs. 'not now'",
     "body": (
         "Not all silences are equal. Decoder:\n\n"
         "**Real rejection (~30%)** — signs:\n"
         "- Single-word replies the last 3 messages\n"
         "- No questions back from her\n"
         "- Response times grow exponentially (10m → 6h → 2d → silence)\n"
         "→ **Don't return.** Energy into someone new.\n\n"
         "**Overload (~41%)** — signs:\n"
         "- The chat was **alive** until the last message\n"
         "- She wrote as much as you, or more\n"
         "- Tinder Year-in-Swipe 2024: average user has 12-18 active threads\n"
         "→ **Return in 5-7 days** with a neutral message (meme, link related to her interest). No "
         "accusations.\n\n"
         "**Life reset (~29%)** — signs:\n"
         "- Mentioned stress (exam, project, moving, family)\n"
         "- Silence started abruptly after a long active phase\n"
         "→ **Return in 10-14 days** with empathy ('hope the project wrapped up') without pressure.\n\n"
         "**Meta-rule**: at most **one recovery attempt**. A second = desperation, smelled from a mile.\n\n"
         "**Task**: review your 3 most recent ghostings and classify them. Tomorrow: putting it all together."
     ),
     "cta": "AI can classify ghosting in your specific chat"},
    {"id": "en-drip-7", "day": 7, "lang": "en",
     "title": "Day 7/7: Putting it together + your -30% bonus",
     "body": (
         "Congrats — you've finished the full framework. Your **action map**:\n\n"
         "**Phase 0 — Profile** (days 3-4)\n"
         "Photos arranged 1→5. Bio ends with a question. No red flags.\n\n"
         "**Phase 1 — Match → first message** (days 1-2)\n"
         "[Observation] + [closed question with 2 options]. Personalization > volume.\n\n"
         "**Phase 2 — Chat → invite** (days 5-6)\n"
         "12-20 messages over 2-4 days. 3-part formula. Specific + her out.\n\n"
         "**Phase 3 — After date / after ghost**\n"
         "Read ghost types from Day 6. At most 1 recovery attempt.\n\n"
         "**🎁 Your completion bonus**\n"
         "We minted a **personal -30% code** for your first premium analysis:\n\n"
         "**CODE: {{coupon_code}}**\n"
         "Valid for 48h. One-time use. Activate in one click: {{coupon_url}}\n\n"
         "What's in premium: full psychological breakdown — MBTI, attachment style, red/green "
         "flags, compatibility with YOUR style, long-term prediction, and a ready-to-send opener "
         "tailored to the person. 30 seconds of analysis worth hours of guessing.\n\n"
         "From tomorrow you get one daily tip — short, specific. Unsubscribe in any footer.\n\n"
         "Good luck. — AI Dating Coach"
     ),
     "cta": "Activate -30% and run premium analysis"},
]

# Quick lookup helpers
def lessons_by_lang(lang: str) -> list[dict]:
    return sorted([x for x in COURSE_LESSONS if x["lang"] == lang], key=lambda x: x["day"])


def lesson_for_day(lang: str, day: int) -> dict | None:
    for lesson in COURSE_LESSONS:
        if lesson["lang"] == lang and lesson["day"] == day:
            return lesson
    return None


COURSE_LEN = 7
