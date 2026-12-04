pipeline {
    agent any

    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
    }

    environment {
        PATH = "/Library/Frameworks/Python.framework/Versions/3.14/bin:/opt/homebrew/bin:/usr/local/bin:${env.PATH}"
        ANSIBLE_COLLECTIONS_PATH = "${env.WORKSPACE}/.ansible/collections"
    }

    parameters {
        string(name: 'REPO_URL', defaultValue: 'https://github.com/wokie1/cicd-demo-app.git')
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
                    if (!params.REPO_URL.trim() || !params.GIT_BRANCH.trim()) {
                        error('Укажи REPO_URL и GIT_BRANCH')
                    }
                }
                git url: params.REPO_URL.trim(), branch: params.GIT_BRANCH.trim()
                sh '''
                    SHA=$(git rev-parse HEAD)
                    printf 'BUILD_NUMBER=%s\\nBRANCH=%s\\nSHA=%s\\nIMAGE=student-app:%s-%.7s\\n' \
                        "$BUILD_NUMBER" "$GIT_BRANCH" "$SHA" "$BUILD_NUMBER" "$SHA" \
                        > build-info.txt
                    cat build-info.txt
                '''
                script {
                    env.APP_IMAGE = "student-app:${env.BUILD_NUMBER}-" +
                        sh(script: 'git rev-parse --short=7 HEAD', returnStdout: true).trim()
                }
            }
        }

        stage('Validate') {
            steps {
                script {
                    def port = params.APP_PORT.trim()
                    if (!(port ==~ /[0-9]{1,5}/) ||
                        port.toInteger() < 1024 || port.toInteger() > 65535) {
                        error('APP_PORT должен быть числом от 1024 до 65535')
                    }
                    env.APP_PORT = port.toInteger().toString()
                    if (params.DEPLOY && !params.RUN_TESTS) {
                        error('Деплой без тестов запрещён')
                    }
                }
                sh '''
                    set -e
                    for f in README.md requirements.txt Dockerfile .dockerignore \
                             src/calculator.py src/http_app.py ansible/deploy.yml; do
                        test -f "$f" || { echo "Нет файла: $f"; exit 1; }
                    done
                    test -d tests
                    python3 -m venv .venv
                    .venv/bin/pip install -r requirements.txt
		    export SSL_CERT_FILE="$(.venv/bin/python -m certifi)"
                    .venv/bin/ansible-galaxy collection install \
                        community.docker -p "$ANSIBLE_COLLECTIONS_PATH"
                    .venv/bin/ansible-playbook -i localhost, \
                        ansible/deploy.yml --syntax-check
                '''
            }
        }

        stage('Lint') {
            steps {
                sh '.venv/bin/flake8 src tests --tee --output-file=flake8.txt'
            }
        }

        stage('Test') {
            when { expression { params.RUN_TESTS } }
            steps {
                sh '''
                    result=0
                    .venv/bin/coverage run -m unittest discover -s tests -v || result=$?
                    .venv/bin/coverage xml -o coverage.xml
                    exit "$result"
                '''
            }
        }

        stage('Build Image') {
            steps {
                sh 'docker build -t "$APP_IMAGE" .'
            }
        }

        stage('Deploy') {
            when { expression { params.DEPLOY } }
            steps {
                sh '''
                    set -e
                    export DOCKER_HOST="$(docker context inspect \
                        --format '{{.Endpoints.docker.Host}}')"
                    .venv/bin/ansible-playbook -i localhost, ansible/deploy.yml \
                        -e "app_image=$APP_IMAGE app_port=$APP_PORT"
                '''
            }
        }

        stage('Verify') {
            when { expression { params.DEPLOY } }
            steps {
                sh '''
                    curl -fsS "http://127.0.0.1:$APP_PORT/health" -o health.json
                    .venv/bin/python -c \
                        'import json; assert json.load(open("health.json")) == {"status": "ok"}'
                '''
            }
        }
    }

    post {
        always {
            echo "Результат: ${currentBuild.currentResult}"
            archiveArtifacts artifacts: 'build-info.txt,coverage.xml,flake8.txt,health.json',
                allowEmptyArchive: true
        }
    }
}
