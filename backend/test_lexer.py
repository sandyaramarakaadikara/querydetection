"""Tes lexer: jalankan dengan  python test_lexer.py  (atau pytest)."""
from engine.lexer import SQLLexer

lex = SQLLexer()


def pairs(src):
    return [(t.type, t.value) for t in lex.tokenize(src)[0]]


def test_select_sederhana():
    assert pairs('SELECT id FROM t WHERE x >= 3.5;') == [
        ('KEYWORD', 'SELECT'), ('IDENTIFIER', 'id'), ('KEYWORD', 'FROM'), ('IDENTIFIER', 't'),
        ('KEYWORD', 'WHERE'), ('IDENTIFIER', 'x'), ('OPERATOR', '>='), ('NUMBER', '3.5'), ('SYMBOL', ';'),
    ]


def test_keyword_case_insensitive_dan_agregat():
    assert pairs('select Count(*)') == [
        ('KEYWORD', 'select'), ('AGGREGATE', 'Count'), ('SYMBOL', '('), ('OPERATOR', '*'), ('SYMBOL', ')'),
    ]


def test_string_dengan_escape():
    assert pairs("'Jum''at'") == [('LITERAL', "'Jum''at'")]


def test_komentar_dan_whitespace_dibuang():
    assert pairs('-- komentar\n/* blok\n */ a') == [('IDENTIFIER', 'a')]


def test_variabel_dan_identifier_berkutip():
    assert pairs('@x @@VERSION #tmp [a b] "c d"') == [
        ('VARIABLE', '@x'), ('SYSTEM_VARIABLE', '@@VERSION'), ('TEMP_TABLE', '#tmp'),
        ('IDENTIFIER', '[a b]'), ('IDENTIFIER', '"c d"'),
    ]


def test_operator_dua_karakter_diutamakan():
    assert [v for _, v in pairs('a<>b<=c!=d||e')] == ['a', '<>', 'b', '<=', 'c', '!=', 'd', '||', 'e']


def test_angka_tidak_menelan_titik_berlebih():
    assert pairs('1.2.3') == [('NUMBER', '1.2'), ('SYMBOL', '.'), ('NUMBER', '3')]


def test_karakter_tak_dikenal_jadi_error():
    tokens, _, errors = lex.tokenize('a $ b')
    assert [(t.type, t.value) for t in tokens] == [('IDENTIFIER', 'a'), ('ERROR', '$'), ('IDENTIFIER', 'b')]
    assert 'baris 1 kolom 3' in errors


def test_posisi_baris_kolom():
    t = lex.tokenize('SELECT\n  nama')[0][1]
    assert (t.line, t.column, t.position) == (2, 3, 9)


if __name__ == '__main__':
    tests = [(n, f) for n, f in globals().items() if n.startswith('test_')]
    for name, fn in tests:
        fn()
        print('LULUS', name)
    print(f'{len(tests)} tes lulus')
