pipeline {
    agent any
    options {
        timeout(time: 30, unit: 'MINUTES')
        disableConcurrentBuilds()
        buildDiscarder(logRotator(artifactNumToKeepStr: '5'))
    }
    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
            post {
                failure {
                    echo 'Stage Checkout gagal, cek log di atas.'
                }
            }
        }

        stage('Build') {
            steps {
                // tag versi tidak boleh pindah kalau commit yang sama dibangun ulang: container yang
                // berjalan akan dikira versi lain, sehingga deploy tidak idempoten dan rollback gagal
                sh '''
                    docker build -t stream-app:latest .
                    VERSI="lapak-kampus:$(git rev-parse --short HEAD)"
                    docker image inspect "$VERSI" > /dev/null 2>&1 || docker tag stream-app:latest "$VERSI"
                '''
            }
            post {
                failure {
                    echo 'Stage Build gagal, cek log di atas.'
                }
            }
        }

        stage('Unit Test') {
            agent { docker { image 'python:3.13-slim'; reuseNode true } }
            environment { HOME = "${WORKSPACE}" }
            steps {
                dir('app') {
                    sh '''
                        python -m venv .venv && . .venv/bin/activate
                        pip install -q -r requirements-dev.txt
                        pytest --cov --cov-report=xml:../coverage.xml
                    '''
                }
            }
            post {
                failure { echo 'Unit Test gagal, cek log di atas.' }
            }
        }
        stage('SonarQube') {
            agent {
                docker {
                    image 'sonarsource/sonar-scanner-cli'
                    args '--network sonarqube-lab_sonarnet'
                    reuseNode true
                }
            }
            environment { SONAR_USER_HOME = "${WORKSPACE}/.sonar" }
            steps {
                sh "sed -i 's|<source>shop</source>|<source>app/shop</source>|' coverage.xml"
                withSonarQubeEnv('sonarqube') {
                    sh 'sonar-scanner -Dsonar.token="$SONAR_AUTH_TOKEN" -Dsonar.qualitygate.wait=true'
                }
            }
            post {
                failure { echo 'SonarQube / Quality Gate gagal, cek log di atas.' }
            }
        }

        stage('Image Scan') {
            steps {
                sh 'docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v trivy-cache:/root/.cache aquasec/trivy:0.77.0 image --quiet --format json stream-app:latest > trivy.json'
            }
            post {
                success { archiveArtifacts artifacts: 'trivy.json' }
                failure { echo 'Image Scan gagal, cek log di atas.' }
            }
        }
        stage('Archive') {
            steps {
                sh 'docker save stream-app:latest | gzip > lapak-kampus-image.tar.gz'
                archiveArtifacts artifacts: 'lapak-kampus-image.tar.gz, coverage.xml', fingerprint: true
            }
            post {
                failure { echo 'Stage Archive gagal, cek log di atas.' }
            }
        }

        stage('Deploy Staging') {
            when { anyOf { branch 'develop'; branch 'main' } }
            steps {
                withCredentials([file(credentialsId: 'lapak-vault-pass', variable: 'VAULT_FILE'),
                                 file(credentialsId: 'lapak-deploy-key', variable: 'KEY_FILE'),
                                 string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                    dir('ansible') {
                        sh '''
                            rm -rf .venv ../app/.venv ../app/.pytest_cache
                            ansible-playbook deploy.yml -i inventory/staging \
                              --vault-password-file "$VAULT_FILE" \
                              -e app_version="$(git rev-parse --short HEAD)" \
                              -e ansible_connection=ssh -e ansible_host="$STAGING_HOST" -e ansible_user=cyphera \
                              -e ansible_ssh_private_key_file="$KEY_FILE" \
                              --ssh-common-args="-o StrictHostKeyChecking=accept-new"
                        '''
                    }
                }
            }
            post {
                failure { echo 'Deploy Staging gagal, cek log di atas.' }
            }
        }

        stage('Health Check Staging') {
            when { anyOf { branch 'develop'; branch 'main' } }
            steps {
                sh '''
                    for attempt in 1 2 3; do
                      echo "Health check staging percobaan $attempt dari 3"
                      if curl -fsS --max-time 10 "http://$STAGING_HOST:8088/health"; then
                        echo "Staging sehat"
                        exit 0
                      fi
                      if [ "$attempt" -lt 3 ]; then
                        sleep 30
                      fi
                    done
                    echo "Staging gagal health check setelah 3 percobaan"
                    exit 1
                '''
            }
            post {
                failure { echo 'Health Check Staging gagal, cek log di atas.' }
            }
        }

        stage('Production Approval') {
            when { branch 'main' }
            steps {
                withCredentials([string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                    // gagal mengirim pesan tidak boleh menggagalkan rilis
                    sh '''
                        curl -sS -H "Content-Type: application/json" -X POST \
                        -d '{"content": "⏳ **[Jenkins - Lapak Kampus]** Build #'"${BUILD_NUMBER}"' menunggu approval production: '"${BUILD_URL}"'console"}' \
                        "$DISCORD_WEBHOOK" || true
                    '''
                }
                input(
                    message: 'Setujui deployment ke production?',
                    ok: 'Approve',
                    submitter: 'admin'
                )
            }
            post {
                failure { echo 'Production Approval ditolak atau dibatalkan.' }
            }
        }

        stage('Deploy & Verify Production') {
            when { branch 'main' }
            steps {
                script {
                    def prodFailed = false
                    try {
                        stage('Deploy Production') {
                            withCredentials([file(credentialsId: 'lapak-vault-pass', variable: 'VAULT_FILE'),
                                             file(credentialsId: 'lapak-deploy-key', variable: 'KEY_FILE'),
                                             string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                                dir('ansible') {
                                    sh '''
                                        rm -rf .venv ../app/.venv ../app/.pytest_cache
                                        ansible-playbook deploy.yml -i inventory/production \
                                          --vault-password-file "$VAULT_FILE" \
                                          -e deploy_env=production \
                                          -e app_version="$(git rev-parse --short HEAD)" \
                                          -e ansible_connection=ssh -e ansible_host="$PRODUCTION_HOST" -e ansible_user=cyphera \
                                          -e ansible_ssh_private_key_file="$KEY_FILE" \
                                          --ssh-common-args="-o StrictHostKeyChecking=accept-new"
                                    '''
                                }
                            }
                        }

                        stage('Health Check Production') {
                            sh '''
                                for attempt in 1 2 3; do
                                  echo "Health check production percobaan $attempt dari 3"
                                  if curl -fsS --max-time 10 "http://$PRODUCTION_HOST:8089/health"; then
                                    echo "Production sehat"
                                    exit 0
                                  fi
                                  if [ "$attempt" -lt 3 ]; then
                                    sleep 30
                                  fi
                                done
                                echo "Production gagal health check setelah 3 percobaan"
                                exit 1
                            '''
                        }
                    } catch (err) {
                        prodFailed = true
                        echo "Production gagal (${err.message}), menjalankan automatic rollback..."
                        stage('Rollback Production') {
                            withCredentials([file(credentialsId: 'lapak-vault-pass', variable: 'VAULT_FILE'),
                                             file(credentialsId: 'lapak-deploy-key', variable: 'KEY_FILE'),
                                             string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                                dir('ansible') {
                                    sh '''
                                        PREV_REF="$(ssh -i "$KEY_FILE" -o StrictHostKeyChecking=accept-new cyphera@"$PRODUCTION_HOST" 'cat ~/lapak/production/versi-sebelumnya 2>/dev/null || true' | tr -d '[:space:]')"
                                        if [ -z "$PREV_REF" ]; then
                                          echo "versi-sebelumnya kosong/tidak ditemukan di ~/lapak/production/versi-sebelumnya"
                                          exit 1
                                        fi
                                        PREV_VERSION="${PREV_REF##*:}"
                                        echo "Rollback ke versi sebelumnya: $PREV_VERSION"
                                        ansible-playbook deploy.yml -i inventory/production \
                                          --vault-password-file "$VAULT_FILE" \
                                          -e deploy_env=production \
                                          -e app_version="$PREV_VERSION" \
                                          -e ansible_connection=ssh -e ansible_host="$PRODUCTION_HOST" -e ansible_user=cyphera \
                                          -e ansible_ssh_private_key_file="$KEY_FILE" \
                                          --ssh-common-args="-o StrictHostKeyChecking=accept-new"
                                    '''
                                }
                            }
                        }
                        currentBuild.result = 'FAILURE'
                        error("Deployment production gagal dan rollback sudah dijalankan.")
                    }
                }
            }
            post {
                failure { echo 'Deploy & Verify Production gagal, cek hasil rollback di log.' }
            }
        }

        stage('Cek Domain Publik') {
            when { branch 'main' }
            steps {
                sh '''
                    curl -fsS --max-time 15 -I https://lapak-kampus.cyphera.my.id | head -n 1
                '''
            }
            post {
                failure { echo 'Cek Domain Publik gagal.' }
            }
        }
    }

    post {
        success {
            echo 'Pipeline BERHASIL!'
            withCredentials([string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                sh '''
                    curl -H "Content-Type: application/json" -X POST \
                    -d '{"content": "✅ **[Jenkins - Lapak Kampus]** Build #'"${BUILD_NUMBER}"' BERHASIL! (Branch: '"${BRANCH_NAME}"')"}' \
                    "$DISCORD_WEBHOOK"
                '''
            }
        }
        failure {
            echo 'Pipeline gagal, silakan cek stage yang error.'
            withCredentials([string(credentialsId: 'discord-webhook-url', variable: 'DISCORD_WEBHOOK')]) {
                sh '''
                    curl -H "Content-Type: application/json" -X POST \
                    -d '{"content": "❌ **[Jenkins - Lapak Kampus]** Build #'"${BUILD_NUMBER}"' GAGAL! Cek Console Output: '"${BUILD_URL}"'"}' \
                    "$DISCORD_WEBHOOK"
                '''
            }
        }
        always {
            sh 'docker image prune -f || true'
            echo 'Cleanup workspace dan image dangling selesai.'
        }
    }
}
