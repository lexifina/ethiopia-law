"""Amharic text of the Constitution (Proclamation No. 1/1995), the version with final legal authority (Article 106),
in constitution/am/.

Run from the repository root with standard-library Python 3.9 or later:

    python tools/constitution/amharic.py --src DIR            # write constitution/am/
    python tools/constitution/amharic.py --src DIR --check    # compare constitution/am/ in HEAD with the rebuilt text
    python tools/constitution/amharic.py --src DIR --commit   # write, then commit the folder and this file

(also reachable as `python tools/constitution/append.py --part amharic ...`)

Sources (DIR, fetched if absent, checked against their sha256):
- GAZETTE: Federal Negarit Gazeta, 1st Year No. 1, 21 August 1995 (Proclamation No. 1/1995), the official
  bilingual print, Amharic in the left column. This is the authority for every word below.
- WIKITEXT: a public Amharic transcription (Wikisource revision 1372911), used only as a typed starting point
  for word division and paragraph structure.

How the text was settled: the Amharic column of every gazette page (pp. 2-38) was read twice by Tesseract
(model amh; 4x scale, page segmentation 4, and 3x scale, segmentation 6). The transcription was compared letter by
letter with both readings; every place where neither reading supported the transcription was read on the page
image and corrected to the gazette, giving CORRECTIONS below (('*', old, new) applies throughout; (n, old, new)
once in article n, 'T:' in its title, 'A:' every occurrence in it; article 0 is the preamble). After the
corrections both readings support every letter. Numbers are written in Ethiopic numerals, as printed; numbers in
the running text were checked against the gazette's English column (Article 74(9) reads "፪ እና ፯" in the Amharic
column, "2 and 3" in the English) and the page images. The gazette prints the chapter and part headings, which
are left out here as in the English files of constitution/.

Files: preamble.md and art-001.md to art-106.md, "# አንቀጽ <number>: <title>" then one paragraph per line, as the
English files of constitution/; README.md. The OCR step needs Tesseract and a PDF rasteriser and is not repeated
here.
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

GAZETTE_URL = 'https://humanrts.umn.edu/research/Proclamation%20no.1-1995.pdf'
GAZETTE_SHA256 = '2efe9c48cea3359e2718757f4470822fe1a2f19e912495d6bec9871fd5a3dbf9'
WIKITEXT_URL = 'https://wikisource.org/w/index.php?oldid=1372911&action=raw'
WIKITEXT_SHA256 = '47d1ce4609b336e129ef0e6b269ffbecd885007642679943ba02eff116abf0d2'
OUT = Path('constitution/am')
README = """# የኢትዮጵያ ፌዴራላዊ ዴሞክራሲያዊ ሪፐብሊክ ሕገ መንግሥት (Amharic)

Constitution of the Federal Democratic Republic of Ethiopia, Proclamation No. 1/1995, in Amharic: under Article 106
the Amharic version has final legal authority. The English text is in `constitution/`.

- Text: Federal Negarit Gazeta, 1st Year No. 1, 21 August 1995, Amharic column, pages 2-38 (scan <{gurl}>,
  sha256 `{gsha}`), retrieved 2026-12-10. In force from 21 August 1995; no amendment had been published in the
  Negarit Gazeta when it was retrieved.
- Settled word by word against two independent OCR readings of the gazette page images; see
  `tools/constitution/amharic.py`.
- Files: `preamble.md` (መግቢያ) and `art-001.md` to `art-106.md`. Article and sub-article numbers are in Ethiopic
  numerals, as printed; chapter and part headings are not repeated.

