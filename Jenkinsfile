pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build') {
            steps {
                sh 'docker build -t stream-app:latest .'
            }
        }

        stage('Unit Test') {
            steps {
                sh 'docker run --rm stream-app:latest python -m unittest discover -s app'
            }
        }
    }

    post {
        success {
            echo 'Build dan Unit Test BERHASIL!'
        }
        failure {
            echo 'Build atau Unit Test GAGAL, cek log di atas.'
        }
    }
}