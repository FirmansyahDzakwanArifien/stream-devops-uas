# Alur kerja

## Branch (GitFlow)

| Branch | Fungsi |
| --- | --- |
| `main` | siap produksi |
| `develop` | integrasi |
| `feature/<nomor-issue>-<nama>` | fitur baru, dari `develop` |
| `release/<versi>` | persiapan rilis, dari `develop`, masuk ke `main` |
| `hotfix/<nomor-issue>-<nama>` | perbaikan darurat, dari `main` |

## Langkah

1. Ambil satu issue dan tetapkan dirimu sebagai assignee.
2. `git switch develop && git pull && git switch -c feature/12-nama-singkat`
3. Commit kecil dan bermakna, contoh: `feat: tambah endpoint /health`. Tiap anggota minimal 5 commit (bukan merge commit).
4. Buka Pull Request ke `develop`, tulis `Closes #12`.
5. Tunggu review dan persetujuan reviewer utama, lalu merge.

Direct push anggota ke `main` dan `develop` ditolak; semua perubahan lewat Pull Request.

## Rilis

Alurnya `feature/*` → `develop` → `release/*` → `main`. Branch fitur tidak pernah di-PR langsung ke `main`.

1. Setelah integrasi selesai (target 4-5 Januari), buat `release/1.0` dari `develop`.
2. Di branch rilis hanya ada perbaikan kecil, tanpa fitur baru.
3. Buka Pull Request dari `release/1.0` ke `main`, merge, lalu beri tag `v1.0`.
4. Kalau ada perbaikan di branch rilis, gabungkan juga ke `develop`.

`hotfix/*` dibuat dari `main`, lalu di-PR ke `main` dan `develop`.

## Aturan

- Jangan commit password, token, atau berkas `.env`. Nilai rahasia masuk Ansible Vault.
- Sertakan bukti (screenshot atau log) di PR untuk bahan laporan.
