"""Lexer untuk bahasa mini (subset SQL) berbasis regular expression.

Setiap jenis token didefinisikan oleh satu pola regex di TOKEN_SPEC.
Semua pola digabung menjadi satu regex master dengan named group; pada
setiap posisi, alternatif pertama yang cocok menang (urutan = prioritas).
Keyword dibedakan dari identifier lewat tabel SQL_KEYWORDS setelah WORD cocok.
"""
import re
from dataclasses import dataclass
from typing import List, Tuple

SQL_KEYWORDS = {
    'SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'NOT', 'IN', 'LIKE', 'BETWEEN', 'EXISTS',
    'ORDER', 'BY', 'GROUP', 'HAVING', 'DISTINCT', 'AS', 'ON',
    'JOIN', 'INNER', 'LEFT', 'RIGHT', 'OUTER', 'CROSS', 'FULL', 'NATURAL',
    'UNION', 'ALL', 'INTERSECT', 'EXCEPT',
    'IS', 'NULL', 'TRUE', 'FALSE',
    'ASC', 'DESC', 'LIMIT', 'OFFSET', 'TOP',
    'CASE', 'WHEN', 'THEN', 'ELSE', 'END',
    'COUNT', 'SUM', 'AVG', 'MIN', 'MAX',
    'INSERT', 'INTO', 'VALUES', 'UPDATE', 'SET', 'DELETE',
    'CREATE', 'TABLE', 'DROP', 'ALTER', 'TRUNCATE',
    'INDEX', 'VIEW', 'SEQUENCE', 'SCHEMA', 'DATABASE',
    'PRIMARY', 'KEY', 'FOREIGN', 'REFERENCES', 'UNIQUE', 'CHECK', 'DEFAULT', 'CONSTRAINT',
    'ADD', 'COLUMN', 'MODIFY', 'RENAME', 'CASCADE', 'RESTRICT',
    'IF',
    'BEGIN', 'COMMIT', 'ROLLBACK', 'SAVEPOINT', 'TRANSACTION',
    'GRANT', 'REVOKE', 'DENY',
    'EXEC', 'EXECUTE', 'PROCEDURE', 'FUNCTION', 'TRIGGER', 'PACKAGE',
    'DECLARE', 'CURSOR', 'FETCH', 'OPEN', 'CLOSE',
    'WITH', 'RECURSIVE', 'TEMP', 'TEMPORARY',
    'REPLACE', 'RETURN', 'RETURNS',
    'SLEEP', 'WAITFOR', 'DELAY',
    'PRINT', 'RAISERROR', 'THROW',
    'USE', 'GO',
    'ROW', 'ROWS', 'RANGE', 'UNBOUNDED', 'PRECEDING', 'FOLLOWING',
    'OVER', 'PARTITION', 'LATERAL', 'PIVOT', 'UNPIVOT',
    'MERGE', 'MATCHED',
    'FOR', 'XML', 'JSON', 'PATH', 'ROOT', 'AUTO',
    'OUTPUT', 'BULK', 'OPENROWSET', 'OPENDATASOURCE',
    'SERIALIZABLE', 'READ', 'REPEATABLE', 'COMMITTED', 'UNCOMMITTED',
    'NOCHECK', 'TABLOCK', 'XLOCK', 'UPDLOCK', 'HOLDLOCK', 'NOLOCK',
    'OPTIMIZE', 'RECOMPILE',
}

AGGREGATE_FUNCTIONS = {'COUNT', 'SUM', 'AVG', 'MIN', 'MAX'}

SQL_OPERATORS = {
    '>=', '<=', '!=', '<>', '=', '>', '<', '+', '-', '*', '/', '%', '||',
}

# (nama, regex) — urutan menentukan prioritas. Nama yang diawali '_' dibuang (bukan token).
TOKEN_SPEC = [
    ('_NEWLINE',        r'\n'),
    ('_WHITESPACE',     r'[ \t\r]+'),
    ('_COMMENT_LINE',   r'--[^\n]*'),
    ('_COMMENT_BLOCK',  r'/\*[\s\S]*?(?:\*/|\Z)'),
    ('LITERAL',         r"'(?:[^']|'')*'?"),             # string, '' = kutip escape
    ('NUMBER',          r'\d+(?:\.\d+)?'),               # integer atau desimal
    ('SYSTEM_VARIABLE', r'@@[\w@#$]*'),                  # @@VERSION
    ('VARIABLE',        r'@[\w@#$]*'),                   # @id
    ('TEMP_TABLE',      r'#[\w@#$]*'),                   # #tmp
    ('WORD',            r'[^\W\d][\w@#$]*'),             # keyword / aggregate / identifier
    ('QUOTED_IDENT',    r'"[^"]*"?|\[[^\]]*\]?'),         # "nama kolom" atau [nama kolom]
    ('OPERATOR',        r'>=|<=|!=|<>|\|\||[=<>!+\-*/%|]'),
    ('SYMBOL',          r'[(),.;]'),                     # delimiter
    ('ERROR',           r'.'),                           # karakter tak dikenal
]

MASTER_PATTERN = re.compile('|'.join(f'(?P<{name}>{pat})' for name, pat in TOKEN_SPEC))


@dataclass
class Token:
    type: str
    value: str
    position: int
    line: int
    column: int

    def to_dict(self):
        return {'type': self.type, 'value': self.value, 'position': self.position, 'line': self.line, 'column': self.column}


def classify_word(word: str) -> str:
    upper = word.upper()
    if upper in AGGREGATE_FUNCTIONS:
        return 'AGGREGATE'
    if upper in SQL_KEYWORDS:
        return 'KEYWORD'
    return 'IDENTIFIER'


class SQLLexer:
    def __init__(self):
        self.state_count = 0

    def tokenize(self, query: str) -> Tuple[List[Token], List[dict], str]:
        self.state_count = 0
        tokens: List[Token] = []
        line, line_start = 1, 0

        for m in MASTER_PATTERN.finditer(query):
            kind, value, start = m.lastgroup, m.group(), m.start()
            column = start - line_start + 1

            if kind == 'WORD':
                kind = classify_word(value)
            elif kind == 'QUOTED_IDENT':
                kind = 'IDENTIFIER'

            if not kind.startswith('_'):
                tokens.append(Token(type=kind, value=value, position=start, line=line, column=column))
                self.state_count += 1

            # token multi-baris (newline, block comment, string) memajukan nomor baris
            newlines = value.count('\n')
            if newlines:
                line += newlines
                line_start = start + value.rfind('\n') + 1

        dfa_states = [{'state': i + 1, 'token_type': t.type, 'is_final': i == len(tokens) - 1, 'is_accepted': t.type != 'ERROR'}
                      for i, t in enumerate(tokens)]
        errors = '; '.join(f"Karakter tidak dikenal '{t.value}' di baris {t.line} kolom {t.column}"
                           for t in tokens if t.type == 'ERROR')
        return tokens, dfa_states, errors
