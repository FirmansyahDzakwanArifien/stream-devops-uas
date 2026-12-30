\# Production Approval dan Automatic Rollback



\## 1. Tujuan



Dokumentasi ini menjelaskan rancangan proses Continuous Deployment (CD) ke environment production pada aplikasi Lapak Kampus.



Proses deployment dilakukan melalui Jenkins dengan persetujuan manual sebelum aplikasi diperbarui. Apabila deployment gagal atau aplikasi tidak lolos health check, Jenkins akan menjalankan rollback secara otomatis ke versi aplikasi sebelumnya.



\## 2. Konfigurasi Production



Environment staging dan production menggunakan server yang sama dengan port berbeda.



| Komponen | Konfigurasi |

|---|---|

| Server | IP private server kelompok |

| Staging | Port 8088 |

| Production | Port 8089 |

| Environment | production |

| Database | lapak\_production |

| Inventory | ansible/inventory/production |

| Playbook | ansible/deploy.yml |



File `ansible/inventory/production/hosts.yml` tetap menggunakan `ansible\_connection: local` sesuai kesepakatan tim.



Pada pipeline Jenkins, konfigurasi koneksi akan ditimpa menjadi SSH agar deployment dijalankan menuju server production.



\## 3. Jenkins Credentials



Jenkins menggunakan dua credential:



\- `lapak-deploy-key`: SSH private key untuk mengakses server.

\- `lapak-vault-pass`: Secret file untuk membuka Ansible Vault.



Credential digunakan melalui mekanisme `withCredentials` dan tidak disimpan dalam repository.



\## 4. Alur Production Deployment



Urutan proses deployment adalah:



1\. Jenkins menyelesaikan proses CI dan deployment staging.

2\. Jenkins meminta persetujuan manual melalui Production Approval.

3\. Setelah disetujui, Jenkins membaca image production yang sedang berjalan.

4\. Jenkins menyimpan identitas image tersebut sebagai versi sebelumnya.

5\. Jenkins menjalankan Ansible `deploy.yml` menggunakan versi aplikasi terbaru.

6\. Jenkins melakukan health check melalui endpoint production.

7\. Jika health check berhasil, deployment dinyatakan berhasil.

8\. Jika deployment atau health check gagal, Jenkins menjalankan automatic rollback.



\## 5. Production Approval



Production Approval menggunakan Jenkins `input` step.



Pipeline akan berhenti sementara dan menunggu persetujuan dari PIC kelompok sebelum melanjutkan deployment production.



Contoh stage:



```groovy

stage('Production Approval') {

&#x20;   steps {

&#x20;       input(

&#x20;           message: 'Apakah Anda menyetujui deployment ke production?',

&#x20;           ok: 'Approve',

&#x20;           submitter: 'admin'

&#x20;       )

&#x20;   }

}

```



\## 6. Production Deployment



Deployment production menggunakan Ansible playbook `deploy.yml` dengan inventory production.



Koneksi SSH diberikan melalui Jenkins Credentials `lapak-deploy-key`, sedangkan password Ansible Vault menggunakan `lapak-vault-pass`.



Versi aplikasi menggunakan short commit hash Git agar setiap deployment dapat diidentifikasi.



Contoh perintah Ansible:



```bash

ansible-playbook deploy.yml \\

&#x20; -i inventory/production \\

&#x20; -e deploy\_env=production \\

&#x20; -e app\_version="$APP\_VERSION"

```



Pada Jenkins, koneksi Ansible akan menggunakan SSH dengan parameter host, user, dan private key yang disediakan melalui konfigurasi pipeline.



\## 7. Production Health Check



Setelah deployment, Jenkins memeriksa endpoint:



`http://IP-SERVER:8089/health`



Pemeriksaan dilakukan maksimal tiga kali dengan jeda 30 detik di antara percobaan.



Ketentuan:

\- HTTP 200 berarti aplikasi sehat.

\- Jika percobaan pertama gagal, Jenkins menunggu 30 detik.

