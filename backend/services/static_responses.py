"""Large static response database for AI Dating Coach.

Used as a fallback when OpenRouter is unavailable, and as an enrichment
source to add variety to AI-generated reports. Polish + English.

Contains hundreds of curated dating-coaching strings grouped by category,
tone and mode. Picks are deterministic when given a seed.
"""
from __future__ import annotations
import random
from typing import Dict, List, Optional


# ----------------------- Messages by tone & mode -----------------------
# Each tone has variants for different modes/situations.
MESSAGES = {
    "pl": {
        "safe": [
            "Hej, super że odpisałaś. Co dziś u Ciebie?",
            "Cześć! Twój profil mnie zaciekawił – piszesz, że lubisz {hook}, opowiedz coś więcej.",
            "Wpadłeś mi w oko, ale chcę pogadać zanim cokolwiek zaproponuję. Co lubisz robić w weekendy?",
            "Dobrze, że trafiliśmy na siebie. Czego ostatnio szukasz tu na apce?",
            "Mam wrażenie, że nadajemy na podobnych falach. Spróbujemy zamienić to w konkretną rozmowę?",
            "Hej, jak Ci minął tydzień? Bez zbędnych pytań – odpowiedz tylko jeśli masz nastrój.",
            "Ciekawi mnie, co jeszcze stoi za Twoim bio. Opowiesz coś, czego nie ma na zdjęciach?",
            "Cześć, miło Cię tu spotkać. Co czytasz / oglądasz ostatnio?",
            "Twoja rozmowa jest świeża, podoba mi się. Co dziś robiłaś?",
            "Cześć, jestem fanem ludzi, którzy {hook}. Skąd u Ciebie to zainteresowanie?",
            "Dobry vibe od Ciebie. Wolisz pisać czy zadzwonić kiedyś krótko?",
            "Czytam Twój profil i myślę: konkretna osoba. Co w tej apce najbardziej Ci pasuje?",
            "Hej, fajnie się piszę z kimś, kto nie zarzuca jednowyrazowymi odpowiedziami :)",
            "Nie chcę zmarnować Twojego czasu – jeśli klika, zaproponuję kawę.",
            "Jestem ciekawy Twojej historii, ale powoli. Co dziś ucieszyło?",
        ],
        "casual": [
            "Dobra, łapię vibe – idziemy na kawę w weekend?",
            "Ej, zamiast się tu nakręcać – sobota, kawa, 15:00. Pasuje?",
            "Pizza, browar, planszówka – wybierz jedno, robimy w piątek.",
            "Wiesz co, niech Ci będzie. Zaproszę Cię na coś dobrego. Wolisz wino czy kawę?",
            "Pisze się fajnie, ale wolę rozmawiać na żywo. Środa wieczorem?",
            "Słuchaj, gadanie online jest dobre, ale chodźmy gdzieś. Masz wolny weekend?",
            "Robię test 'czy w realu też jest fajnie'. Twoja kolej zaproponować miejsce :)",
            "Aplikacja apką – ale chodźmy w końcu na to piwo / na tę kawę.",
            "Lubię pisać z Tobą, ale wolę widzieć Twój uśmiech. Spotkajmy się.",
            "Mam dobre miejsce na śniadanie w sobotę – wpadasz?",
            "Wybór: park, kawiarnia, planszówki w pubie. Wybierasz, ja przyjeżdżam.",
            "Czekać dłużej nie ma sensu. Środa 19:00, kawa na Mokotowskiej?",
            "Słuchaj, ja jestem typem 'spotkaj się i zobacz'. Robimy to?",
            "Gadanie tu nie ma już sensu – żywiej będzie przy stoliku. Pasuje?",
            "Daj znać, kiedy masz wolne, zarezerwuję miejsce.",
        ],
        "flirty": [
            "Jesteś gorsza, niż się tu reklamujesz. To komplement.",
            "Mam taki plan: kawa, Ty, ja, dużo dobrego śmiechu. Wciągasz?",
            "Twoje 'no co tam' jest słodsze, niż się spodziewałem.",
            "Powiedz mi prawdę – jesteś tu, żeby flirtować, czy szukasz czegoś poważniejszego?",
            "Ostrzegam: piszę bezpośrednio, nie 'może kiedyś'. Spotykamy się?",
            "Jeśli będziesz tak odpisywać, kupię Ci kwiaty zanim się zobaczymy.",
            "Twoje zdjęcia są dobre, ale Twoja głowa jeszcze lepsza. Sprawdźmy to przy stoliku.",
            "Hej, śliczna. Słuchaj – bez gier, mam Cię ochotę zaprosić na drinka.",
            "Daj mi szansę zaskoczyć Cię na żywo. Środa? Piątek?",
            "Już zacząłem planować naszą pierwszą historię na 'jak się poznaliśmy'.",
            "Twój uśmiech mnie kupił. Resztę odbiorę osobiście.",
            "Ostrzegam – jeśli się spotkamy, kasujesz apkę następnego dnia.",
            "Mam wrażenie, że będzie z nas dobry duet. Zobaczymy w realu?",
            "Pisz dalej w tym tempie, a jutro stoję pod Twoim domem z kawą.",
            "Lubię Cię już teraz, a jeszcze nawet nie usłyszałem Twojego głosu.",
        ],
        "specific": [
            "Sobota 18:00, Cosmo Hala Koszyki – mają najlepsze burgery i wino. Wpadasz?",
            "Wtorek wieczorem, Krakowska 12 – knajpa winna, polecam. Rezerwuję dwa miejsca?",
            "Niedziela 11:00, śniadanie w Dziurce od Klucza, znam menedżera. Pasuje?",
            "Piątek 20:00, Pijalnia Czekolady Wedla – kameralnie, ciekawie. Idziesz?",
            "Sobota południe, spacer Łazienki + ramen na Mokotowie. Mam plan, Ty się zgódź.",
            "Środa 19:00, Coffeedesk Mokotowska 12 – kawa od baristy mistrza Polski. Idziemy?",
            "Czwartek 18:00, Niebo na ziemi – tarasy, koktajle, widok na Wisłę. Bukuję?",
            "Sobota 16:00, planszówki w PRL klubie + piwa rzemieślnicze. Robimy?",
            "Piątek 19:30, wystawa Picassa w Zachęcie + kolacja w Talar. Mam bilety – odbierasz drugi?",
            "Niedziela 10:30, jazda na rolkach Wisłostradą, później kawa. Wchodzisz?",
            "Sobota 14:00, mecz Legii (mam dwie wejściówki) + pizza po. Wchodzisz?",
            "Wtorek 18:00, Zapiecek przy Świętojańskiej – pierogi i kompot. Czemu nie?",
            "Piątek po pracy: Hala Koszyki, sushi + lampka. 19:30 tam.",
            "Czwartek 19:00, Forum Praga – burger, music, vintage vibe. Pasuje?",
            "Sobota rano: koło rowerowe nad Zalewem Zegrze + termos kawy. 9:00 start.",
        ],
    },
    "en": {
        "safe": [
            "Hey, nice to match. What kind of day are you having?",
            "Your profile caught my eye, especially the {hook} part. Tell me more?",
            "I'd rather actually chat than play it cool. What are weekends usually about for you?",
            "Good to find you here. What brought you to the app lately?",
            "Same wavelength I think. Want to actually try a conversation?",
            "How's your week been? Reply only if you feel like it.",
            "Curious about the story behind your bio. Anything not on the photos?",
            "Hey! What are you reading or watching at the moment?",
            "You write in a way I like – fresh. What did you do today?",
            "I'm a fan of people who {hook}. Where did that interest come from?",
            "Good vibe. Do you prefer texting or jumping on a quick call sometime?",
            "Reading your profile, you seem pretty grounded. What's the best part of dating apps for you?",
            "Refreshing to chat with someone who doesn't just throw 'hey' back.",
            "I won't waste your time – if it clicks, I'll suggest coffee.",
            "Curious about your story but slowly. What made you smile today?",
        ],
        "casual": [
            "Alright, I'm feeling the vibe – coffee this weekend?",
            "Let's stop typing and just meet. Saturday, 3pm coffee?",
            "Pizza, beer or board games? Pick one – we're doing it Friday.",
            "OK, I'll spoil you with something nice. Wine or coffee person?",
            "We chat well, but I'm a 'see them in real life' guy. Wednesday evening?",
            "Online is fine but in-person is better. You free this weekend?",
            "Doing my 'is she fun in real life too' test. Your turn to suggest a spot :)",
            "App is the app – let's get that drink in real life.",
            "I like texting you, but I'd rather see your smile. Let's meet.",
            "I know a good brunch place for Saturday – in?",
            "Pick: park, café, or board games at a pub. You choose, I'll show up.",
            "Waiting longer doesn't help. Wednesday 7pm, coffee at the place I like?",
            "I'm a 'just meet and see' type. Game?",
            "Texting will only get us so far – let's grab a table.",
            "Tell me when you're free, I'll book a spot.",
        ],
        "flirty": [
            "You're worse than your profile suggests. That's a compliment.",
            "My plan: coffee, you, me, a lot of good laughs. Are you in?",
            "Your 'not much' is the cutest 'not much' I've gotten today.",
            "Tell me honestly – are you here to flirt or actually meet someone?",
            "Fair warning: I write directly, not 'maybe someday'. Are we meeting?",
            "If you keep replying like that, I'll bring you flowers before we even meet.",
            "Your photos are good, your mind is better. Let's verify that at a table.",
            "Hi, gorgeous. No games – I want to take you out for a drink.",
            "Give me a chance to surprise you in real life. Wednesday? Friday?",
            "Already drafting our 'how we met' story.",
            "Your smile got me. The rest I'll collect in person.",
            "Warning – if we meet, you're deleting the app the next day.",
            "I think we'd make a good duo. Let's verify offline?",
            "Reply like that one more time and I'm at your door with coffee tomorrow.",
            "I like you already, and I haven't even heard your voice.",
        ],
        "specific": [
            "Saturday 6pm, Cosmo Hala Koszyki – best burgers + good wine. In?",
            "Tuesday evening, Krakowska 12 – wine bar I love. Booking two?",
            "Sunday 11am, brunch at Dziurka od Klucza. I know the manager. Game?",
            "Friday 8pm, Wedel Chocolate House – intimate, interesting. Coming?",
            "Saturday noon: Łazienki Park walk + ramen after. I planned it, just say yes.",
            "Wednesday 7pm, Coffeedesk Mokotowska 12 – Polish barista champion. We go?",
            "Thursday 6pm, Niebo na Ziemi – terrace, cocktails, river view. Book it?",
            "Saturday 4pm, board games at PRL Klub + craft beers. Doing it?",
            "Friday 7:30, Picasso exhibition at Zachęta + dinner at Talar. I have tickets – take the second?",
            "Sunday 10:30, rollerblading along the Vistula + coffee after. In?",
            "Saturday 2pm, Legia football (I have two tickets) + pizza after. You in?",
            "Tuesday 6pm, Zapiecek on Świętojańska – pierogi & compote. Why not?",
            "Friday after work: Hala Koszyki, sushi & a glass. 7:30 there.",
            "Thursday 7pm, Forum Praga – burger, music, vintage vibe. Game?",
            "Saturday morning: cycle around Zegrze Lake + thermos of coffee. 9am start.",
        ],
    },
}


