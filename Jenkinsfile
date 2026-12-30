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
    }

    post {
        success {
            echo 'Build dan Unit Test BERHASIL!'
        }
        failure {
            echo 'Pipeline gagal, silakan cek stage yang error.'
        }
    }

    always {
            sh 'docker image prune -f || true'
            echo 'Cleanup workspace dan image dangling selesai.'
        }
}