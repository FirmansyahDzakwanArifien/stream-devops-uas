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