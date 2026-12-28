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

Aplikasinya **Lapak Kampus**, toko merchandise kampus: service `app` (halaman toko, produk, stok), service `order` (pesanan dan pembayaran simulasi, tanpa uang sungguhan), PostgreSQL, Nginx, dan Prometheus.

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

## Ansible

Dijalankan dari folder `ansible/`. Kata sandi Vault tidak disimpan di repo; minta ke reviewer utama.

```bash
# siapkan server (Docker, Python, Java untuk Jenkins agent)
ansible-playbook provision.yml -i inventory/staging --ask-become-pass --ask-vault-pass

# deploy versi tertentu
ansible-playbook deploy.yml -i inventory/staging --ask-vault-pass -e app_version=1.0.0
ansible-playbook deploy.yml -i inventory/production --ask-vault-pass -e app_version=1.0.0
```

| Variabel | staging | production |
| --- | --- | --- |
| `app_port` | 8088 | 8089 |
| `db_name` | lapak_staging | lapak_production |

- Kedua playbook aman dijalankan berulang.
- Rollback: jalankan `deploy.yml` lagi dengan `app_version` lama. Versi sebelumnya dicatat di `~/lapak/<env>/versi-sebelumnya`.
- Inventory bawaan menunjuk ke server tempat perintah dijalankan. Untuk server lain, ubah `hosts.yml`.
- Ubah sandi database: `ansible-vault edit inventory/staging/group_vars/all/vault.yml`. Database yang sudah terisi tetap memakai sandi lama.

## Memicu pipeline

Diisi setelah Jenkinsfile tersedia.
