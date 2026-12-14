# Laporan Proyek Mini: Lexer Sederhana untuk Bahasa Mini (Subset SQL)

**Bahasa mini** yang dipilih adalah *subset* SQL: perintah `SELECT`, `INSERT`, `UPDATE`, `DELETE`, DDL (`CREATE`/`ALTER`/`DROP`), dan beberapa ekstensi T-SQL (variabel `@x`, tabel sementara `#t`).
**Bahasa implementasi:** Python 3 (modul `re`).
**Kode utama:** `backend/engine/lexer.py`

---

## 1. Himpunan Token

| Jenis token | Kelompok | Keterangan | Contoh |
|---|---|---|---|
| `KEYWORD` | keyword | Kata tercadang SQL (tidak peka huruf besar/kecil) | `SELECT`, `from`, `WHERE` |
| `AGGREGATE` | keyword | Fungsi agregat | `COUNT`, `AVG` |
| `IDENTIFIER` | identifier | Nama tabel/kolom, termasuk yang berkutip | `mahasiswa`, `[nama kolom]`, `"kolom"` |
| `NUMBER` | integer / desimal | Bilangan bulat atau desimal | `20`, `3.5` |
| `LITERAL` | string | Teks dalam kutip tunggal, `''` = kutip escape | `'Budi'`, `'Jum''at'` |
| `OPERATOR` | operator | Aritmetika, perbandingan, konkatenasi | `=`, `>=`, `<>`, `*`, `\|\|` |
| `SYMBOL` | delimiter | Tanda baca pemisah | `(` `)` `,` `.` `;` |
| `VARIABLE` | identifier khusus | Variabel lokal | `@total` |
| `SYSTEM_VARIABLE` | identifier khusus | Variabel sistem | `@@VERSION` |
| `TEMP_TABLE` | identifier khusus | Tabel sementara | `#sementara` |
| `ERROR` | error | Karakter yang tidak termasuk pola mana pun | `$`, `?`, `~` |

Pola yang **dibuang** (tidak menjadi token): spasi/tab, baris baru, komentar `-- ...`, dan komentar blok `/* ... */`.

## 2. Pattern Regular Expression

Pola didefinisikan di `TOKEN_SPEC` (`lexer.py`). **Urutan menentukan prioritas**: pada setiap posisi, pola pertama yang cocok yang dipakai.

| Prioritas | Nama | Regular expression | Keterangan |
|---|---|---|---|
| 1 | `_NEWLINE` | `\n` | dibuang, menambah nomor baris |
| 2 | `_WHITESPACE` | `[ \t\r]+` | dibuang |
| 3 | `_COMMENT_LINE` | `--[^\n]*` | dibuang |
| 4 | `_COMMENT_BLOCK` | `/\*[\s\S]*?(?:\*/\|\Z)` | dibuang (non-greedy) |
| 5 | `LITERAL` | `'(?:[^']\|'')*'?` | string dengan escape `''` |
| 6 | `NUMBER` | `\d+(?:\.\d+)?` | integer / desimal |
| 7 | `SYSTEM_VARIABLE` | `@@[\w@#$]*` | dicek sebelum `VARIABLE` |
| 8 | `VARIABLE` | `@[\w@#$]*` | |
| 9 | `TEMP_TABLE` | `#[\w@#$]*` | |
| 10 | `WORD` | `[^\W\d][\w@#$]*` | huruf/`_` diikuti huruf/angka/`_` |
| 11 | `QUOTED_IDENT` | `"[^"]*"?\|\[[^\]]*\]?` | menjadi `IDENTIFIER` |
| 12 | `OPERATOR` | `>=\|<=\|!=\|<>\|\|\|\|[=<>!+\-*/%\|]` | dua karakter dicek dulu (*longest match*) |
| 13 | `SYMBOL` | `[(),.;]` | delimiter |
| 14 | `ERROR` | `.` | penangkap sisa (*catch-all*) |

