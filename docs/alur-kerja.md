# Alur kerja

## Branch (GitFlow)

| Branch | Fungsi |
| --- | --- |
| `main` | siap produksi |
| `develop` | integrasi |
| `feature/<nomor-issue>-<nama>` | fitur baru, dari `develop` |
| `hotfix/<nomor-issue>-<nama>` | perbaikan darurat, dari `main` |

## Langkah

1. Ambil satu issue dan tetapkan dirimu sebagai assignee.
2. `git switch develop && git pull && git switch -c feature/12-nama-singkat`
3. Commit kecil dan bermakna, contoh: `feat: tambah endpoint /health`. Tiap anggota minimal 5 commit (bukan merge commit).
4. Buka Pull Request ke `develop`, tulis `Closes #12`.
5. Tunggu review dan persetujuan reviewer utama, lalu merge.

Direct push ke `main` dan `develop` ditolak.

## Aturan

- Jangan commit password, token, atau berkas `.env`. Nilai rahasia masuk Ansible Vault.
- Sertakan bukti (screenshot atau log) di PR untuk bahan laporan.
