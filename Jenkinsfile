pipeline {
    agent any

    options {
        disableConcurrentBuilds()
    }

    environment {
        PATH = "/Library/Frameworks/Python.framework/Versions/3.14/bin:/opt/homebrew/bin:/usr/local/bin:${env.PATH}"
    }

    parameters {
        string(name: 'REPO_URL',
            defaultValue: 'https://github.com/wokie1/cicd-demo-app.git')
        string(name: 'GIT_BRANCH', defaultValue: 'master')
        booleanParam(name: 'RUN_TESTS', defaultValue: true)
        booleanParam(name: 'DEPLOY', defaultValue: false)
        string(name: 'APP_PORT', defaultValue: '18081')
    }

    stages {
        stage('Checkout') {
            steps {
                deleteDir()

                script {
                    if (!params.REPO_URL.trim() ||
                        !params.GIT_BRANCH.trim()) {
                        error('REPO_URL и GIT_BRANCH не должны быть пустыми')
                    }
                }

                git url: params.REPO_URL.trim(),
                    branch: params.GIT_BRANCH.trim()

                script {
                    env.COMMIT_SHA = sh(
                        script: 'git rev-parse HEAD',
                        returnStdout: true
                    ).trim()

                    env.APP_IMAGE =
                        "student-app:${env.BUILD_NUMBER}-${env.COMMIT_SHA.take(7)}"

                    writeFile file: 'build-info.txt', text: """
BUILD_NUMBER=${env.BUILD_NUMBER}
BRANCH=${params.GIT_BRANCH}
COMMIT_SHA=${env.COMMIT_SHA}
IMAGE=${env.APP_IMAGE}
""".trim() + '\n'
                }

                sh 'cat build-info.txt'
            }
        }

        stage('Validate') {
            steps {
                script {
                    def port = params.APP_PORT.trim()

                    if (!(port ==~ /[0-9]{1,5}/)) {
                        error('APP_PORT должен быть целым числом 1024–65535')
                    }

                    if (port.toInteger() < 1024 ||
                        port.toInteger() > 65535) {
                        error('APP_PORT должен быть в диапазоне 1024–65535')
                    }

                    env.APP_PORT = port.toInteger().toString()

                    if (params.DEPLOY && !params.RUN_TESTS) {
                        error('Деплой запрещён без тестов: включи RUN_TESTS')
                    }
                }

                sh '''
                    set -e
                    for file in README.md requirements.txt Dockerfile \
                                .dockerignore src/calculator.py \
                                src/http_app.py ansible/deploy.yml; do
                        test -f "$file" || {
                            echo "Отсутствует файл: $file"
                            exit 1
                        }
                    done
                    test -d tests

                    python3 -m venv .venv
                    .venv/bin/python -m pip install -r requirements.txt
                    .venv/bin/ansible-playbook -i localhost, \
                        ansible/deploy.yml --syntax-check
                '''
            }
        }

        stage('Lint') {
            steps {
                sh '''
                    .venv/bin/python -m flake8 src tests \
                        --tee --output-file=flake8.txt
                '''
            }
        }

        stage('Test') {
            when {
                expression { params.RUN_TESTS }
            }

            steps {
                script {
                    def result = sh(
                        script: '.venv/bin/python -m coverage run -m unittest discover -s tests -v',
                        returnStatus: true
                    )

                    sh '.venv/bin/python -m coverage xml -o coverage.xml'

                    if (result != 0) {
                        error('Unit-тесты завершились с ошибкой')
                    }
                }
            }
        }

        stage('Build Image') {
            steps {
                sh 'docker build -t "$APP_IMAGE" .'
            }
        }

        stage('Deploy') {
            when {
                expression { params.DEPLOY }
            }

            steps {
                sh '''
                    set -e
                    export DOCKER_HOST="$(docker context inspect \
                        --format '{{.Endpoints.docker.Host}}')"

                    .venv/bin/ansible-playbook -i localhost, \
                        ansible/deploy.yml \
                        -e "app_image=$APP_IMAGE app_port=$APP_PORT"
                '''
            }
        }

        stage('Verify') {
            when {
                expression { params.DEPLOY }
            }

            steps {
                sh '''
                    set -e
                    curl --fail --silent --show-error \
                        "http://127.0.0.1:$APP_PORT/health" \
                        -o health.json

                    .venv/bin/python -c \
                        'import json; assert json.load(open("health.json")) == {"status": "ok"}'
                '''
            }
        }
    }

    post {
        always {
            echo "Результат: ${currentBuild.currentResult}"

            archiveArtifacts(
                artifacts: 'build-info.txt,coverage.xml,flake8.txt,health.json',
                allowEmptyArchive: true
            )
        }
    }
}
