# Pipeline Jenkins (CI)

File `Jenkinsfile` menjalankan 3 stage utama:
1. **Checkout**: mengambil kode terbaru dari repository.
2. **Build**: membangun image Docker `stream-app:latest` dari `Dockerfile`.
3. **Unit Test**: menjalankan `pytest` dengan coverage (`coverage.xml`) menggunakan container `python:3.13-slim`.

## Catatan
- Setiap stage memiliki `post { failure }` untuk memudahkan pelacakan error.
- Pipeline dibatasi timeout 15 menit dan `disableConcurrentBuilds()`.
- Image dangling dibersihkan otomatis di tahap `post { always }`.