"""SHISAKU source catalog. No network requests. Indexes are ephemeral."""
import json
import re
import sqlite3
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

HOME = Path(__file__).resolve().parents[1] / 'references' / 'reviewers'
NAMES = {
    'spinoza': ('Spinoza', 'スピノザ'), 'descartes': ('Descartes', 'デカルト'),
    'kukai': ('Kūkai', '空海'), 'sato': ('Masahiko Sato', '佐藤雅彦'),
    'nietzsche': ('Nietzsche', 'ニーチェ'), 'aristotle': ('Aristotle', 'アリストテレス'),
    'kant': ('Kant', 'カント'), 'socrates': ('Socrates', 'ソクラテス'),
    'heidegger': ('Heidegger', 'ハイデガー'), 'wittgenstein': ('Wittgenstein', 'ヴィトゲンシュタイン'),
    'foucault': ('Foucault', 'フーコー'), 'laozi': ('Laozi', '老子'),
    'dewey': ('Dewey', 'デューイ'), 'merleau-ponty': ('Merleau-Ponty', 'メルロ＝ポンティ'),
}
CORE = ('spinoza','descartes','kukai','sato','nietzsche','aristotle','kant','socrates',
        'heidegger','wittgenstein','foucault','laozi','dewey','merleau-ponty')
SLUG = re.compile(r'[a-z0-9][a-z0-9_-]{0,70}')


def require(ok, why):
    if not ok:
        raise ValueError(why)


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def dump(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)


def roster():
    return [p.name for p in sorted(HOME.iterdir()) if p.is_dir() and SLUG.fullmatch(p.name)]


def rows(who, part):
    require(who in roster(), f'Unknown reviewer {who}')
    require(part in ('rubric', 'sources', 'concepts', 'evals'), 'Unknown asset')
    return load(HOME / who / (part + '.json'))


def sources(who):
    return {p['id']: p for p in rows(who, 'sources')}


def validate(who, minimum=50):
    for f in ('profile.md', 'methodology.md', 'challenges.md'):
        require((HOME / who / f).read_text(encoding='utf-8').strip(), f'{who}/{f}: empty')
    src = sources(who)
    require(len(src) == len(rows(who, 'sources')) >= 3, f'{who} duplicate or missing sources')
    for key, s in src.items():
        require(SLUG.fullmatch(key) and s['kind'] in ('A','B','C'), f'{who} source {key}')
        url = urlsplit(s['url'])
        require(url.scheme in ('http', 'https') and url.netloc and not url.username,
                f'{who} invalid URL at {key}')
        require(all(str(s[t]).strip() for t in ('note','locator','work','edition')), f'{who} {key}')
    for part, fields in [('concepts', ('term','meaning')), ('rubric', ('criterion','test')),
                         ('evals', ('prompt','expected','id','type'))]:
        items = rows(who, part)
        require(len(items) >= 3, f'{who} empty {part}')
        for i, item in enumerate(items):
            require(item['source'] in src and all(item[k].strip() for k in fields),
                    f'{who}/{part} #{i} broken reference or empty content')
    concepts = rows(who,'concepts')
    terms = {x['term'] for x in concepts}
    require(len(terms)==len(concepts),f'{who} duplicate term')
    for concept in concepts:
        require(isinstance(concept['aliases'],list) and isinstance(concept['related'],list)
                and set(concept['related'])<=terms,f'{who} broken concept link')
    rubric = rows(who, 'rubric')
    require(all(type(x['max']) is int and x['max']>0 for x in rubric)
            and sum(x['max'] for x in rubric)==100, f'{who} rubric weights')
    tests = rows(who, 'evals')
    require(len(tests) >= minimum, f'{who} insufficient evaluation cases')
    for key in ('id','prompt'):
        require(len({x[key].strip() for x in tests})==len(tests), f'{who} duplicate {key}')
    require({'source','misattribution','application','consistency','boundary'} <= {x['type'] for x in tests},
            f'{who} missing test category')
    return len(tests)


def norm(s):
    return unicodedata.normalize('NFKC', s).casefold()


def search(query, who=None, texts=None, limit=8):
    """Search source notes + concepts; optional UTF-8 local transcription split by paragraph."""
    terms = re.findall(r'\w+', norm(query))
    require(terms and len(terms)<=20 and len(query)<=500, 'Enter 1–20 search terms')
    db = sqlite3.connect(':memory:')
    try:
        try:
            db.execute('CREATE VIRTUAL TABLE docs USING fts5(body, tokenize="unicode61 remove_diacritics 2")')
            fts = True
        except sqlite3.OperationalError:
            db.execute('CREATE TABLE docs(body TEXT)')
            fts = False
        docs = {}
        for person in ([who] if who else roster()):
            concepts = rows(person,'concepts')
            for sid, s in sources(person).items():
                require(SLUG.fullmatch(sid), 'Invalid source key')
                labels = [json.dumps(x, ensure_ascii=False) for x in concepts if x['source']==sid]
                chunks = [('index', ' '.join([person, *NAMES.get(person,()), s['work'],
                                              s['locator'],s['note'],*labels]))]
                if texts:
                    base = Path(texts).resolve()
                    p = (base / person / (sid+'.txt')).resolve()
                    require(base in p.parents, 'Outside text directory')
                    if p.is_file():
                        chunks.extend((f'local:{i}', paragraph)
                                      for i, paragraph in enumerate(p.read_text(encoding='utf-8').splitlines(),1)
                                      if paragraph.strip())
                for kind, body in chunks:
                    row = db.execute('INSERT INTO docs(body) VALUES(?)', (norm(body),)).lastrowid
                    docs[row] = (person,kind,s,body)
        ids = []
        if fts:
            match = ' AND '.join('"'+t+'"' for t in terms)
            ids = [x[0] for x in db.execute('SELECT rowid FROM docs WHERE docs MATCH ? ORDER BY rank', (match,))]
        # Substring fallback also handles Japanese writing without whitespace.
        ids += [x[0] for x in db.execute('SELECT rowid FROM docs WHERE '+
                 ' AND '.join('instr(body,?)>0' for _ in terms), terms)]
        matches = []
        for idx in list(dict.fromkeys(ids))[:limit]:
            person,kind,s,body = docs[idx]
            at = max(0, norm(body).find(terms[0])-65)
            matches.append(dict(reviewer=person, origin=kind, source=s, context=body[at:at+210]))
        return matches
    finally:
        db.close()