\- Jika percobaan kedua gagal, Jenkins menunggu 30 detik.

\- Jika percobaan ketiga gagal, health check dinyatakan gagal.



Kegagalan health check akan memicu automatic rollback.



\## 8. Automatic Rollback



Rollback bertujuan mengembalikan aplikasi ke versi yang sebelumnya berjalan apabila deployment production gagal.



Sebelum deployment dimulai, Jenkins harus membaca dan menyimpan identitas image aplikasi production yang sedang aktif.



Contoh:



\- Versi sebelumnya: `abc123`

\- Versi baru: `def456`



Jika versi `def456` gagal melewati health check, Jenkins menjalankan kembali Ansible menggunakan versi `abc123`.



Rollback juga harus dijalankan apabila proses deployment Ansible mengalami kegagalan setelah perubahan production dimulai.



Versi sebelumnya harus diamankan sebelum deployment, sehingga tidak bergantung pada pencatatan versi yang dilakukan setelah deployment selesai.



Setelah rollback, Jenkins melakukan pemeriksaan health check kembali untuk memastikan aplikasi versi sebelumnya berhasil dipulihkan.



\## 9. Kriteria Keberhasilan



Implementasi dinyatakan berhasil apabila:



1\. Jenkins meminta persetujuan manual sebelum deployment production.

2\. Deployment menggunakan koneksi SSH dan Ansible Vault melalui Jenkins Credentials.

3\. Aplikasi production berjalan pada port 8089.

4\. Health check dilakukan maksimal tiga kali dengan jeda 30 detik.

5\. Deployment yang gagal memicu rollback otomatis.

6\. Rollback mengembalikan image ke versi sebelumnya.

7\. Aplikasi kembali sehat setelah rollback.



\## 10. Bukti Implementasi



Bukti yang perlu dikumpulkan:



\- Screenshot Jenkins Production Approval.

\- Screenshot stage Deploy Production.

\- Screenshot log Production Health Check.

\- Screenshot log Automatic Rollback.

\- Bukti versi aplikasi sebelum dan sesudah rollback.

\- Bukti endpoint production mengembalikan HTTP 200.


## Pembaruan Konfigurasi & Kendala Pipeline (30 Des 2026)

### 1. Spesifikasi Deployment Production
- **Staging:** port `8088`
- **Production:** port `8089` (satu server dengan staging)
- **Credentials Jenkins:** `lapak-deploy-key` dan `lapak-vault-pass`
- **Domain publik:** `https://lapak-kampus.cyphera.my.id`

### 2. Alur Stage Production (Menunggu Merge Staging)
1. **Production Approval** (`input` step manual)
2. **Deploy Production** (target port `8089`)
3. **Health Check Production** (3x percobaan, jeda 30 detik) + **Automatic Rollback** jika gagal
4. **Cek Domain Publik** (`lapak-kampus.cyphera.my.id`)

### 3. Kendala Multibranch Pipeline Jenkins
- Job `lapak-kampus` dikelola lewat *Configuration as Code* (JCasC).
- Jenkins hanya membangun `main`, `develop`, `release`, dan Pull Request, sehingga branch `feature/20-rollback-ridho` tidak muncul sebelum PR dibuka.
- Menu `Configure` tidak diberikan ke akun mahasiswa.
- Perubahan `Jenkinsfile` menunggu *stage staging* selesai di-merge ke `develop` agar tidak bentrok.

## Skenario Uji Rollback & Bukti UAS
- **Simulasi gagal:** hentikan/rusakkan health check port `8089` atau pakai tag image salah saat uji.
- **Hasil yang diharapkan:** health check gagal setelah 3x percobaan (jeda 30 detik), memicu rollback otomatis ke versi sebelumnya, dan tercatat di log.
- **Bukti yang perlu disimpan:** screenshot log indexing Jenkins, hasil run PR ke `develop`, respons `https://lapak-kampus.cyphera.my.id`, dan catatan tanpa kredensial plaintext.