Rebuilt by `tools/constitution/amharic.py`.
"""
NUMS, TENS = '፩፪፫፬፭፮፯፰፱', '፲፳፴፵፶፷፸፹፺'

CORRECTIONS = [
    ('*', 'ማኀበ', 'ማኅበ'),
    ('*', 'መሠረ', 'መሰረ'),
    ('*', 'መመሥረ', 'መመስረ'),
    ('*', 'መሰዋዕ', 'መስዋዕ'),
    ('*', 'ስንደቅ', 'ሰንደቅ'),
    (0, 'ኀዳር 29 ቀን 1987', 'ኅዳር ፳፱ ቀን ፲፱፻፹፯'),
    (1, 'ዲሞክራሲያዊ ሪፐብሊክ', 'ዴሞክራሲያዊ ሪፐብሊክ'),
    (9, 'ያጸደቃቻቸው', 'ያጸደቀቻቸው'),
    (14, 'የማይገሰሰ', 'የማይገሰስ'),
    (19, 'በማሰረጃነት', 'በማስረጃነት'),
    (21, 'T:ያለና', 'ያሉና'),
    (21, 'ስር ያለና', 'ስር ያሉና'),
    (24, 'በሰብዓዊነት እውቅና', 'በሰብዓዊነቱ እውቅና'),
    (25, 'ዋሰትና', 'ዋስትና'),
    (27, 'የማያስችሏቸው', 'የሚያስችሏቸው'),
    (28, 'ርዕስብሔሩ', 'ርዕሰ ብሔሩ'),
    (28, 'ፅኑ', 'ጽኑ'),
    ('*', 'ኘሬስ', 'ፕሬስ'),
    (29, 'በማያስችለው', 'በሚያስችለው'),
    ('*', 'ኢትዮጰያ', 'ኢትዮጵያ'),
    (33, 'በሚደነግግ', 'በሚደነገግ'),
    (34, 'ይደነግጋሉ', 'ይደነገጋሉ'),
    ('*', 'ኀብረተሰብ', 'ኅብረተሰብ'),
    ('*', 'ኘሮጀክ', 'ፕሮጀክ'),
    (36, 'እንዲሠሩ', 'እንዲሠራ'),
    (36, 'ውስጥ የሚገኙ', 'ወስጥ የሚገኙ'),
    (36, 'የሚወለዱ', 'የተወለዱ'),
    (38, 'ነፃና ዲሞክራሲያዊ', 'ነፃና ዴሞክራሲያዊ'),
    (39, 'በሕዝብ ውሳኔው', 'በሕዝበ ውሳኔው'),
    (39, 'የፌዴራል መንግሥት መ', 'የፌዴራሉ መንግሥት መ'),
    (39, 'ማኀብረሰብ', 'ማኅበረሰብ'),
    ('*', 'ኘሮግራ', 'ፕሮግራ'),
    (40, 'ለመወሰድ', 'ለመውሰድ'),
    (41, 'የመስማራትና', 'የመሰማራትና'),
    (41, 'በሚያካሄደው', 'በሚያካሂደው'),
    (43, 'አንቅስቃሴ', 'እንቅስቃሴ'),
    (47, 'ለክልል ምክር ቤት ሲ', 'ለክልሉ ምክር ቤት ሲ'),
    (47, 'የክልል ምክር ቤት ሥ', 'የክልሉ ምክር ቤት ሥ'),
    ('*', 'ዴሞክሪሲያዊ', 'ዴሞክራሲያዊ'),
    (48, 'በማድረግ ይወሰናል', 'በማድረግ ይወስናል'),
    (49, 'የፌዴራሉ መንግሥት ርዕሰ', 'የፌዴራሉ መንግስት ርዕሰ'),
    (49, 'ለፌዴራል መንግሥት', 'ለፌዴራሉ መንግሥት'),
    (49, 'የሚያስተሳሰሩ', 'የሚያስተሳስሩ'),
    (50, 'የፌዴራል መንግሥትና ክልሎች', 'የፌዴራሉ መንግሥትና ክልሎች'),
    (50, 'አወጪነት', 'አውጪነት'),
    (50, 'በክልል ሥልጣን', 'በክልሉ ሥልጣን'),
    (50, 'ጉዳዩች', 'ጉዳዮች'),
    (50, 'መስተዳድር የክልል ከፍተኛ', 'መስተዳድር የክልሉ ከፍተኛ'),
    (51, 'ሰለሚበደሩበት', 'ስለሚበደሩበት'),
    (51, 'የሚያሰተሳስሩ', 'የሚያስተሳስሩ'),
    (51, 'ሃይቆችን', 'ሀይቆችን'),
    (51, 'አጠቃቀም ይወሰናል', 'አጠቃቀም ይወስናል'),
    (51, 'ጥገኝነት ይወሰናል', 'ጥገኝነት ይወስናል'),
    (51, 'ሰለመያዝ', 'ስለመያዝ'),
    (52, 'ያሰፈጽማል', 'ያስፈጽማል'),
    (54, 'ይደነጋጋሉ', 'ይደነገጋል'),
    (54, 'አይከሰሰም', 'አይከሰስም'),
    (54, 'አይወስድበትም', 'አይወሰድበትም'),
    (55, 'ሃይቆች', 'ሀይቆች'),
    (55, 'ረገድ የሚታዩ መሰረታዊ', 'ረገድ የሚታዩ መሠረታዊ'),
    (55, 'ምክር ቤት ይወያያል', 'ምክር ቤቱ ይወያያል'),
    (57, 'የተሰማማበት', 'የተስማማበት'),
    ('*', 'ኘሬዚዳ', 'ፕሬዚዳ'),
    (58, 'እሰከ', 'እስከ'),
    ('*', 'አሰፈጻሚ', 'አስፈጻሚ'),
    (59, 'ሂደት', 'ሒደት'),
    ('*', 'ድርጀቶ', 'ድርጅቶ'),
    (60, 'ውስጥ አዲስ የሕዝብ', 'ውስጥ አዲሱ የሕዝብ'),
    ('*', 'ተወካዩች', 'ተወካዮች'),
    (61, 'የሚወክሉበት', 'የሚወከሉበት'),
    (62, 'ያደረጋል', 'ያደርጋል'),
    (62, 'ቀመር ይወሰናል', 'ቀመር ይወስናል'),
    (62, 'ሕገ መንግስታዊ', 'ሕገ መንግሥታዊ'),
    ('*', 'አሰተዳደር', 'አስተዳደር'),
    ('*', 'ዲስኘሊን', 'ዲስፕሊን'),
    (69, 'ዲሞክራሲያዊ ሪፐብሊክ ርዕስ ብሔር', 'ዴሞክራሲያዊ ሪፐብሊክ ርዕሰ ብሔር'),
    (70, 'በዚሀ', 'በዚህ'),
    (70, 'ፌዴራላዊ ዲሞክራሲያዊ', 'ፌዴራላዊ ዴሞክራሲያዊ'),
    (74, 'ርዕስ መስተዳድር', 'ርዕሰ መስተዳድር'),
    (74, 'ለሕዘብ', 'ለሕዝብ'),
    (74, 'ኮሚሸነሮችን', 'ኮሚሽነሮችን'),
    (74, 'ያሰጸድቃል', 'ያስጸድቃል'),
    (74, 'ውሳኔ መሰረት ኒ', 'ውሳኔ መሠረት ኒ'),
    (75, 'ሐ) ምክትል', '፪. ምክትል'),
    (76, 'ለሚወሰነው', 'ለሚወስነው'),
    (77, 'ተግባሮች ያከናውናሉ', 'ተግባሮች ያከናውናል'),
    (78, 'ሊወሰን ይችላል', 'ሊወስን ይችላል'),
    (78, 'ውጭ የሚደረግ', 'ውጭ የሚያደርግ'),
    (79, 'በመሉ', 'በሙሉ'),
    (79, 'ሕግ መሰረት ጥፋት', 'ሕግ መሠረት ጥፋት'),
    (79, 'ብሎ ሲወሰን', 'ብሎ ሲወስን'),
    (79, 'የክልሉ ጠቅላይ', 'የክልል ጠቅላይ'),
    (81, 'ርዕስ መስተዳድር', 'ርዕሰ መስተዳድር'),
    (81, 'በክልል ምክር ቤት ይ', 'በክልሉ ምክር ቤት ይ'),
    (81, 'አስተደደር', 'አስተዳደር'),
    (83, 'በሰላሳ', 'በሠላሳ'),
    (84, 'ሃሣብ', 'ሃሳብ'),
    (84, 'ምከር', 'ምክር'),
    (86, 'ጉዳዮች ውስጥ ጣልቃ', 'ጉዳዮች ወስጥ ጣልቃ'),
    ('*', 'ኀብረት', 'ኅብረት'),
    (88, 'በዚህ ላይ በመመር', 'በዚሁ ላይ በመመር'),
    (92, 'የኢኮኖሚ ልማት', 'የኤኮኖሚ ልማት'),
    (93, 'የፌዴራል መንግሥት የሚኒስትሮች', 'የፌዴራሉ መንግሥት የሚኒስትሮች'),
    (93, 'ሊያደረግ', 'ሊያደርግ'),
    (94, '፩. የፌዴራል መንግሥትና', '፩. የፌዴራሉ መንግሥትና'),
    ('*', 'ይሰበሰባ', 'ይሰበስባ'),
    (97, 'A:ይወሰናሉ', 'ይወስናሉ'),
    (99, 'A:ይወሰናሉ', 'ይወስናሉ'),
    (103, 'ረቂቅ መሰረት', 'ረቂቅ መሠረት'),
    (103, 'ምክር ቤት ይወሰናል', 'ምክር ቤት ይወስናል'),
    (105, 'አባል ክልል ምክር', 'አባል ክልሎች ምክር'),
    (67, 'ጊዜ ይሰበስባል', 'ጊዜ ይሰበሰባል'),
    (55, 'የልማትን ፖሊሲዎችንና', 'የልማት ፖሊሲዎችንና'),
    (83, 'ቀናት ውስጥ ውሳኔ', 'ቀናት ወስጥ ውሳኔ'),
    (60, '፬. የሕዝብ ተወካዮች ምክር ቤት ከተበተነ', '፭. የሕዝብ ተወካዮች ምክር ቤት ከተበተነ'),
    (54, 'ከ209', 'ከ20'),
    (0, 'ሕዝቦች:-', 'ሕዝቦች፦'),
    (30, 'T:አቤቱታ - የማቅረብ', 'አቤቱታ የማቅረብ'),
]


def ethnum(n):
    if n >= 10000 or n <= 0:
        sys.exit('number out of range: %d' % n)
    s = ''
    if n >= 100:
        h = n // 100
        s += ethnum(h) if h > 1 else ''
        s += '፻'
        n %= 100
    if n >= 10:
        s += TENS[n // 10 - 1]
        n %= 10
    return s + (NUMS[n - 1] if n else '')


def fetch(path, url, sha):
    if not path.exists():
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        path.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != sha:
        sys.exit('unexpected source file %s: sha256 %s' % (path, got))
    return path.read_bytes()


def tidy(p):
    p = p.replace('፡፡', '።').replace('::', '።')
    p = re.sub(r'\s+([።፣፤፥፦])', r'\1', p)
    p = re.sub(r'([።፣፤፥])(?=\S)', r'\1 ', p)
    return re.sub(r'\s+', ' ', p).strip()


def parse(t):
    t = t[t.index('\nመግቢያ'):]
    arts = [{'n': 0, 'title': 'መግቢያ', 'paras': []}]
    for ln in t.split('\n')[1:]:
        ln = ln.strip()
        if not ln or ln.startswith('[[') or ln.startswith('{{') or ln.startswith('|}') or ln == '}}':
            continue
        ln = re.sub(r'(?<=\d)ዐ', '0', ln) if ln.startswith('=') else ln
        m = re.match(r'^=+\s*አንቀ[ጽፅ]\s*(\d+)\s*[-–:]?\s*(.*?)\s*=*$', ln)
        if m:
            arts.append({'n': int(m.group(1)), 'title': m.group(2), 'paras': []})
            continue
        if ln.startswith('=') or ln == 'መግቢያ':
            continue
        arts[-1]['paras'].append(ln)
    return arts


def build(src):
    src = Path(src)
    src.mkdir(parents=True, exist_ok=True)
    fetch(src / 'negarit-gazeta-1995-01.pdf', GAZETTE_URL, GAZETTE_SHA256)
    arts = parse(fetch(src / 'wikisource-1372911.txt', WIKITEXT_URL, WIKITEXT_SHA256).decode('utf-8'))
    if [a['n'] for a in arts] != list(range(107)):
        sys.exit('expected the preamble and articles 1-106')
    files = {}
    for a in arts:
        paras = []
        for p in a['paras']:
            m = re.match(r'^(\d+)\s*\.?\s+(.*)$', p) or re.match(r'^(\d+)\s*\.\s*(.*)$', p)
            paras.append(tidy((ethnum(int(m.group(1))) + '. ' + m.group(2)) if m else p))
        title, text = tidy(a['title']), '\n'.join(paras)
        for n, old, new in CORRECTIONS:
            if n == '*':
                title, text = title.replace(old, new), text.replace(old, new)
            elif n == a['n']:
                if old.startswith('A:'):
                    if old[2:] not in text:
                        sys.exit('correction not found: %r' % ((n, old),))
                    text = text.replace(old[2:], new)
                elif old.startswith('T:'):
                    if title.count(old[2:]) != 1:
                        sys.exit('correction not found once: %r' % ((n, old),))
                    title = title.replace(old[2:], new)
                else:
                    if text.count(old) != 1:
                        sys.exit('correction not found once: %r' % ((n, old),))
                    text = text.replace(old, new)
        text = re.sub(r'\d+', lambda m: ethnum(int(m.group())), text)
        if a['n'] == 0:
            files['preamble.md'] = '# መግቢያ\n' + text + '\n'
        else:
            files['art-%03d.md' % a['n']] = '# አንቀጽ %s: %s\n%s\n' % (ethnum(a['n']), title, text)
    files['README.md'] = README.format(gurl=GAZETTE_URL, gsha=GAZETTE_SHA256)
    return files


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--commit', action='store_true')
    args = ap.parse_args(argv)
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
        env = dict(os.environ, GIT_AUTHOR_NAME='Proclamation No. 1/1995',
                   GIT_AUTHOR_EMAIL='proclamation-1-1995@negarit-gazeta.invalid',
                   GIT_AUTHOR_DATE='1995-08-21T12:00:00+03:00',
                   GIT_COMMITTER_DATE='@%d +0000' % max(int(time.time()), head + 1))
        subprocess.run(['git', 'add', '--sparse', '--', OUT.as_posix(), 'tools/constitution/amharic.py',
                        'tools/constitution/append.py'], check=True)
        msg = ('FDRE Const.: Amharic text (final legal authority, Article 106)\n\n'
               'Amharic text of the Constitution as published in the Federal Negarit Gazeta, 1st Year No. 1,\n'
               '21 August 1995 (Proclamation No. 1/1995): preamble and Articles 1-106, settled word by word\n'
               'against the gazette page images.\n\n'
               'In-force: 1995-08-21\nSource: %s\nKind: constitution\n') % GAZETTE_URL
        subprocess.run(['git', '-c', 'user.name=Lexifina', '-c', 'user.email=ethiopia-law@lexifina.com',
                        'commit', '-q', '-m', msg], check=True, env=env)


if __name__ == '__main__':
    main()
