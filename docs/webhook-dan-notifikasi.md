# Konfigurasi GitHub Webhook & Notifikasi Build Jenkins

Dokumen ini berisi panduan dan catatan konfigurasi untuk **Issue #18** pada proyek **Lapak Kampus**.

## 1. Konfigurasi GitHub Webhook
Agar setiap `push` ke branch `develop` otomatis memicu build di Jenkins:
1. Buka repository GitHub → **Settings** → **Webhooks** → **Add webhook**.
2. Isi konfigurasi berikut:
   - **Payload URL:** `https://jenkins-mercu.cyphera.my.id/github-webhook/`
   - **Content type:** `application/json`
   - **Which events:** Pilih *Let me select individual events* → centang **Pushes** dan **Pull requests**.
   - **Secret:** isi dengan secret yang sama dengan credential `github-webhook-secret` di Jenkins.
   - **Active:** Centang.
3. Di Jenkins dipakai job `lapak-kampus` (Multibranch Pipeline). Push dan Pull Request dari branch repo ini diterima otomatis lewat webhook, tanpa perlu mencentang trigger. PR dari fork tidak dibangun.

> **Status Konfigurasi:** GitHub Webhook dan job Jenkins sudah disiapkan oleh admin (Dzakwan). Build baru berjalan setelah `Jenkinsfile` ada di repo.

## 2. Status Baseline Build Jenkins
Pada pengecekan awal build `#1` di job `Pipeline 1`, build gagal dengan pesan:
`ERROR: No flow definition, cannot run`
Hal ini terjadi karena `Jenkinsfile` belum terhubung ke job tersebut (sedang disiapkan pada Issue #17).

## 3. Notifikasi Build ke Discord
Notifikasi build diarahkan ke channel `#notifikasi-ci` pada server Discord **DevOps Lapak Kampus** menggunakan Discord Webhook.

Uji notifikasi sejauh ini dikirim manual, belum dari build Jenkins.

### Penyimpanan Credentials (Admin Jenkins)
Jenkins di server ini dikelola lewat Configuration as Code, jadi credential ditambahkan di konfigurasinya. Credential yang dibuat lewat menu bisa hilang saat Jenkins dimuat ulang. Di Jenkins biasa, langkahnya:

1. Buka **Manage Jenkins** → **Credentials** → **Global**.
2. Tambahkan credential baru dengan tipe **Secret text**:
   - **Secret:** *(isi dengan Discord Webhook URL)*
   - **ID:** `discord-webhook-url`

> **Status Credentials:** Credential `discord-webhook-url` sudah terpasang di Jenkins.

### Integrasi ke `Jenkinsfile`
Tambahkan blok `post` berikut di dalam `pipeline { ... }` pada `Jenkinsfile`:

```groovy
post {
    success {
        withCredentials([string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
            sh '''
                curl -H "Content-Type: application/json" -X POST \
                -d '{"content": "✅ **[Jenkins - Lapak Kampus]** Build #'"${BUILD_NUMBER}"' BERHASIL! (Branch: '"${BRANCH_NAME}"')"}' \
                "$DISCORD_WEBHOOK"
            '''
        }
    }
    failure {
        withCredentials([string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
            sh '''
                curl -H "Content-Type: application/json" -X POST \
                -d '{"content": "❌ **[Jenkins - Lapak Kampus]** Build #'"${BUILD_NUMBER}"' GAGAL! Cek Console Output: '"${BUILD_URL}"'"}' \
                "$DISCORD_WEBHOOK"
            '''
        }
    }
}

```
## Hasil Verifikasi Akhir

- **GitHub Webhook → Jenkins:** Terverifikasi melalui build otomatis pada `develop` (Build `#5`) dan PR `#34`.
- **Notifikasi Discord (`#notifikasi-ci`):** Terverifikasi melalui blok `post` pada `Jenkinsfile` menggunakan credential `discord-webhook-url` (pesan `✅ [Jenkins - Lapak Kampus] Build #1 BERHASIL! (Branch: PR-34)` berhasil terkirim otomatis).
- **Status PR & Issue:** PR `#28` (dokumentasi), PR `#30` (`Jenkinsfile`), dan PR `#34` (integrasi blok `post` Discord) telah di-merge ke `develop`; Issue `#18` ditutup.

### Bukti Notifikasi Discord
![Bukti Notifikasi Discord CI](assets/bukti-discord-ci.png)

## Notifikasi menunggu approval

Sebelum stage Production Approval berhenti, pipeline mengirim pesan ke Discord berisi link build. Approval tetap dilakukan di Jenkins lewat `input` step oleh `admin`.
