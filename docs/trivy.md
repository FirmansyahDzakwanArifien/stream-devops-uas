# Trivy: lapak-kampus

Pelengkap analisis SonarQube: Trivy memindai paket sistem operasi dan library di dalam image, yang tidak diperiksa SonarQube.

## Hasil sebelum perbaikan (31/12/2026)

Image `lapak-kampus` dari `develop`: **15 CVE** (0 Critical, 6 High, 6 Medium, 3 Low), semuanya di paket Alpine dan sudah punya versi perbaikan. Library Python tidak ada temuan.

| CVE | Paket | Severity |
|---|---|---|
| CVE-2026-124747 | busybox | High |
| CVE-2026-119586 | sqlite-libs | High |
| CVE-2026-154739 | sqlite-libs | High |
| CVE-2026-154740 | sqlite-libs | High |

## Perbaikan

Stage production di `Dockerfile` menjalankan `apk upgrade --no-cache` supaya paket dari base image ikut diperbarui.

## Hasil sesudah perbaikan

Pemindaian image hasil build dengan Dockerfile yang baru: **0 CVE**.

## Cara scan ulang

```bash
docker save lapak-kampus:<tag> -o image.tar
docker run --rm -v "$PWD:/out" aquasec/trivy:0.77.0 image --input /out/image.tar --scanners vuln
```
