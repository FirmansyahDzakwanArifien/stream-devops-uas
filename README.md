# Stream — Kelompok 6

Proyek akhir DevOpsSec: pipeline DevSecOps terintegrasi untuk **Lapak Kampus**, toko merchandise kampus berbasis microservices.

## Arsitektur

### Aplikasi

```mermaid
flowchart LR
  U[Pembeli] --> N[Nginx]
  N -->|halaman, produk, stok| A[app]
  N -->|/api/orders| O[order]
  O -->|pesan dan lepas stok| A
  A --> D[(PostgreSQL)]
  O --> D
  Pr[Prometheus] -->|/metrics| A
  Pr -->|/metrics| O
```

| Service | Isi |
| --- | --- |
| `app` | Halaman toko, katalog produk, stok |
| `order` | Pesanan dan pembayaran simulasi, tanpa uang sungguhan |
| `db` | PostgreSQL |
| `nginx` | Pintu masuk; `/internal/` dan `/metrics` tidak dibuka ke luar |
| `prometheus` | Mengambil metrik `app` dan `order` |

### Pipeline

Rancangan lengkap. Status tiap bagian ada di [project board](https://github.com/users/FirmansyahDzakwanArifien/projects/2).

```mermaid
flowchart LR
  Dev[Developer] -->|push / PR| GH[GitHub]
  GH -->|webhook| J[Jenkins]
  J --> T[Build dan unit test] --> S[SonarQube] --> St[Deploy staging] --> G{Persetujuan} --> P[Production]
  P --> M[Prometheus + Grafana]
  P --> L[Filebeat + Logstash + Elasticsearch + Kibana]
  M --> Al[Alertmanager]
```

## Menjalankan lokal

Butuh Docker dan Docker Compose.

```bash
cp .env.example .env      # isi DB_PASSWORD
docker compose up -d --build
docker compose ps         # tunggu semua healthy
```

Toko: http://localhost:8088

Menghentikan: `docker compose down` (tambahkan `-v` untuk ikut menghapus data).

## Test

Coverage minimal 70%.

```bash
cd app
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest --cov --cov-report=term-missing --cov-report=xml:../coverage.xml
```

## Memicu pipeline

Pipeline ditulis di [`Jenkinsfile`](Jenkinsfile) dan dijalankan oleh job Multibranch `lapak-kampus`.

| Kejadian | Yang dibangun |
| --- | --- |
| Push atau merge ke `develop`, `main`, `release/*` | branch tersebut |
| Pull Request dari branch di repo ini | hasil PR |
| Pull Request dari fork | tidak dibangun |

Webhook GitHub memicu build secara otomatis. Untuk menjalankan ulang, buka job di Jenkins lalu pilih **Build Now** pada branch yang dimaksud.

Stage yang tersedia saat ini: Checkout, Build, Unit Test.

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

## Struktur repo

| Folder | Isi |
| --- | --- |
| `app/` | Source aplikasi dan unit test |
| `nginx/`, `prometheus/` | Konfigurasi service pendukung |
| `ansible/` | Playbook, inventory, dan variabel per environment |
| `docs/` | Dokumentasi |

## Dokumentasi

- [Alur kerja GitFlow](docs/alur-kerja.md)
- [Komponen penilaian](docs/komponen.md)
- [Webhook dan notifikasi](docs/webhook-dan-notifikasi.md)
- [Rancangan Deploy Staging](docs/deploy-staging.md)
- [Kredit foto](docs/kredit-foto.md)

## Cara kerja tim

Semua tugas dikelola lewat Issues. Baca [alur kerja](docs/alur-kerja.md) sebelum mulai.