# ----------------------- Diagnoses -----------------------
DIAGNOSES = {
    "pl": [
        "Macie dobrą bazę emocjonalną, ale rozmowa kręci się w kółko. Bez ruchu w stronę spotkania, zainteresowanie szybko ostygnie.",
        "Wyraźna chemia w pierwszych wiadomościach, ale tempo siadło. To klasyczne 'wygasanie' – potrzebny konkretny ruch.",
        "Po jej stronie sygnałów zainteresowania jest sporo, problemem jest Twoja zachowawczość. Bardziej zdecydowanie = większa szansa.",
        "Dynamika lekko nierówna – Ty piszesz dłużej, ona krócej. To zwykle znaczy, że chce, byś inwestował, ale sama nie chce być nudna.",
        "Klikacie intelektualnie, ale brakuje napięcia. Wprowadź lekki flirt, inaczej zaszufladkuje Cię do 'fajny kolega'.",
        "Profil i zdjęcia są dobre, ale Twoje wiadomości są poniżej tego poziomu. Wyrównaj rejestr.",
        "Sygnały zielone: szybkie odpowiedzi, pytania zwrotne, użycie imienia. Action: zaproś na spotkanie w 2 wiadomościach.",
        "Czerwone flagi: jednowyrazowe odpowiedzi, brak pytań zwrotnych. Najprawdopodobniej szuka rozproszenia, nie partnera.",
        "Rozmowa ma dwie warstwy: powierzchnia (smalltalk) i głębia (jej autentyczne odpowiedzi gdy pytasz konkretnie). Idź w głębię.",
        "Klasyczna dynamika 'flirt po obu stronach, ale nikt nie proponuje randki'. Bądź pierwszy.",
        "Jej styl pisania jest bezpieczny – nie testuje, ale i nie odpycha. Zrób krok, zobaczymy reakcję.",
        "Konwersacja jest 6/10, ale Ty potrafisz wyciągnąć ją na 9/10 jednym konkretnym pytaniem.",
        "Po stronie 'okazji' jest 60%, po stronie 'realnego zainteresowania' 40%. Działaj szybko, zanim straci ciekawość.",
        "Widoczne 'gra w niedostępność' – obie strony nie chcą wypaść na zdesperowane. Wyłam się i daj konkret.",
        "Profil dobry, treść słaba. Wzmocnij rozmowy konkretnym, ciekawym pytaniem zamiast 'co u Ciebie'.",
    ],
    "en": [
        "Solid emotional ground but the chat is looping. Without a move toward meeting, interest will cool fast.",
        "Clear early chemistry, but pace dropped. Classic fade pattern – needs a concrete move.",
        "Plenty of interest signals from her, the bottleneck is your hesitation. Be more decisive = better odds.",
        "Slightly uneven – you write longer, she shorter. Usually means she wants you to invest but won't bore you.",
        "Intellectual click, but tension is missing. Light flirt, or you'll get 'nice guy' filed away.",
        "Profile is solid, photos good, but your messages are below that level. Match the register.",
        "Green lights: fast replies, return questions, name usage. Action: invite to meet in next 2 messages.",
        "Red flags: one-word replies, no return questions. Likely seeking distraction, not a partner.",
        "Conversation has two layers: surface smalltalk and depth (her real answers when you ask specifically). Aim for depth.",
        "Classic 'both flirting, no one suggests a date' dynamic. Be the first.",
        "Her writing is safe – doesn't test, doesn't push away. Make the move, see the reaction.",
        "Conversation is 6/10, but you can pull it to 9/10 with one specific question.",
        "Opportunity side: 60%. Real interest side: 40%. Move fast before she loses curiosity.",
        "Visible 'unavailability game' – both sides avoiding looking desperate. Break out and be concrete.",
        "Profile good, content weak. Strengthen with one specific, interesting question instead of 'how are you'.",
    ],
}