**Membedakan keyword dan identifier.** Keyword dan identifier punya bentuk yang sama (`WORD`). Setelah `WORD` cocok, lexemenya dicari di tabel `SQL_KEYWORDS`/`AGGREGATE_FUNCTIONS` (*keyword table lookup*). Cara ini lebih sederhana daripada menulis regex untuk ±150 keyword, dan inilah teknik yang dipakai di kebanyakan lexer nyata.

**Penggabungan pola.** Semua pola digabung menjadi satu regex master dengan *named group*:

```python
MASTER_PATTERN = re.compile('|'.join(f'(?P<{name}>{pat})' for name, pat in TOKEN_SPEC))
```

`m.lastgroup` memberi tahu pola mana yang cocok, yaitu jenis tokennya.

## 3. Implementasi

`SQLLexer.tokenize(source)` menelusuri `MASTER_PATTERN.finditer(source)`:

1. Ambil jenis token (`lastgroup`), lexeme, dan posisi.
2. `WORD` → `KEYWORD` / `AGGREGATE` / `IDENTIFIER` lewat tabel keyword. `QUOTED_IDENT` → `IDENTIFIER`.
3. Pola berawalan `_` (spasi, komentar) dibuang.
4. Nomor baris dan kolom dihitung dari jumlah `\n` yang sudah dilewati.
5. Hasilnya adalah daftar `Token(type, value, position, line, column)` dan pesan error leksikal untuk setiap token `ERROR`.

Karena ada pola catch-all `.`, lexer **tidak pernah berhenti di tengah jalan**: karakter asing dilaporkan sebagai `ERROR` lalu tokenisasi berlanjut (*panic-mode recovery* sederhana).

## 4. Pengujian

**a. Pengujian otomatis** (`backend/lexer.py`, 9 kasus):

```
cd backend
python lexer.py
```

| Kasus uji | Yang diuji |
|---|---|
| `kasus_select_sederhana` | urutan token query dasar |
| `kasus_keyword_case_insensitive_dan_agregat` | `select` = `SELECT`, `Count` → `AGGREGATE` |
| `kasus_string_dengan_escape` | `'Jum''at'` menjadi satu `LITERAL` |
| `kasus_komentar_dan_whitespace_dibuang` | komentar `--` dan `/* */` tidak menjadi token |
| `kasus_variabel_dan_identifier_berkutip` | `@x`, `@@VERSION`, `#tmp`, `[a b]`, `"c d"` |
| `kasus_operator_dua_karakter_diutamakan` | `<>` dibaca utuh, bukan `<` lalu `>` |
| `kasus_angka_tidak_menelan_titik_berlebih` | `1.2.3` → `1.2`, `.`, `3` |
| `kasus_karakter_tak_dikenal_jadi_error` | `$` → `ERROR` beserta lokasinya |
| `kasus_posisi_baris_kolom` | nomor baris/kolom benar pada input multi-baris |

Hasil: **9 tes lulus**.

**b. Contoh kode sumber** (`backend/samples/`):

| File | Isi |
|---|---|
| `01_select_sederhana.sql` | SELECT dengan WHERE dan angka desimal |
| `02_agregat_join.sql` | komentar, JOIN, GROUP BY, HAVING, agregat |
| `03_dml_string.sql` | komentar blok multi-baris, INSERT/UPDATE, string ber-escape, variabel, identifier berkutip |
| `04_error.sql` | karakter tidak valid `$ ? ~` |

Jalankan: `python lexer_demo.py` (semua sampel) atau `python lexer_demo.py file.sql`.

## 5. Hasil Tokenisasi dan Analisis

### Contoh 1: `01_select_sederhana.sql`

```sql
SELECT id, nama FROM mahasiswa WHERE ipk >= 3.5;
```

