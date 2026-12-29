# Rancangan Deploy Staging

Dokumen ini merancang stage Deploy Staging dan Health Check Staging
untuk pipeline CD Lapak Kampus.

## Prasyarat

- Jenkins berjalan di server yang sama dengan staging.
- File kata sandi Ansible Vault tersedia di `~/.lapak-vault-pass`.
- File kata sandi Vault tidak disimpan di repository.
- Inventory yang dipakai adalah `ansible/inventory/staging`.
- Port staging adalah `8088`.
- Versi aplikasi memakai short commit hash, misalnya `abc123`.

## Alur

```text
Jenkins Deploy Staging
  -> Ansible menjalankan deploy.yml
  -> Docker Compose menyalakan stack staging
  -> Compose menunggu db, app, order, nginx, dan prometheus healthy
  -> Jenkins Health Check Staging
  -> curl http://127.0.0.1:8088/health
  -> Nginx meneruskan request ke app:8000/health
```

Healthcheck internal Compose memeriksa container secara langsung.
Health check Jenkins memeriksa jalur eksternal lewat Nginx dan port
staging, sehingga masalah routing atau port juga terdeteksi.

## Stage Jenkins

```groovy
stage('Deploy Staging') {
    steps {
        script {
            env.APP_VERSION = sh(
                script: 'git rev-parse --short HEAD',
                returnStdout: true
            ).trim()
        }

        dir('ansible') {
            sh '''
                ansible-playbook deploy.yml \
                  -i inventory/staging \
                  --vault-password-file "$HOME/.lapak-vault-pass" \
                  -e app_version="$APP_VERSION"
            '''
        }
    }
}

stage('Health Check Staging') {
    steps {
        sh '''
            for attempt in 1 2 3; do
              echo "Health check staging percobaan $attempt dari 3"

              if curl -fsS --max-time 10 http://127.0.0.1:8088/health; then
                echo "Staging sehat"
                exit 0
              fi

              if [ "$attempt" -lt 3 ]; then
                echo "Belum sehat, tunggu 30 detik"
                sleep 30
              fi
            done

            echo "Staging gagal health check setelah 3 percobaan"
            exit 1
        '''
    }
}
```

## Perilaku kegagalan

- Bila stage Deploy Staging gagal, stage Health Check Staging tidak
  dijalankan dan pipeline dinyatakan gagal.
- Bila endpoint `/health` belum merespons sukses, health check
  diulang sampai tiga percobaan dengan jeda 30 detik.
- Bila tiga percobaan gagal, pipeline dinyatakan gagal.
- Pemeriksaan lanjutan dilakukan dengan `docker compose ps` dan
  `docker compose logs` pada folder stack staging.
- Rollback memakai versi sebelumnya yang dicatat `deploy.yml` di
  berkas `versi-sebelumnya`.

## Bukti untuk laporan

## Bukti uji lokal

Pada 29 Desember 2026, stack dijalankan secara lokal untuk
memverifikasi endpoint health check eksternal:

```powershell
docker compose up -d --build
docker compose ps
curl.exe -i http://localhost:8088/health
```

Hasilnya, service `app`, `order`, `db`, `nginx`, dan
`prometheus` berstatus healthy. Endpoint `/health` mengembalikan
HTTP 200 dengan isi:

```json
{"env":"staging","service":"app","status":"ok","version":"dev"}
```

Uji lokal ini membuktikan route Nginx dan endpoint `/health`
berjalan. Pipeline Jenkins tetap belum dijalankan karena
Jenkinsfile belum tersedia.

## Bukti untuk laporan

- Screenshot stage Deploy Staging dan Health Check Staging di Jenkins.
- Log perintah Ansible yang menunjukkan playbook selesai tanpa gagal.
- Output `curl http://127.0.0.1:8088/health`.
- Output `docker compose ps` yang menunjukkan service healthy.