# ----------------------- Next steps -----------------------
NEXT_STEPS = {
    "pl": [
        "Zaproponuj konkretne spotkanie: dzień, miejsce, godzina. Najlepiej w ciągu 48h – kawa lub spacer.",
        "Wyślij wiadomość z konkretnym terminem i lokalizacją. Nie pytaj 'co lubisz' – zaproponuj.",
        "Daj 1 konkret + 1 luźny żart. Np. 'Środa 19:00, Coffeedesk – tylko jeśli wytrzymasz mój żart na powitanie'.",
        "Przejdź na rozmowę głosową na 5 minut – sprawdzi się chemia i wyeliminuje teksterów.",
        "Skup się na jednej intrygującej myśli z jej profilu i rozwiń ją w pytanie głębsze niż smalltalk.",
        "Spotkanie w aktywności (planszówki, spacer, mała galeria) – bezpieczniej niż klasyczny dinner.",
        "Powiedz wprost, czego szukasz long-term, jeśli klika to dostaniesz konkret. Brak gier.",
        "Skróć cykl: ona odpisuje? Daj 3 wiadomości i zaproś. Im dłużej, tym mniejsza szansa.",
        "Wyślij głosówkę 15-20s zamiast tekstu – wyróżnisz się i przekażesz energię.",
        "Zaproponuj 'mały test chemii': 30 min kawy w sobotę. Bez presji długiego dinneru.",
        "Powiedz: 'Mam pomysł na sobotę – środa do potwierdzenia czy pasuje'. Konkret + zostaw bufor.",
        "Daj dwa terminy do wyboru (np. środa lub sobota). Wybór działa lepiej niż otwarte pytanie.",
        "Zapytaj o jej ulubione miejsce w mieście – i powiedz, że ją tam zabierasz.",
        "Wyrzuć ostatnie 'co u Ciebie?' i wyślij coś konkretnego, np. zdjęcie / link / rekomendację filmu.",
        "Postaw na lokalną unikalność: 'Wiesz, że na Placu Zbawiciela mają tort z wiśniami? Sobota?'",
    ],
    "en": [
        "Propose a concrete meeting: day, place, time. Ideally within 48h – coffee or a walk.",
        "Send a message with a specific time and location. Don't ask 'what do you like' – suggest.",
        "Give 1 concrete + 1 light joke. e.g. 'Wed 7pm, Coffeedesk – only if you survive my opening joke'.",
        "Move to a 5-minute voice call – tests chemistry and filters out texters.",
        "Pick one intriguing line from her profile and turn it into a deeper-than-smalltalk question.",
        "Activity date (board games, walk, small gallery) – safer than the classic dinner.",
        "Tell her plainly what you're looking for long-term. If it clicks, you'll get a real answer. No games.",
        "Shorten the cycle: she replies? Three messages, then invite. The longer it drags, the worse.",
        "Send a 15-20s voice note instead of text – stand out and convey energy.",
        "Suggest a 'short chemistry test': 30 min coffee Saturday. No pressure-heavy dinner.",
        "Say: 'I have a Saturday idea – I'll confirm Wednesday'. Concrete + leaves a buffer.",
        "Offer two slots (e.g. Wed or Sat). A choice works better than an open question.",
        "Ask about her favorite spot in the city – then take her there.",
        "Drop the next 'how are you?' and send something specific: photo, link, film recommendation.",
        "Lean into local uniqueness: 'Did you know that café on Plac Zbawiciela has cherry cake? Saturday?'",
    ],
}


