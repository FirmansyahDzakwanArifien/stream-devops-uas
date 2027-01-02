# Log terpusat (ELK)

Alur: container -> Filebeat -> Logstash -> Elasticsearch -> Kibana.

## Pasang
Stack ada di `logging/docker-compose.yml` dan dijalankan Ansible (`deploy.yml`) saat deploy staging.
Password disimpan di Ansible Vault. Satu stack ini juga membaca log container production di server
yang sama; bedakan lewat field `project`.

Kibana: port 5602 di server, login sebagai `elastic`.

## Kenapa terpisah dari `docker-compose.yml`
Compose utama dipasang sekali per environment (staging dan production). ELK cukup satu untuk satu
server: kalau digabung, ELK berjalan dua kali, memakan RAM dua kali lipat, dan port Kibana bentrok.

## Cek
Buka toko, buat satu pesanan, dan (di staging) akses `/api/debug/error`. Di Kibana Dev Tools:

    GET _cat/indices/nginx-logs-*,app-logs-*?v

Buat data view `nginx-logs-*` dan `app-logs-*` dengan time field `@timestamp`.

## Visualisasi (sesuai naskah)
| No | Bentuk | Data view | Isi |
| --- | --- | --- | --- |
| 1 | Pie | nginx-logs-* | Distribusi status HTTP, `response` |
| 2 | Line | nginx-logs-* | Request per menit |
| 3 | Bar | nginx-logs-* | Top 10 `url.keyword` |
| 4 | Data table | app-logs-* | Log `level` ERROR/WARN beserta `@timestamp` |
| 5 | Metric | nginx-logs-* | Total request 24 jam terakhir |

## Alert
Rule tipe Elasticsearch query pada `app-logs-*`: `level.keyword : "ERROR"`, jumlah di atas 10
dalam 5 menit, dicek tiap 1 menit.

## Export dan import
Dashboard "Lapak Kampus - Log" beserta lima visualisasi dan dua data view tersimpan di
`kibana/lapak-log-dashboard.ndjson`. Untuk memasang di Kibana baru: Stack Management -> Saved Objects
-> Import, pilih file itu. Alert rule dan connector tidak ikut; buat sesuai bagian Alert di atas.
Setelah mengubah dashboard, export ulang (Include related objects) dan timpa file yang sama.