| No | Baris:Kol | Jenis | Lexeme |
|---|---|---|---|
| 1 | 1:1 | KEYWORD | SELECT |
| 2 | 1:8 | IDENTIFIER | id |
| 3 | 1:10 | SYMBOL | , |
| 4 | 1:12 | IDENTIFIER | nama |
| 5 | 1:17 | KEYWORD | FROM |
| 6 | 1:22 | IDENTIFIER | mahasiswa |
| 7 | 1:32 | KEYWORD | WHERE |
| 8 | 1:38 | IDENTIFIER | ipk |
| 9 | 1:42 | OPERATOR | >= |
| 10 | 1:45 | NUMBER | 3.5 |
| 11 | 1:48 | SYMBOL | ; |

Total 11 token: IDENTIFIER 4, KEYWORD 3, SYMBOL 2, OPERATOR 1, NUMBER 1. Tidak ada error.

### Ringkasan seluruh sampel

| File | Total token | Komposisi | Error |
|---|---|---|---|
| 01 | 11 | IDENTIFIER 4, KEYWORD 3, SYMBOL 2, OPERATOR 1, NUMBER 1 | 0 |
| 02 | 45 | IDENTIFIER 16, KEYWORD 12, SYMBOL 11, OPERATOR 3, AGGREGATE 2, NUMBER 1 | 0 |
| 03 | 41 | SYMBOL 12, KEYWORD 10, IDENTIFIER 10, LITERAL 2, NUMBER 2, OPERATOR 2, VARIABLE 1, SYSTEM_VARIABLE 1, TEMP_TABLE 1 | 0 |
| 04 | 11 | KEYWORD 3, IDENTIFIER 3, ERROR 3, NUMBER 1, SYMBOL 1 | 3 |

### Contoh 4 (error): `04_error.sql`

```sql
SELECT nama $ FROM mahasiswa WHERE umur ? 20 ~;
```

```
Karakter tidak dikenal '$' di baris 1 kolom 13
Karakter tidak dikenal '?' di baris 1 kolom 41
Karakter tidak dikenal '~' di baris 1 kolom 46
```

Token valid di sekitarnya tetap dikenali, sehingga semua error dalam satu file bisa dilaporkan sekaligus.

### Analisis

1. **Prioritas pola itu penting.** `@@` harus dicek sebelum `@`, dan operator dua karakter (`>=`, `<>`) sebelum satu karakter. Kalau urutannya terbalik, `<>` akan terpecah menjadi `<` dan `>`.
2. **Longest match.** Regex `NUMBER` `\d+(?:\.\d+)?` mengambil `3.5` sebagai satu token. Untuk `1.2.3`, hanya `1.2` yang menjadi angka; titik berikutnya diperlakukan sebagai delimiter. Ini benar, karena `1.2.3` bukan bilangan yang valid.
3. **Keyword lewat tabel lookup.** Satu pola `WORD` ditambah tabel keyword memudahkan penambahan keyword baru tanpa mengubah regex. Pencocokan dilakukan dengan huruf besar, sehingga keyword tidak peka huruf besar/kecil (`select` = `SELECT`).
4. **Konteks multi-baris.** Komentar blok dan string boleh melintasi baris. Lexer menghitung `\n` di dalam lexeme supaya nomor baris token berikutnya tetap benar (lihat sampel 03: `INSERT` terbaca di baris 3).
5. **String dengan escape.** Pola `'(?:[^']|'')*'` mengenali `''` sebagai kutip di dalam string, jadi `'Jum''at Berkah'` menjadi satu `LITERAL`, bukan dua string.
6. **Penanganan error.** Pola catch-all `.` menjamin setiap karakter masuk ke salah satu token. Lexer tidak pernah crash dan selalu melaporkan lokasi error secara tepat.
7. **Keterbatasan.** String atau komentar yang tidak ditutup diterima sampai akhir input, tanpa pesan error khusus. Lexer juga tidak memeriksa tata bahasa, karena itu tugas tahap berikutnya (parser, `backend/engine/parser.py`).

### Integrasi dengan aplikasi

Lexer ini adalah tahap pertama dari pipeline aplikasi web: **lexer → parser → AST**, ditambah deteksi injeksi SQL. Hasil tokenisasi ditampilkan di tab Token pada antarmuka (`frontend/src/components/TokenResult.jsx`).