# ----------------------- Positive signals -----------------------
POSITIVE_SIGNALS = {
    "pl": [
        "Zadaje pytania zwrotne – świadczy o realnym zainteresowaniu.",
        "Odpowiada w ciągu 10-30 minut – tempo jest dobre.",
        "Wymienia szczegóły z życia codziennego – buduje bliskość.",
        "Naturalne żarty po obu stronach – chemia działa.",
        "Używa Twojego imienia w wiadomościach – pozytywny sygnał personalizacji.",
        "Komplementuje, ale nie nachalnie – stabilna pewność siebie.",
        "Pisze całymi zdaniami, nie 'k', 'xD', 'spoko'.",
        "Pamięta szczegóły z poprzednich wiadomości – uważnie czyta.",
        "Wprowadza nowe tematy – inicjatywa.",
        "Zgadza się na konkretną propozycję spotkania.",
        "Pyta o Twoje pasje, nie tylko opowiada o swoich.",
        "Wysyła głosówki / zdjęcia – inwestuje energię.",
        "Wyraża emocje, nie tylko fakty – jest autentyczna.",
        "Otwiera się na osobiste tematy – zaufanie.",
        "Sugeruje dni / pory dla spotkania – realna chęć.",
        "Reaguje pozytywnie na flirt – chemia obecna.",
        "Pisze dłużej wieczorem – ma na Ciebie czas.",
        "Zauważa Twoje detale (np. cytat z bio) – uważność.",
        "Używa emoji świadomie, nie spamem – komunikatywność.",
        "Proponuje aktywności pasujące do Was obu – kompatybilność.",
    ],
    "en": [
        "Asks return questions – shows real interest.",
        "Replies in 10-30 minutes – good cadence.",
        "Shares everyday details – builds intimacy.",
        "Natural humor on both sides – chemistry works.",
        "Uses your name in messages – personalization signal.",
        "Compliments, but not in a clingy way – stable confidence.",
        "Writes full sentences, not 'k', 'lol', 'cool'.",
        "Remembers details from previous messages – attentive reader.",
        "Brings up new topics – takes initiative.",
        "Agrees to a concrete meeting proposal.",
        "Asks about your passions, not only her own.",
        "Sends voice notes / photos – invests energy.",
        "Expresses emotions, not just facts – is authentic.",
        "Opens up to personal topics – trust building.",
        "Suggests days / times for a meet – real intention.",
        "Reacts positively to light flirting – chemistry present.",
        "Writes longer at night – makes time for you.",
        "Notices your details (e.g. quote in bio) – mindful.",
        "Uses emoji deliberately, not as spam – clear communication.",
        "Suggests activities matching both of you – compatibility.",
    ],
}


