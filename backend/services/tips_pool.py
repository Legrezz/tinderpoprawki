"""Hand-curated dating tip pool (used as fallback when AI generation is off or fails).

Each tip has: id, lang, topic, title, body (markdown allowed), cta.
Topics: mbti, attachment, ghosting, opener, profile, conversation, redflags, photos.
"""
TIPS_POOL: list[dict] = [
    # ---------------- PL ----------------
    {"id": "pl-mbti-1", "lang": "pl", "topic": "mbti",
     "title": "Dlaczego ENFP-A znika po 3 dniach intensywnej rozmowy",
     "body": "ENFP zakochuje się w *idei* osoby zanim Cię pozna. 3 dni intensu + nagła cisza = potrzeba „spowolnienia bodźców”. Nie ghosting — emocjonalny reset. Wyślij za 5 dni jedną luźną wiadomość bez presji.",
     "cta": "Sprawdź czyj profil dał Ci znikającą odpowiedź — w 30 sekund."},
    {"id": "pl-attachment-1", "lang": "pl", "topic": "attachment",
     "title": "3 sygnały że masz do czynienia z lękowym stylem przywiązania",
     "body": "1) Pisze 5 wiadomości pod rząd jeśli odpisujesz wolniej. 2) Często „testuje” Cię pytaniami w stylu „już Ci się znudziłem?”. 3) Szybko mówi o uczuciach po 2 dniach. To NIE jest red flag — to potrzeba bezpieczeństwa.",
     "cta": "Premium analiza powie Ci jaki to typ + jak z nim rozmawiać."},
    {"id": "pl-ghosting-1", "lang": "pl", "topic": "ghosting",
     "title": "Najczęstszy powód ghostowania (i to NIE jest brak zainteresowania)",
     "body": "Według 2024 Tinder Year-in-Swipe 41% ghostingu wynika z **przeładowania match'ami**, nie z odrzucenia. Druga osoba miała Cię na 8. miejscu w głowie. Rozwiązanie: pierwsza wiadomość musi być personalizowana, nie „hej, co tam”.",
     "cta": "Wygeneruj otwierającą wiadomość dopasowaną do jej profilu."},
    {"id": "pl-opener-1", "lang": "pl", "topic": "opener",
     "title": "Wzór otwierającej wiadomości która podnosi response rate o 67%",
     "body": "Schemat: **[Obserwacja z jej profilu] + [Konkretne pytanie zamknięte z 2 opcjami]**. Przykład: „Widzę na zdjęciu kawę z latte art — espresso pijesz na stojąco czy lubisz wolne poranki?” Mózg woli wybierać niż się zastanawiać.",
     "cta": "Wrzuć jej profil — wygenerujemy 4 wersje otwarcia."},
    {"id": "pl-profile-1", "lang": "pl", "topic": "profile",
     "title": "Jedno zdanie w bio które zwiększa liczbę match'ów o 30%",
     "body": "„Szukam kogoś kto…” jest słabsze niż **„Najlepszy weekend to dla mnie…”**. Pierwsze jest abstrakcyjne, drugie tworzy obraz w głowie. Wymień 2 konkretne aktywności (np. „wycieczka w Tatry + kebab na koniec dnia”).",
     "cta": "Wrzuć swój profil — premium AI oceni co poprawić."},
    {"id": "pl-conversation-1", "lang": "pl", "topic": "conversation",
     "title": "3-2-1 reguła kończenia rozmowy żeby chciała wrócić",
     "body": "3 wiadomości otwierające temat → 2 odpowiedzi rozwijające → **1 wiadomość kończąca z otwartą pętlą** („masz rację, ale myślę że zmieniłabyś zdanie po jednym pytaniu… powiem Ci jutro 😉”). Brain hates open loops — wraca po nią.",
     "cta": "Premium pokazuje gdzie Twoje rozmowy padają."},
    {"id": "pl-redflags-1", "lang": "pl", "topic": "redflags",
     "title": "5 fraz w bio które krzyczą „dramat wkrótce”",
     "body": "1) „Nie szukam gier umysłowych”, 2) „Tylko poważne osoby”, 3) „Bez ex-friends”, 4) „Mam swój świat”, 5) „Nie pytaj o szczegóły — sam zobaczysz”. Każda = projekcja poprzedniego doświadczenia. Możliwe ale wymaga delikatności.",
     "cta": "Premium robi pełną red/green flag analizę profilu."},
    {"id": "pl-photos-1", "lang": "pl", "topic": "photos",
     "title": "Kolejność zdjęć która zwiększa swipe-right o 2x",
     "body": "1. Pojedyncze, ostre, naturalne światło, uśmiech zamknięty. 2. Aktywność (sport/podróż). 3. Z przyjaciółmi (social proof). 4. Z psem/kotem (jeśli masz — boost 14%). 5. Pełna sylwetka. Selfie z lustra **na końcu albo wcale**.",
     "cta": "Wrzuć swoje zdjęcia — AI oceni które wywalić."},

    # ---------------- EN ----------------
    {"id": "en-mbti-1", "lang": "en", "topic": "mbti",
     "title": "Why ENFP-A disappears after 3 days of intense chat",
     "body": "ENFP falls in love with the *idea* of a person before knowing them. 3 days of intensity + sudden silence = a need to 'turn down the stimulation'. Not ghosting — emotional reset. Send one low-pressure message in 5 days.",
     "cta": "Find out whose profile gave you the silent treatment — in 30s."},
    {"id": "en-attachment-1", "lang": "en", "topic": "attachment",
     "title": "3 signs you're dating an anxious attachment style",
     "body": "1) Sends 5 messages in a row if you reply slowly. 2) Tests you with 'are you bored already?' lines. 3) Talks about feelings on day 2. NOT a red flag — a need for safety.",
     "cta": "Premium analysis tells you the type + how to talk to them."},
    {"id": "en-ghosting-1", "lang": "en", "topic": "ghosting",
     "title": "The #1 reason for ghosting (it's NOT lack of interest)",
     "body": "Per 2024 Tinder Year-in-Swipe, 41% of ghosting is **match overload**, not rejection. You were #8 in their head. Fix: first message must be personalized — not 'hey, what's up'.",
     "cta": "Generate an opener tailored to her profile."},
    {"id": "en-opener-1", "lang": "en", "topic": "opener",
     "title": "Opener template that boosts response rate by 67%",
     "body": "Pattern: **[Observation from profile] + [Closed question with 2 options]**. Example: 'I see latte art in your pic — do you take espresso standing, or are you a slow morning kind?' Brains prefer picking to thinking.",
     "cta": "Drop her profile — we'll generate 4 opener variations."},
    {"id": "en-profile-1", "lang": "en", "topic": "profile",
     "title": "One bio line that lifts matches by 30%",
     "body": "'Looking for someone who...' is weaker than **'A perfect weekend is...'**. First is abstract; second paints a picture. List 2 concrete activities (e.g. 'hike + kebab finish').",
     "cta": "Drop your profile — premium AI shows what to fix."},
    {"id": "en-conversation-1", "lang": "en", "topic": "conversation",
     "title": "The 3-2-1 rule of ending a chat so she comes back",
     "body": "3 messages opening a topic → 2 building on it → **1 closing message with an open loop** ('you're right, but I bet you'd flip after one question… I'll tell you tomorrow 😉'). Brains hate open loops.",
     "cta": "Premium shows where your chats die."},
    {"id": "en-redflags-1", "lang": "en", "topic": "redflags",
     "title": "5 bio phrases that scream 'drama incoming'",
     "body": "1) 'No mind games', 2) 'Serious only', 3) 'No ex-friends', 4) 'I have my world', 5) 'Don't ask, you'll see'. Each = projection of a past wound. Possible — requires care.",
     "cta": "Premium runs a full red/green flag analysis."},
    {"id": "en-photos-1", "lang": "en", "topic": "photos",
     "title": "Photo order that doubles swipe-right",
     "body": "1. Solo, sharp, natural light, closed smile. 2. Activity (sport/travel). 3. With friends (social proof). 4. With dog/cat (+14%). 5. Full body. Mirror selfie **last or never**.",
     "cta": "Drop your pics — AI says which to delete."},
]


def pick_tip(lang: str, used_ids_in_order: list[str]) -> dict | None:
    """LRU rotation. ``used_ids_in_order`` is the list of tip ids previously sent
    in `lang`, **most recent first**. Returns the pool tip that is either unused
    or least-recently used.
    """
    pool = [t for t in TIPS_POOL if t["lang"] == lang]
    if not pool:
        return None
    # First, any tip never used
    used_set = set(used_ids_in_order)
    fresh = [t for t in pool if t["id"] not in used_set]
    if fresh:
        return fresh[0]
    # All used — return the one whose last use is the furthest back
    def last_index(tip_id: str) -> int:
        try:
            return used_ids_in_order.index(tip_id)
        except ValueError:
            return 10**9
    return max(pool, key=lambda t: last_index(t["id"]))
