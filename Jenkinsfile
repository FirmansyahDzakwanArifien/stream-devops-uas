pipeline {
    agent any
        options {
            timeout(time: 15, unit: 'MINUTES')
                disableConcurrentBuilds()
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
                sh 'docker build -t stream-app:latest .'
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

        stage('Image Scan') {
            steps {
                sh 'docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v trivy-cache:/root/.cache aquasec/trivy:0.77.0 image --quiet --format json stream-app:latest > trivy.json'
            }
            post {
                success { archiveArtifacts artifacts: 'trivy.json' }
                failure { echo 'Image Scan gagal, cek log di atas.' }
            }
        }
        stage('Deploy Staging') {
            when { branch 'develop' }
            steps {
                withCredentials([file(credentialsId: 'lapak-vault-pass', variable: 'VAULT_FILE'),
                                 file(credentialsId: 'lapak-deploy-key', variable: 'KEY_FILE')]) {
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
        stage('Deploy Production') {
            when { branch 'develop' }
            steps {
                withCredentials([file(credentialsId: 'lapak-vault-pass', variable: 'VAULT_FILE'),
                                 file(credentialsId: 'lapak-deploy-key', variable: 'KEY_FILE')]) {
                    dir('ansible') {
                        sh '''
                            rm -rf .venv ../app/.venv ../app/.pytest_cache
                            ansible-playbook deploy.yml -i inventory/production \
                              --vault-password-file "$VAULT_FILE" \
                              -e deploy_env=production \
                              -e app_version="$(git rev-parse --short HEAD)" \
                              -e ansible_connection=ssh -e ansible_host="$PROD_HOST" -e ansible_user=cyphera \
                              -e ansible_ssh_private_key_file="$KEY_FILE" \
                              --ssh-common-args="-o StrictHostKeyChecking=accept-new"
                        '''
                    }
                }
            }
            post {
                failure { echo 'Deploy Production gagal, cek log di atas.' }
            }
        }
        stage('Health Check Production') {
            when { branch 'develop' }
            steps {
                sh '''
                    for attempt in 1 2 3; do
                      echo "Health check production percobaan $attempt dari 3"
                      if curl -fsS --max-time 10 "http://$PROD_HOST:8089/health"; then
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
            post {
                failure {
                    echo 'Health Check Production gagal, menyiapkan automatic rollback...'
                    script {
                        env.PROD_ROLLBACK_NEEDED = 'true'
                    }
                }
            }
        }
        stage('Automatic Rollback') {
            when {
                allOf {
                    branch 'develop'
                    expression { env.PROD_ROLLBACK_NEEDED == 'true' }
                }
            }
            steps {
                withCredentials([file(credentialsId: 'lapak-vault-pass', variable: 'VAULT_FILE'),
                                 file(credentialsId: 'lapak-deploy-key', variable: 'KEY_FILE')]) {
                    dir('ansible') {
                        sh '''
                            echo "Menjalankan rollback otomatis ke versi sebelumnya..."
                            ansible-playbook deploy.yml -i inventory/production \
                              --vault-password-file "$VAULT_FILE" \
                              -e deploy_env=production \
                              -e rollback=true \
                              -e ansible_connection=ssh -e ansible_host="$PROD_HOST" -e ansible_user=cyphera \
                              -e ansible_ssh_private_key_file="$KEY_FILE" \
                              --ssh-common-args="-o StrictHostKeyChecking=accept-new"
                        '''
                    }
                }
            }
        }
        stage('Cek Domain Publik') {
            when { branch 'develop' }
            steps {
                sh '''
                    curl -fsS --max-time 15 -I https://lapak-kampus.cyphera.my.id | head -n 1
                '''
            }
        }

    post {
        success {
            echo 'Build dan Unit Test BERHASIL!'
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