# ----------------------- Negative signals -----------------------
NEGATIVE_SIGNALS = {
    "pl": [
        "Brak konkretnej propozycji daty/miejsca spotkania.",
        "Odpowiada średnio kilka godzin później – tempo spadło.",
        "Jednowyrazowe odpowiedzi: 'spoko', 'k', 'xD'.",
        "Brak pytań zwrotnych – tylko reaguje, nie buduje.",
        "Niespójne tempo – raz szybko, raz dzień ciszy.",
        "Unika tematów osobistych – bariera.",
        "Często wraca do tematów bezpiecznych: pogoda, weekend.",
        "Komplementy, ale ogólnikowe – bez personalizacji.",
        "Pomija Twoje pytania – brak uważności.",
        "Wycofuje się przy bezpośrednim flirciej.",
        "Pisze jakby na automacie – kopiuj/wklej z innych rozmów.",
        "Tylko zdjęcia, brak rozwijania kontekstu.",
        "Sygnalizuje 'pewnie się nie spotkamy' – psychologiczna ochrona.",
        "Brak emoji / wyrazu emocji – chłodny rejestr.",
        "Cytuje frazy z innych rozmów – nie jest skupiona na Tobie.",
        "Wraca po dłuższej przerwie 'hej, pamiętasz mnie?' – sygnał słabej pozycji.",
        "Mówi 'jestem zajęta' jako wymówkę bez alternatywy.",
        "Zmienia temat, gdy proponujesz spotkanie.",
        "Brak głosówek / multimediów – dystans.",
        "Tematy zbyt szybko schodzą w stronę 'co lubisz w łóżku' – manipulacja lub tylko hookup.",
    ],
    "en": [
        "No concrete date/place proposal.",
        "Replies several hours later on average – pace dropped.",
        "One-word replies: 'cool', 'k', 'lol'.",
        "No return questions – only reacts, doesn't build.",
        "Inconsistent pace – fast then a day of silence.",
        "Avoids personal topics – barrier.",
        "Often returns to safe topics: weather, weekend.",
        "Compliments, but generic – no personalization.",
        "Skips your questions – low attentiveness.",
        "Withdraws when you flirt directly.",
        "Writes on autopilot – copy/paste vibes.",
        "Only photos, no context elaboration.",
        "Signals 'we probably won't meet' – psychological hedging.",
        "No emoji / emotional expression – cold register.",
        "Quotes lines from other chats – not focused on you.",
        "Comes back after a long break with 'hey, remember me?' – weak position.",
        "Uses 'I'm busy' as an excuse without an alternative.",
        "Changes topic when you propose meeting.",
        "No voice notes / multimedia – keeps distance.",
        "Conversation rushes to 'what do you like in bed' – manipulation or hookup-only.",
    ],
}


