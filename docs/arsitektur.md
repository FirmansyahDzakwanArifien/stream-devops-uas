# Diagram arsitektur

## Aplikasi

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
| `prometheus` | Mengambil metrik aplikasi, server, container, dan Nginx |

## Monitoring

Dipasang bersama aplikasi lewat `docker-compose.yml`, satu set per environment.

```mermaid
flowchart LR
  App[app dan order] -->|/metrics| Pr[Prometheus]
  NE[node-exporter] --> Pr
  CA[cAdvisor] --> Pr
  NX[nginx-exporter] --> Pr
  Pr --> G[Grafana]
  Pr -->|alert rules| Al[Alertmanager] --> DC[Discord]
```

Grafana: port 3001 (staging) dan 3002 (production).

## Log

Satu stack ELK untuk satu server, di `logging/docker-compose.yml`. Lihat [logging/README.md](../logging/README.md).

```mermaid
flowchart LR
  C[Container lapak-* berlabel] --> F[Filebeat] --> LS[Logstash :5044] --> E[(Elasticsearch)] --> K[Kibana :5602]
```

## Pipeline

Rancangan lengkap. Status tiap bagian ada di [project board](https://github.com/users/FirmansyahDzakwanArifien/projects/2).

```mermaid
flowchart LR
  Dev[Developer] -->|push / PR| GH[GitHub]
  GH -->|webhook| J[Jenkins]
  J --> T[Build dan unit test] --> S[SonarQube] --> I[Image scan] --> Ar[Archive]
  Ar --> St[Deploy staging] --> H[Health check] --> G{Persetujuan} --> P[Production]
  P -->|gagal| R[Rollback]
```
