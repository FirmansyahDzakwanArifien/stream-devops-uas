# Log terpusat (ELK)

Alur: container -> Filebeat -> Logstash -> Elasticsearch -> Kibana.

## Pasang
Salin `filebeat/filebeat.yml` dan `logstash/logstash.conf` ke lokasi config yang dipakai ELK di server
(cadangkan config lama). Container Filebeat perlu mount read-only:

- `/var/lib/docker/containers`
- `/var/run/docker.sock`

dan berjalan sebagai user `root`. Lalu restart Logstash dan Filebeat.

## Cek
Buka toko, buat satu pesanan, dan (di staging) akses `/api/debug/error`. Di Kibana Dev Tools:

    GET _cat/indices/nginx-logs-*,app-logs-*?v

Buat data view `nginx-logs-*` dan `app-logs-*` dengan time field `@timestamp`.

## Visualisasi
| No | Judul | Data view | Isi |
| --- | --- | --- | --- |
| 1 | Request per waktu | nginx-logs-* | Count per @timestamp |
| 2 | Status HTTP | nginx-logs-* | Pie, `response` |
| 3 | URL teratas | nginx-logs-* | Top 10 `url.keyword` |
| 4 | Lama request | nginx-logs-* | Average `request_time` per @timestamp |
| 5 | Level log aplikasi | app-logs-* | Bar, `level.keyword` per `service.keyword` |

## Alert
Rule tipe Elasticsearch query pada `app-logs-*`: `level.keyword : "ERROR"`, count di atas 3 dalam
5 menit, dicek tiap 1 menit.

## Export
Stack Management -> Saved Objects -> pilih visualisasi -> Export (Include related objects).
Simpan file `.ndjson` di folder `kibana/`.