# ----------------------- Don'ts -----------------------
DONTS = {
    "pl": [
        "Nie pytaj 'co u Ciebie?' – to konwersacyjny ślepy zaułek.",
        "Nie czekaj 6+ godzin z odpowiedzią – stracisz dynamikę.",
        "Unikaj 'może kiedyś się spotkamy' – musisz dać konkret.",
        "Nie wysyłaj zdjęć torsu, jeśli to nie jest profil dla 'hookupów'.",
        "Nie zaczynaj od 'witam' – sztywno, formalnie, do bani.",
        "Nie kopiuj/wklejaj wiadomości z innych rozmów – to czuć.",
        "Nie graj 'busy guy', jeśli faktycznie masz czas.",
        "Nie tłumacz się, dlaczego jesteś na apce – brzmi jak ekscuza.",
        "Nie pytaj o numer w pierwszej wiadomości – zbyt szybko.",
        "Nie używaj sarkazmu bez kontekstu – łatwo źle zinterpretować.",
        "Nie wracaj do tematu, którym sam się nudzisz.",
        "Nie pisz 5 wiadomości pod rząd bez odpowiedzi – wyglądasz na zdesperowanego.",
        "Nie żartuj z jej imienia / wyglądu w pierwszych wiadomościach.",
        "Nie sprzedawaj się – pozwól, by sama zobaczyła Twoje plusy.",
        "Nie pytaj 'masz chłopaka?' – niezręczne i taktyczne 0.",
        "Nie używaj emoji jako głównego nośnika emocji – pisz po ludzku.",
        "Nie umawiaj się 'na coś', jeśli sam nie wiesz na co.",
        "Nie spóźniaj się – jeśli proponujesz konkret, miej go pewnego.",
        "Nie pisz długich monologów – relacja to dialog.",
        "Nie nawiązuj do byłych w pierwszych 5 wiadomościach.",
    ],
    "en": [
        "Don't ask 'how are you?' – it's a conversational dead end.",
        "Don't wait 6+ hours to reply – you'll lose momentum.",
        "Avoid 'maybe we'll meet sometime' – be specific.",
        "Don't send torso pics unless your profile is purely for hookups.",
        "Don't start with 'Greetings' – stiff and formal.",
        "Don't copy/paste messages from other chats – it shows.",
        "Don't fake 'busy guy' if you actually have time.",
        "Don't justify why you're on the app – sounds like an excuse.",
        "Don't ask for her number in the first message – too soon.",
        "Don't sarcasm without context – easy to misread.",
        "Don't return to a topic you yourself find boring.",
        "Don't send 5 messages in a row without reply – looks desperate.",
        "Don't joke about her name / looks in the first messages.",
        "Don't sell yourself – let her see your strengths.",
        "Don't ask 'do you have a boyfriend?' – awkward, zero strategy.",
        "Don't make emoji your main emotional vehicle – write like a human.",
        "Don't agree to meet 'sometime' without knowing what for.",
        "Don't be late – if you propose a concrete plan, own it.",
        "Don't send long monologues – it's a dialog.",
        "Don't bring up your ex in the first 5 messages.",
    ],
}


