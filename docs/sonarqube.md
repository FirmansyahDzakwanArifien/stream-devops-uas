# SonarQube: lapak-kampus

## Cara scan

Di sini aku jelasin cara aku scan proyek ini. Aku pakai SonarScanner CLI lewat Docker (di WSL), dari branch `develop`.
Server yang aku pakai: https://sonarqube-mercu.cyphera.my.id (project key `lapak-kampus`).

1. Pertama, aku ambil dulu kode terbaru

```bash
cd stream-devops-uas
git switch develop && git pull
```

2. Lalu aku jalankan unit test, sekalian bikin laporan coverage

```bash
docker run --rm -v "$PWD:/src" -w /src/app python:3.13 sh -c "pip install -r requirements-dev.txt && pytest --cov --cov-report=xml:../coverage.xml"
```

3. Terakhir, aku jalankan scan (token aku ganti jadi `<TOKEN>`)

```bash
docker run --rm -e SONAR_HOST_URL="https://sonarqube-mercu.cyphera.my.id" -e SONAR_TOKEN="<TOKEN>" -v "$PWD:/usr/src" sonarsource/sonar-scanner-cli
```
<img width="1600" height="732" alt="A-terminal-scan" src="https://github.com/user-attachments/assets/211b62fc-9562-4921-a8e7-125f0a6a4759" />

## Quality Gate: Secure Code Quality (New Code)

Ini syarat Quality Gate yang aku pasang, sesuai ketentuan UAS:

| Syarat | Batas lulus |
|---|---|
| Coverage | minimal 70% |
| Duplicated Lines | maksimal 14,9% |
| Blocker Severity Issues | 0 |
| High Severity Issues | 0 |
| Security Hotspots Reviewed | 100% |

Server ini pakai tingkat Blocker, High, Medium, Low, dan Info, jadi aku pakai High sebagai padanan Critical.

<img width="1586" height="585" alt="image" src="https://github.com/user-attachments/assets/ddda8c60-b72d-4925-b44d-409855236e4c" />

## Hasil scan pertama (29/12/2026)

Waktu pertama kali aku scan, hasilnya begini:

- Quality Gate: **Failed** (1 temuan High di new code)
- Coverage new code: 100%, duplikasi new code: 0.0%
- Total temuan: 11 (1 Security, 10 Maintainability), 3 High, 8 Medium, 0 Blocker

<img width="1586" height="592" alt="image" src="https://github.com/user-attachments/assets/cfbc52a9-e651-4b22-84b5-fab0a40574ca" />

<img width="1586" height="647" alt="image" src="https://github.com/user-attachments/assets/364425ac-bed4-423e-9128-6dc3627ab5c6" />

## Temuan High dan rencana perbaikan

Aku catat 3 temuan High beserta rencana perbaikannya:

| No | File | Baris | Tingkat | Jenis | Masalah | Rencana perbaikan |
|---|---|---|---|---|---|---|
| 1 | `app/shop/common.py` | 22 | High | Security | Aplikasi Flask dibuat tanpa proteksi CSRF | Dibahas dulu dengan tim |
| 2 | `app/shop/order.py` | 74 | High | Maintainability | Cognitive Complexity `create_app` 32, batas 15 | Pindahkan logika tiap route (buat, bayar, batal pesanan) ke fungsi terpisah |
| 3 | `app/shop/order.py` | 111 | High | Maintainability | Teks `"/internal/release"` ditulis 3 kali | Jadikan satu konstanta `RELEASE_PATH` |

Temuan 2 dan 3 sudah aku perbaiki di PR #44. Temuan 1 (CSRF) masih **Open**.

## Catatan coverage 0%

Aku sempat dapat coverage 0%, karena path di laporan tertulis `shop`, padahal seharusnya `app/shop`. Jadi setelah pytest dan sebelum scan, aku sesuaikan dulu:

```bash
sed -i 's|<source>shop</source>|<source>app/shop</source>|' coverage.xml
```

## SonarQube di Jenkins

Aku menambahkan stage `SonarQube` setelah `Unit Test`. Alurnya kurang lebih begini:

1. Aku sesuaikan dulu path di `coverage.xml` ke `app/shop`, biar coverage-nya kebaca.
2. Lalu `sonar-scanner` mengirim hasil analisis ke server SonarQube.
3. Karena aku pakai `sonar.qualitygate.wait=true`, scanner menunggu hasil Quality Gate. Kalau nggak lolos, pipeline otomatis berhenti.

## Bukti Quality Gate gagal (PR #47, tidak dimerge)

Di percobaan ini aku sengaja menambahkan kode tanpa unit test. Hasilnya coverage new code turun jadi 56.7% (minimal 70%), jadi Quality Gate gagal dan stage setelahnya tidak dijalankan.

Ini tampilan Stage View di Jenkins yang aku ambil:

<img width="1800" height="586" alt="image" src="https://github.com/user-attachments/assets/9b4e9013-cb83-4ab6-957d-44f929b426b2" />

Di Console Output, aku cek status gate-nya:

<img width="1270" height="660" alt="image" src="https://github.com/user-attachments/assets/5dff22f2-3fbd-485e-a6a8-e4fe94d5f5c9" />

Lalu ini Overview di SonarQube:

<img width="1905" height="672" alt="image" src="https://github.com/user-attachments/assets/d0a5041c-0fc1-4fd8-b8a1-a188329a6bc7" />
