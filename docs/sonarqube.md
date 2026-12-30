# SonarQube: lapak-kampus

## Cara scan

Alat: SonarScanner CLI lewat Docker (WSL), dari branch `develop`.
Server: https://sonarqube-mercu.cyphera.my.id (project key `lapak-kampus`).

1. Ambil kode terbaru

```bash
cd stream-devops-uas
git switch develop && git pull
```

2. Jalankan unit test dan buat laporan coverage

```bash
docker run --rm -v "$PWD:/src" -w /src/app python:3.13 sh -c "pip install -r requirements-dev.txt && pytest --cov --cov-report=xml:../coverage.xml"
```

3. Scan (ganti `<TOKEN>` dengan token sendiri, jangan di-commit)

```bash
docker run --rm -e SONAR_HOST_URL="https://sonarqube-mercu.cyphera.my.id" -e SONAR_TOKEN="<TOKEN>" -v "$PWD:/usr/src" sonarsource/sonar-scanner-cli
```

## Quality Gate: Secure Code Quality (New Code)

| Syarat | Batas lulus |
|---|---|
| Coverage | minimal 70% |
| Duplicated Lines | maksimal 14,9% |
| Blocker Severity Issues | 0 |
| High Severity Issues | 0 |
| Security Hotspots Reviewed | 100% |

Server ini memakai tingkat Blocker, High, Medium, Low, Info. High dipakai sebagai padanan Critical.

## Hasil scan pertama (29/12/2026)

- Quality Gate: **Failed** (1 temuan High di new code)
- Coverage new code: 100%, duplikasi new code: 0.0%
- Total temuan: 11 (1 Security, 10 Maintainability), 3 High, 8 Medium, 0 Blocker

## Temuan High dan rencana perbaikan

| No | File | Baris | Tingkat | Jenis | Masalah | Rencana perbaikan |
|---|---|---|---|---|---|---|
| 1 | `app/shop/common.py` | 22 | High | Security | Aplikasi Flask dibuat tanpa proteksi CSRF | Review dulu: aplikasi belum memakai login atau cookie sesi, jadi risikonya diperkirakan rendah. Pilihan: pasang proteksi CSRF (atau cek header Origin) pada request POST, atau tandai Accepted di SonarQube dengan alasan tertulis |
| 2 | `app/shop/order.py` | 74 | High | Maintainability | Cognitive Complexity `create_app` 32, batas 15 | Pindahkan logika tiap route (buat, bayar, batal pesanan) ke fungsi terpisah |
| 3 | `app/shop/order.py` | 111 | High | Maintainability | Teks `"/internal/release"` ditulis 3 kali | Jadikan satu konstanta, misalnya `RELEASE_PATH` |

Status semua temuan: **Open**.

## Catatan coverage 0%

Setelah pytest dan sebelum scan, sesuaikan path di laporan coverage:

```bash
sed -i 's|<source>shop</source>|<source>app/shop</source>|' coverage.xml
```
