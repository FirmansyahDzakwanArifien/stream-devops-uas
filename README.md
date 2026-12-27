# NuTech Digital — Kelompok 6 (Stream)

Proyek akhir DevOpsSec: pipeline DevSecOps terintegrasi untuk aplikasi e-commerce NuTech Digital.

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

Diisi setelah aplikasi dipilih.

## Memicu pipeline

Diisi setelah Jenkinsfile tersedia.