# ----------------------- Profile tips -----------------------
PROFILE_TIPS = {
    "pl": [
        "Dodaj zdjęcie z aktywności (sport, podróż) – wzmocni wrażenie życia.",
        "Zamień ogólnik 'lubię muzykę' na konkret 'koncerty alt-rocka są mi najbliższe'.",
        "Pokaż zdjęcie ze znajomymi – sygnał społecznego dowodu.",
        "Pierwsze zdjęcie: tylko Ty, twarz wyraźnie widoczna, naturalne światło.",
        "Bio na 2-3 linijki, jedno z nich powinno być żartem.",
        "Unikaj selfie w łazience – obniża postrzeganą jakość.",
        "Dodaj zdjęcie z pasji (sport/hobby) – buduje narrację.",
        "Bio – jedno zdanie o tym, czego szukasz long-term.",
        "Pokaż uśmiech na co najmniej 1 zdjęciu – działa lepiej niż 'cool look'.",
        "Zdjęcia z psem / kotem zwiększają match-rate o 30%.",
        "Wymień konkretną pasję: 'wspinam się ze 12 lat', nie 'lubię sport'.",
        "Jedno zdjęcie 'gotowy do wyjścia' (marynarka, sweter) – sygnał stylu.",
        "Nie więcej niż 6 zdjęć – jakość ponad ilość.",
        "Bio: dodaj pytanie do potencjalnego matcha – ułatwi start rozmowy.",
        "Dodaj cytat z książki / piosenki, którą faktycznie lubisz.",
        "Nie nadużywaj filtrów – autentyczność wygrywa.",
        "Jedno zdjęcie z dzieciństwa? Niespodziewane, dobrze działa.",
        "Twoja praca: nie nazwa stanowiska, lecz co robisz w rzeczywistości.",
        "Pokaż jedną podróż – konkretne miejsce, nie 'kocham podróże'.",
        "Bio: zamknij pozytywnie, nie listą wymagań.",
    ],
    "en": [
        "Add a photo from an activity (sport, travel) – signals real life.",
        "Replace 'I like music' with 'alt-rock concerts are my thing'.",
        "Show a photo with friends – social proof.",
        "First photo: just you, face clearly visible, natural light.",
        "Bio in 2-3 lines, one of them should be a joke.",
        "Avoid bathroom selfies – lowers perceived quality.",
        "Add a photo from a hobby/sport – builds narrative.",
        "Bio – one sentence about what you're looking for long-term.",
        "Smile in at least one photo – outperforms the 'cool look'.",
        "Photos with a dog / cat boost match rate by ~30%.",
        "Name a specific passion: 'climbing for 12 years', not 'I like sport'.",
        "One 'ready to go out' photo (jacket, sweater) – style signal.",
        "No more than 6 photos – quality over quantity.",
        "Bio: add a question for your potential match – kickstarts conversation.",
        "Include a quote from a book / song you actually love.",
        "Don't overuse filters – authenticity wins.",
        "One childhood photo? Unexpected and works.",
        "Your job: not the title, but what you actually do day-to-day.",
        "Show one trip – a specific place, not 'I love traveling'.",
        "End your bio positively, not with a list of demands.",
    ],
}


# ----------------------- Tags -----------------------
TAGS = {
    "pl": [
        "pierwsza randka", "chemia", "inicjatywa", "tempo", "ghosting risk",
        "smalltalk", "głębia", "flirt", "long-term", "hookup-only",
        "profil mocny", "profil słaby", "kompatybilność", "energia", "humor",
    ],
    "en": [
        "first date", "chemistry", "initiative", "pace", "ghosting risk",
        "smalltalk", "depth", "flirt", "long-term", "hookup-only",
        "strong profile", "weak profile", "compatibility", "energy", "humor",
    ],
}


# ----------------------- Big lists helpers -----------------------
def _rng(seed: Optional[str]) -> random.Random:
    return random.Random(seed) if seed else random.Random()


def _sample(items: List[str], n: int, rng: random.Random) -> List[str]:
    n = max(0, min(n, len(items)))
    return rng.sample(items, n)


# ----------------------- Public API -----------------------
def language_or_default(lang: Optional[str]) -> str:
    return "en" if (lang or "").lower().startswith("en") else "pl"


def build_messages(language: str, seed: Optional[str] = None, hook: str = "") -> Dict[str, str]:
    """Returns message_suggestions dict {safe, casual, flirty, specific}."""
    lang = language_or_default(language)
    rng = _rng(seed)
    out: Dict[str, str] = {}
    for tone in ("safe", "casual", "flirty", "specific"):
        choice = rng.choice(MESSAGES[lang][tone])
        if "{hook}" in choice:
            choice = choice.replace("{hook}", hook or ("podróżach" if lang == "pl" else "travel"))
        out[tone] = choice
    return out


