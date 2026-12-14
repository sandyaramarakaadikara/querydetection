-- rata-rata nilai per jurusan
SELECT j.nama, AVG(m.ipk) AS rata
FROM mahasiswa m
INNER JOIN jurusan j ON m.jurusan_id = j.id
GROUP BY j.nama
HAVING COUNT(*) > 10
ORDER BY rata DESC;
