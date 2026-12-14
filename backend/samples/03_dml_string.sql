/* insert dan update
   dengan string ber-escape */
INSERT INTO buku (judul, harga) VALUES ('Jum''at Berkah', 45000);
UPDATE buku SET harga = harga * 0.9 WHERE judul LIKE 'Jum%';
DECLARE @total INT;
SELECT @@VERSION, [nama kolom], "kolom lain" FROM #sementara;
