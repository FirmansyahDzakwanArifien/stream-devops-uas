\# Konfigurasi GitHub Webhook \& Notifikasi Build Jenkins



Dokumen ini berisi panduan dan catatan konfigurasi untuk \*\*Issue #18\*\* pada proyek \*\*Lapak Kampus\*\*.



\## 1. Konfigurasi GitHub Webhook

Agar setiap `push` ke branch `develop` otomatis memicu build di Jenkins:

1\. Buka repository GitHub → \*\*Settings\*\* → \*\*Webhooks\*\* → \*\*Add webhook\*\*.

2\. Isi konfigurasi berikut:

&#x20;  - \*\*Payload URL:\*\* `https://jenkins-mercu.cyphera.my.id/github-webhook/`

&#x20;  - \*\*Content type:\*\* `application/json`

&#x20;  - \*\*Which events:\*\* Pilih \*Let me select individual events\* → centang \*\*Pushes\*\* dan \*\*Pull requests\*\*.

&#x20;  - \*\*Active:\*\* Centang.

3\. Di Jenkins, buka konfigurasi job `Pipeline 1` → aktifkan \*\*GitHub hook trigger for GITScm polling\*\*.



> \*\*Catatan Kendala Akses:\*\* Akun kolaborator tidak memiliki akses ke \*Settings → Webhooks\* di GitHub maupun menu \*Configure / Manage Jenkins\* di Jenkins, sehingga pemasangan webhook dan trigger memerlukan bantuan admin (Dzakwan / admin platform).



\## 2. Status Baseline Build Jenkins

Pada pengecekan awal build `#1` di job `Pipeline 1`, build gagal dengan pesan:

`ERROR: No flow definition, cannot run`

Hal ini terjadi karena `Jenkinsfile` belum terhubung ke job tersebut (sedang disiapkan pada Issue #17).



\## 3. Notifikasi Build ke Discord

Notifikasi build diarahkan ke channel `#notifikasi-ci` pada server Discord \*\*DevOps Lapak Kampus\*\* menggunakan Discord Webhook.



\### Penyimpanan Credentials (Admin Jenkins)

1\. Buka \*\*Manage Jenkins\*\* → \*\*Credentials\*\* → \*\*Global\*\*.

2\. Tambahkan credential baru dengan tipe \*\*Secret text\*\*:

&#x20;  - \*\*Secret:\*\* \*(isi dengan Discord Webhook URL)\*

&#x20;  - \*\*ID:\*\* `discord-webhook-url`



\### Integrasi ke `Jenkinsfile`

Tambahkan blok `post` berikut di dalam `pipeline { ... }` pada `Jenkinsfile`:



```groovy

post {

&#x20;   success {

&#x20;       withCredentials(\[string(credentialsId: 'discord-webhook-url', variable: 'DISCORD\_WEBHOOK')]) {

&#x20;           sh '''

&#x20;               curl -H "Content-Type: application/json" \\

&#x20;               -X POST \\

&#x20;               -d '{"content": "✅ \*\*\[Jenkins - Lapak Kampus]\*\* Build #'"${BUILD\_NUMBER}"' BERHASIL! (Branch: '"${BRANCH\_NAME}"')"}' \\

&#x20;               "$DISCORD\_WEBHOOK"

&#x20;           '''

&#x20;       }

&#x20;   }

&#x20;   failure {

&#x20;       withCredentials(\[string(credentialsId: 'discord-webhook-url', variable: 'DISCORD\_WEBHOOK')]) {

&#x20;           sh '''

&#x20;               curl -H "Content-Type: application/json" \\

&#x20;               -X POST \\

&#x20;               -d '{"content": "❌ \*\*\[Jenkins - Lapak Kampus]\*\* Build #'"${BUILD\_NUMBER}"' GAGAL! Cek Console Output: '"${BUILD\_URL}"'"}' \\

&#x20;               "$DISCORD\_WEBHOOK"

&#x20;           '''

&#x20;       }

&#x20;   }

}

