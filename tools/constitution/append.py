"""Adds the Universal Declaration of Human Rights (1948) to international/universal-declaration-of-human-rights/, as
a reference text: Article 13(2) of the Constitution requires its fundamental rights and freedoms to be interpreted
in a manner conforming to the principles of the Universal Declaration of Human Rights, the International Covenants
on Human Rights and international instruments adopted by Ethiopia.

Run from the repository root with standard-library Python 3.9 or later:

    python tools/constitution/append.py --part amharic --src DIR [--check|--commit]
                                       # the Amharic Constitution text, constitution/am/ (see amharic.py)

    python tools/constitution/append.py --src DIR            # write the folder
    python tools/constitution/append.py --src DIR --check    # compare the folder in HEAD with the rebuilt text
    python tools/constitution/append.py --src DIR --commit   # write, then commit the folder and this file

What it does:

1. Source. The English text on the United Nations website (PAGE_URL), saved as DIR/udhr.html if absent and checked
   against PAGE_SHA256.
2. Text. The page's <h2> headings "Preamble" and "Article 1" to "Article 30" open the parts; every <p> and <li>
   under them up to the next <h2> (or the end of the text block, </div>) is one paragraph (an item of a numbered list keeps its number, "1. ..."). Markup
   is removed and non-breaking spaces become spaces.
3. Files: preamble.md and art-NNN.md ("# Article N" then the paragraphs, as the repository's constitution/ files),
   and README.md. The build stops unless it finds 30 articles in order.
4. --commit: author the General Assembly, with an address that cannot exist; the Declaration was adopted on
   1948-12-10 (resolution 217 A (III)), before 1970, so the commit is dated 1970-01-01 noon (+03:00) and the true
   date is in the In-force trailer; committer Lexifina, dated now (never before HEAD's committer date).
"""
import argparse
import hashlib
import html
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

PAGE_URL = 'https://www.un.org/en/about-us/universal-declaration-of-human-rights'
PAGE_SHA256 = '9ded679004a251b25851a6f7c86acd7756fbc0ca02d831b26ea774739cc9bc97'
OUT = Path('international/universal-declaration-of-human-rights')
README = """# Universal Declaration of Human Rights, 1948

Reference text named by the Constitution: under Article 13(2), the fundamental rights and freedoms of Chapter Three
are to be interpreted in a manner conforming to the principles of the Universal Declaration of Human Rights, the
International Covenants on Human Rights and international instruments adopted by Ethiopia.

- Adopted and proclaimed by the United Nations General Assembly in resolution 217 A (III) at Paris on
  10 December 1948.
- Text: English, from the United Nations website, <{url}> (sha256 `{sha}`), retrieved 2026-12-10.
- Files: `preamble.md` and `art-NNN.md` (Articles 1 to 30).

Rebuilt by `tools/constitution/append.py`.
"""


def clean(fragment):
    t = html.unescape(re.sub(r'<[^>]+>', '', fragment)).replace('\xa0', ' ')
    return re.sub(r'\s+', ' ', t).strip()


def build(src):
    page = Path(src) / 'udhr.html'
    if not page.exists():
        req = urllib.request.Request(PAGE_URL, headers={'User-Agent': 'Mozilla/5.0'})
        page.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    raw = page.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PAGE_SHA256:
        sys.exit('unexpected source file: sha256 ' + hashlib.sha256(raw).hexdigest())
    text = raw.decode('utf-8')
    parts = re.split(r'(<h2[^>]*>.*?</h2>)', text, flags=re.S)
    files, expected = {}, 1
    for i in range(1, len(parts) - 1, 2):
        head = clean(parts[i])
        if head == 'Preamble':
            name, title = 'preamble.md', '# Preamble'
        elif re.fullmatch(r'Article \d+', head):
            n = int(head.split()[1])
            if n != expected:
                sys.exit('article %d found where %d expected' % (n, expected))
            expected += 1
            name, title = 'art-%03d.md' % n, '# ' + head
        else:
            continue
        body = parts[i + 1].split('</div>')[0]  # the text block ends at its </div>; the sidebar follows
        paras = []
        for m in re.finditer(r'<(ol|ul)\b[^>]*>(.*?)</\1>|<p\b[^>]*>(.*?)</p>', body, re.S):
            if m.group(1):
                items = [clean(li) for li in re.findall(r'<li\b[^>]*>(.*?)</li>', m.group(2), re.S)]
                paras += [('%d. %s' % (k, it)) if m.group(1) == 'ol' else it
                          for k, it in enumerate(items, 1) if it]
            elif clean(m.group(3)):
                paras.append(clean(m.group(3)))
        if not paras:
            sys.exit('empty part: ' + head)
        files[name] = '\n'.join([title] + paras) + '\n'
    if expected != 31 or 'preamble.md' not in files:
        sys.exit('expected the preamble and 30 articles')
    files['README.md'] = README.format(url=PAGE_URL, sha=PAGE_SHA256)
    return files


def main():
    if sys.argv[1:3] == ['--part', 'amharic']:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import amharic
        return amharic.main(sys.argv[3:])
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--commit', action='store_true')
    args = ap.parse_args()
    files = build(args.src)
    if args.check:
        ok = sum(subprocess.run(['git', 'show', 'HEAD:%s/%s' % (OUT.as_posix(), name)],
                                capture_output=True).stdout.decode('utf-8') == text for name, text in files.items())
        print('%d/%d files match HEAD' % (ok, len(files)))
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_bytes(text.encode('utf-8'))
    print(len(files), 'files written')
    if args.commit:
        head = int(subprocess.run(['git', 'log', '-1', '--format=%ct'], capture_output=True, text=True).stdout)
        env = dict(os.environ, GIT_AUTHOR_NAME='United Nations General Assembly',
                   GIT_AUTHOR_EMAIL='udhr-1948@un.invalid', GIT_AUTHOR_DATE='1970-01-01T12:00:00+03:00',
                   GIT_COMMITTER_DATE='@%d +0000' % max(int(time.time()), head + 1))
        subprocess.run(['git', 'add', '--sparse', '--', OUT.as_posix(), 'tools/constitution/append.py'], check=True)
        msg = ('Universal Declaration of Human Rights, adopted 1948-12-10: reference text named by the Constitution '
               '(Article 13(2))\n\nEnglish text from the United Nations website. Adopted before 1970, so dated '
               '1970-01-01; the true date is in the In-force trailer.\n\n'
               'In-force: 1948-12-10\nSource: %s\nKind: reference\n') % PAGE_URL
        subprocess.run(['git', '-c', 'user.name=Lexifina', '-c', 'user.email=ethiopia-law@lexifina.com',
                        'commit', '-q', '-m', msg], check=True, env=env)


if __name__ == '__main__':
    main()