def pick_messages_pool(language: str, tone: str, count: int = 5, seed: Optional[str] = None) -> List[str]:
    """Return ``count`` random messages of a given tone for variety widgets."""
    lang = language_or_default(language)
    rng = _rng(seed)
    pool = MESSAGES[lang].get(tone, [])
    return _sample(pool, count, rng)


def build_signals(language: str, kind: str, count: int = 4, seed: Optional[str] = None) -> List[str]:
    """kind = 'positive' | 'negative'"""
    lang = language_or_default(language)
    rng = _rng(seed)
    src = POSITIVE_SIGNALS if kind == "positive" else NEGATIVE_SIGNALS
    return _sample(src[lang], count, rng)


def build_donts(language: str, count: int = 4, seed: Optional[str] = None) -> List[str]:
    lang = language_or_default(language)
    return _sample(DONTS[lang], count, _rng(seed))


def build_profile_tips(language: str, count: int = 4, seed: Optional[str] = None) -> List[str]:
    lang = language_or_default(language)
    return _sample(PROFILE_TIPS[lang], count, _rng(seed))


def build_diagnosis(language: str, seed: Optional[str] = None) -> str:
    lang = language_or_default(language)
    return _rng(seed).choice(DIAGNOSES[lang])


def build_next_step(language: str, seed: Optional[str] = None) -> str:
    lang = language_or_default(language)
    return _rng(seed).choice(NEXT_STEPS[lang])


def build_tags(language: str, count: int = 3, seed: Optional[str] = None) -> List[str]:
    lang = language_or_default(language)
    return _sample(TAGS[lang], count, _rng(seed))


# ----------------------- Synthetic full report (fallback) -----------------------
def build_fallback_report(
    mode: str,
    contact_name: str,
    text: str,
    language: str,
    no_pressure: bool = False,
    more_flirty: bool = False,
    seed: Optional[str] = None,
) -> Dict:
    """Produces a full, plausible report when AI is unavailable. Deterministic with seed."""
    lang = language_or_default(language)
    rng = _rng(seed or text[:60])

    # Scores: bias by length of conversation text (proxy for richness)
    base = 55 + min(35, len(text) // 80)
    def score(s: int = 0, jitter: int = 18) -> int:
        return max(0, min(100, base + s + rng.randint(-jitter, jitter)))

    scores = {
        "response_chance": score(8),
        "interest": score(2),
        "meeting_chance": score(-4),
        "chemistry": score(4),
        "ghosting_risk": max(5, min(85, 100 - base + rng.randint(-15, 15))),
        "profile_strength": score(0),
        "photo_quality": score(2),
        "bio_quality": score(-2),
    }

    title_pl = "Iskra jest, ale brakuje konkretu"
    title_en = "There's a spark – needs a concrete move"
    summary_pl = "Rozmowa pokazuje wzajemne zainteresowanie. Brakuje jednak kroku w stronę spotkania – tempo zaczyna spadać."
    summary_en = "Conversation shows mutual interest. What's missing is a step toward meeting – the pace is starting to drop."

    return {
        "title": title_pl if lang == "pl" else title_en,
        "summary": summary_pl if lang == "pl" else summary_en,
        "scores": scores,
        "positive_signals": build_signals(lang, "positive", count=4, seed=seed),
        "negative_signals": build_signals(lang, "negative", count=3, seed=seed),
        "diagnosis": build_diagnosis(lang, seed=seed),
        "next_step": build_next_step(lang, seed=seed),
        "message_suggestions": build_messages(lang, seed=seed),
        "donts": build_donts(lang, count=4, seed=seed),
        "profile_tips": build_profile_tips(lang, count=4, seed=seed),
    }


def enrich_report_with_pools(report: Dict, language: str, seed: Optional[str] = None) -> Dict:
    """Adds 'message_pools' (alternative variants) and 'tip_pool' so the UI can
    surface more options without re-calling the LLM. Non-destructive merge."""
    lang = language_or_default(language)
    rng = _rng(seed)
    out = dict(report)
    out.setdefault("message_pools", {})
    for tone in ("safe", "casual", "flirty", "specific"):
        pool = _sample(MESSAGES[lang][tone], 5, rng)
        # Ensure the chosen primary is in the pool
        primary = (report.get("message_suggestions") or {}).get(tone)
        if primary and primary not in pool:
            pool = [primary] + pool[:-1]
        out["message_pools"][tone] = pool
    out.setdefault("tip_pool", _sample(PROFILE_TIPS[lang], 8, rng))
    out.setdefault("dont_pool", _sample(DONTS[lang], 6, rng))
    return out
