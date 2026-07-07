#!/usr/bin/env python3
"""
Darmowy generator indeksu transkryptów "Taby vs Spacje" dla Claude Project.
Zero API, zero kosztów — wszystko liczone lokalnie.

Co robi:
1. Czyta wszystkie pliki .txt z folderu z transkryptami
2. Dla każdego odcinka wyciąga słowa kluczowe metodą TF-IDF
   (słowa charakterystyczne dla TEGO odcinka na tle pozostałych)
   + zajawkę z początku transkryptu
3. Zapisuje index.md z linkami do raw plików na GitHubie

Użycie:
    python3 generate_index.py

Wymaga tylko Pythona 3 (standardowa biblioteka, zero pip install).
"""

import math
import re
from collections import Counter
from pathlib import Path
from urllib.parse import quote

# ── KONFIGURACJA ─────────────────────────────────────────────
TRANSCRIPTS_DIR = Path.home() / "Downloads" / "TVS" / "transcripts"
GITHUB_USER = "TWOJ_LOGIN"                     # <-- zmień
GITHUB_REPO = "taby-vs-spacje-transcripts"
GITHUB_BRANCH = "main"
TRANSCRIPTS_SUBDIR = "transcripts"             # podfolder w repo
OUTPUT_FILE = TRANSCRIPTS_DIR.parent / "index.md"
KEYWORDS_PER_EPISODE = 25
TEASER_CHARS = 400
# ─────────────────────────────────────────────────────────────

STOPWORDS = set("""
a aby ale albo ani az bardzo bez bo byc byl byla było były bym byś ciebie co
cos coś czy dla do gdy gdzie go i ich ile im inne ja jak jakie jako je jego
jej jest jestem jeszcze jesli jeśli juz już kiedy kto ktora która ktore które
który którzy lub ma mam mamy mi mnie moze może mozna można my na nad nam nas
nasz nawet nie niz niż no o od ok około on ona one oni oraz po pod ponad
poniewaz ponieważ przed przez przy sa są se sie się sobie tak takie taki tam
te tego tej ten teraz tez też to tu ty tych tylko tym u w we wiec więc wszystko
wy z za ze że żeby jakis jakiś ktoś ta tę tą byłem byłeś było mieć mial miał
miała bardzo bedzie będzie beda będą trochę troche wlasnie właśnie chyba
generalnie ogóle ogole dobra dobrze okej okay yhm mhm aha ee eee yy yyy hm
no więc czyli prawda znaczy powiedzmy wiadomo kurcze kurczę sensie temat
tematu takich takiego takiej jakby jakoś jakos gdzieś gdzies kiedyś kiedys
coś takiego rzeczy rzecz osoba osoby ludzi ludzie czas czasu momencie moment
przykład przyklad przykładu drugiej drugi druga pierwszy pierwsza pierwsze
the a an and or but if of to in on for with as at by is are was were be been
this that these those it its from not you your we our they their i he she
have has had do does did can could will would should just so what which who
when where how all any some more most other than then them there here out up
about into over after very really actually maybe kind sort like know think
going want get got make made say said one two also because right okay yeah
yes no dont don't im i'm its it's thats that's youre you're
""".split())

TOKEN_RE = re.compile(r"[a-ząćęłńóśźż][a-ząćęłńóśźż0-9\-\.\+#]{1,}", re.IGNORECASE)


def tokenize(text: str):
    return [
        t.lower().strip(".-")
        for t in TOKEN_RE.findall(text)
        if t.lower() not in STOPWORDS and len(t) >= 2
    ]


def episode_sort_key(name: str):
    m = re.search(r"(\d+)", name)
    return (0, int(m.group(1))) if m else (1, name)


def raw_url(filename: str) -> str:
    return (
        f"https://raw.githubusercontent.com/{GITHUB_USER}/{GITHUB_REPO}"
        f"/{GITHUB_BRANCH}/{TRANSCRIPTS_SUBDIR}/{quote(filename)}"
    )


def title_from_filename(name: str) -> str:
    t = Path(name).stem
    t = re.sub(r"[_\-]+", " ", t).strip()
    return t


def teaser(text: str) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    cut = clean[:TEASER_CHARS]
    # utnij na ostatniej kropce/spacji, żeby nie urywać w pół słowa
    for sep in (". ", " "):
        idx = cut.rfind(sep)
        if idx > TEASER_CHARS * 0.6:
            return cut[: idx + 1].strip()
    return cut


def main():
    if GITHUB_USER == "TWOJ_LOGIN":
        raise SystemExit("Ustaw GITHUB_USER w konfiguracji na górze pliku.")

    files = sorted(TRANSCRIPTS_DIR.glob("*.txt"), key=lambda p: episode_sort_key(p.name))
    if not files:
        raise SystemExit(f"Brak plików .txt w {TRANSCRIPTS_DIR}")

    print(f"Odcinków: {len(files)} — liczę TF-IDF...")

    texts = {p.name: p.read_text(encoding="utf-8", errors="replace") for p in files}
    tokens = {name: tokenize(txt) for name, txt in texts.items()}

    # document frequency
    df = Counter()
    for toks in tokens.values():
        df.update(set(toks))
    n_docs = len(files)

    keywords = {}
    for name, toks in tokens.items():
        tf = Counter(toks)
        scored = {
            w: c * math.log(n_docs / (1 + df[w]))
            for w, c in tf.items()
            if c >= 3  # ignoruj słowa, które padły raz czy dwa (szum Whispera)
        }
        top = sorted(scored, key=scored.get, reverse=True)[:KEYWORDS_PER_EPISODE]
        keywords[name] = top

    lines = [
        "# Indeks transkryptów — Taby vs Spacje",
        "",
        f"Liczba odcinków: {n_docs}",
        "",
        "Każdy wpis: tytuł, słowa kluczowe (najbardziej charakterystyczne dla odcinka),",
        "zajawka z początku odcinka oraz link do pełnego transkryptu (raw .txt).",
        "",
        "---",
        "",
    ]
    for p in files:
        lines += [
            f"## {title_from_filename(p.name)}",
            f"- Plik: `{p.name}`",
            f"- Transkrypt: {raw_url(p.name)}",
            f"- Słowa kluczowe: {', '.join(keywords[p.name])}",
            f"- Początek odcinka: {teaser(texts[p.name])}",
            "",
        ]

    OUTPUT_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"✅ Indeks zapisany: {OUTPUT_FILE}")
    print("Wgraj index.md do Claude Project (podmień stary przy aktualizacji).")


if __name__ == "__main__":
    main()
