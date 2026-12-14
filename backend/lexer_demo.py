"""Demo lexer: tokenisasi setiap file di samples/ lalu tampilkan tabel token dan analisisnya.

Pemakaian:  python lexer_demo.py            (semua file di samples/)
            python lexer_demo.py file.sql   (file tertentu)
"""
import sys
from collections import Counter
from pathlib import Path

from engine.lexer import SQLLexer

sys.stdout.reconfigure(encoding='utf-8')


def show(path: Path):
    source = path.read_text(encoding='utf-8')
    tokens, _, errors = SQLLexer().tokenize(source)

    print('=' * 70)
    print(f'File: {path.name}')
    print('-' * 70)
    print(source.rstrip())
    print('-' * 70)
    print(f'{"No":>3}  {"Baris:Kol":<9}  {"Jenis Token":<16}  Lexeme')
    for i, t in enumerate(tokens, 1):
        print(f'{i:>3}  {f"{t.line}:{t.column}":<9}  {t.type:<16}  {t.value}')

    print('-' * 70)
    print(f'Total token: {len(tokens)}')
    for kind, n in Counter(t.type for t in tokens).most_common():
        print(f'  {kind:<16} {n}')
    print(f'Error leksikal: {errors or "tidak ada"}')
    print()


if __name__ == '__main__':
    files = [Path(a) for a in sys.argv[1:]] or sorted((Path(__file__).parent / 'samples').glob('*.sql'))
    for f in files:
        show(f)
