# SonarQube: lapak-kampus

## 1. Proses Pemindaian (Scanning)

Pada project UAS DevSecOps ini, aku menggunakan **SonarScanner CLI melalui Docker** yang dijalankan di WSL. Pemindaian dilakukan dari branch `develop` dengan konfigurasi berikut:

- **SonarQube Server:** https://sonarqube-mercu.cyphera.my.id
- **Project Key:** `lapak-kampus`
- **Scanner:** SonarScanner CLI (Docker)

### Langkah-langkah Scanning

**1. Mengambil kode terbaru**

Pertama, aku memastikan kode yang digunakan merupakan versi terbaru dari branch `develop`.

\```bash
cd stream-devops-uas
git switch develop && git pull
\```

**2. Menjalankan unit test dan membuat laporan coverage**

Selanjutnya, aku menjalankan unit test menggunakan `pytest` sekaligus menghasilkan laporan coverage dalam format XML.

\```bash
docker run --rm -v "$PWD:/src" -w /src/app python:3.13 sh -c "pip install -r requirements-dev.txt && pytest --cov --cov-report=xml:../coverage.xml"
\```

**3. Menjalankan SonarScanner**

Setelah laporan coverage berhasil dibuat, aku menjalankan SonarScanner untuk mengirimkan hasil analisis ke server SonarQube. Token autentikasi disamarkan menjadi `<TOKEN>`.

\```bash
docker run --rm \
  -e SONAR_HOST_URL="https://sonarqube-mercu.cyphera.my.id" \
  -e SONAR_TOKEN="<TOKEN>" \
  -v "$PWD:/usr/src" \
  sonarsource/sonar-scanner-cli
\```

![Hasil pemindaian SonarScanner](https://github.com/user-attachments/assets/211b62fc-9562-4921-a8e7-125f0a6a4759)

## 2. Konfigurasi Quality Gate

### Secure Code Quality (New Code)

Aku membuat Quality Gate bernama **Secure Code Quality (New Code)** dengan kriteria yang disesuaikan dengan ketentuan UAS.

| Metrik | Batas kelulusan |
|---|---:|
| Coverage | Minimal 70% |
| Duplicated Lines | Maksimal 14,9% |
| Blocker Severity Issues | 0 |
| High Severity Issues | 0 |
| Security Hotspots Reviewed | 100% |

Server SonarQube yang digunakan memiliki tingkat severity Blocker, High, Medium, Low, dan Info. Oleh karena itu, tingkat **High digunakan sebagai padanan Critical** dalam kriteria penilaian yang diterapkan.

![Konfigurasi Quality Gate](https://github.com/user-attachments/assets/ddda8c60-b72d-4925-b44d-409855236e4c)

## 3. Hasil Pemindaian Pertama (29/12/2026)

Pada pemindaian pertama, hasil analisis menunjukkan bahwa Quality Gate belum berhasil dilewati.

Ringkasan hasil pemindaian:

- **Quality Gate:** Failed (terdapat 1 temuan High pada New Code).
- **Coverage New Code:** 100%.
- **Duplicated Lines New Code:** 0,0%.
- **Total Issues:** 11.
  - Security: 1.
  - Maintainability: 10.
- **Severity:** 3 High, 8 Medium, dan 0 Blocker.

![Hasil Quality Gate pertama](https://github.com/user-attachments/assets/cfbc52a9-e651-4b22-84b5-fab0a40574ca)

![Detail hasil analisis SonarQube](https://github.com/user-attachments/assets/364425ac-bed4-423e-9128-6dc3627ab5c6)

## 4. Temuan High dan Rencana Perbaikan

Dari hasil pemindaian, terdapat tiga temuan dengan tingkat severity High yang perlu diperhatikan.

| No. | File | Baris | Jenis | Masalah | Rencana perbaikan |
|---|---|---:|---|---|---|
| 1 | `app/shop/common.py` | 22 | Security | Aplikasi Flask dibuat tanpa proteksi CSRF. | Dibahas terlebih dahulu dengan tim. |
| 2 | `app/shop/order.py` | 74 | Maintainability | Cognitive Complexity pada `create_app` mencapai 32, melebihi batas 15. | Memisahkan logika setiap route (buat, bayar, dan batalkan pesanan) ke fungsi tersendiri. |
| 3 | `app/shop/order.py` | 111 | Maintainability | Teks `"/internal/release"` ditulis sebanyak tiga kali. | Menggunakan konstanta `RELEASE_PATH` agar tidak terjadi pengulangan. |

**Status perbaikan:**

- Temuan nomor 2 dan 3 sudah diperbaiki melalui PR #44.
- Temuan nomor 1 terkait CSRF masih berstatus **Open** dan belum diselesaikan.

## 5. Penyesuaian Path Coverage

Saat proses scanning, aku sempat mengalami masalah ketika hasil coverage terbaca 0%. Setelah diperiksa, penyebabnya adalah ketidaksesuaian path pada laporan `coverage.xml`.

Path yang tercatat adalah `shop`, sedangkan direktori sumber kode yang benar adalah `app/shop`.

Untuk mengatasinya, aku menyesuaikan bagian `<source>` pada `coverage.xml` menggunakan perintah berikut sebelum menjalankan SonarScanner:

\```bash
sed -i 's|<source>shop</source>|<source>app/shop</source>|' coverage.xml
\```

Dengan penyesuaian tersebut, SonarQube dapat membaca lokasi source code dan menghubungkannya dengan laporan coverage secara tepat.

## 6. Integrasi SonarQube dengan Jenkins

Aku juga menambahkan stage **SonarQube** pada Jenkins Pipeline setelah stage **Unit Test**.

Secara umum, proses integrasinya berjalan melalui tahapan berikut:

1. **Penyesuaian Coverage:** Path pada `coverage.xml` disesuaikan menjadi `app/shop` agar laporan coverage dapat dibaca dengan benar.
2. **SonarQube Scanning:** `sonar-scanner` menjalankan analisis kode dan mengirimkan hasilnya ke server SonarQube.
3. **Quality Gate Validation:** Dengan konfigurasi `sonar.qualitygate.wait=true`, scanner menunggu hasil evaluasi Quality Gate.
4. **Pipeline Validation:** Jika Quality Gate gagal, pipeline dihentikan sehingga stage berikutnya tidak dijalankan.

## 7. Bukti Quality Gate Gagal (PR #47)

Untuk menguji integrasi Quality Gate dengan Jenkins, aku melakukan percobaan dengan sengaja menambahkan kode baru tanpa unit test.

Hasilnya, nilai Coverage New Code turun menjadi **56,7%**, sedangkan batas minimal yang ditetapkan adalah 70%. Akibatnya, Quality Gate berstatus **Failed**.

PR #47 digunakan sebagai percobaan pengujian dan tidak di-merge ke branch utama.

### 7.1. Jenkins Stage View

Berikut tampilan Stage View Jenkins yang menunjukkan kegagalan pipeline setelah proses validasi Quality Gate.

![Jenkins Stage View](https://github.com/user-attachments/assets/9b4e9013-cb83-4ab6-957d-44f929b426b2)

### 7.2. Jenkins Console Output

Pada Console Output, aku memeriksa hasil eksekusi scanner dan memastikan bahwa kegagalan pipeline disebabkan oleh Quality Gate yang tidak terpenuhi.

![Jenkins Console Output](https://github.com/user-attachments/assets/5dff22f2-3fbd-485e-a6a8-e4fe94d5f5c9)

### 7.3. SonarQube Overview

Berikut tampilan Overview pada SonarQube yang menunjukkan hasil analisis kode dari percobaan PR #47, termasuk nilai coverage yang berada di bawah batas kelulusan.

![SonarQube Overview](https://github.com/user-attachments/assets/d0a5041c-0fc1-4fd8-b8a1-a188329a6bc7)

---
