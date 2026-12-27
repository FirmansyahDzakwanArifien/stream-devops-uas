# Stream — Kelompok 6

Proyek akhir DevOpsSec: pipeline DevSecOps terintegrasi untuk aplikasi e-commerce berbasis microservices.

## Arsitektur (rancangan awal)

```mermaid
flowchart LR
  Dev[Developer] -->|push / PR| GH[GitHub]
  GH -->|webhook| J[Jenkins]
  J --> T[Unit test] --> S[SonarQube] --> St[Deploy staging] --> G{Persetujuan} --> P[Production]
  P --> M[Prometheus + Grafana]
  P --> L[Filebeat + Logstash + Elasticsearch + Kibana]
  M --> A[Alertmanager]
```

## Cara kerja tim

Semua tugas dikelola lewat Issues. Baca [alur kerja](docs/alur-kerja.md) sebelum mulai, dan lihat [daftar komponen](docs/komponen.md).

## Menjalankan lokal

Aplikasinya **Lapak Kampus**, toko merchandise kampus: service `app` (halaman toko, produk, stok), service `order` (pesanan), PostgreSQL, Nginx, dan Prometheus.

```bash
cp .env.example .env      # isi DB_PASSWORD
docker compose up -d --build
docker compose ps         # tunggu semua healthy
```

Toko: http://localhost:8088

Menjalankan test (coverage minimal 70%):

```bash
cd app
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest --cov --cov-report=term-missing --cov-report=xml:../coverage.xml
```

## Memicu pipeline

Diisi setelah Jenkinsfile tersedia.
