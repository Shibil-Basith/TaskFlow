pipeline {
    agent any
    options { timestamps(); disableConcurrentBuilds() }

    environment {
        DOCKER_IMAGE = "YOUR_DOCKERHUB_USERNAME/student-app"
        GITOPS_REPO_URL = "https://github.com/YOUR_GITHUB_ORG/student-app-gitops.git"
        GITOPS_BRANCH = "main"
        DOCKERHUB_CREDENTIALS_ID = "dockerhub-creds"
        GITOPS_CREDENTIALS_ID = "gitops-repo-creds"
        TRIVY_SEVERITY = "HIGH,CRITICAL"
    }

    stages {
        stage('Checkout Application') {
            steps {
                checkout scm
                script {
                    env.GIT_SHORT_SHA = sh(script: 'git rev-parse --short=7 HEAD', returnStdout: true).trim()
                    env.IMAGE_TAG = "${env.BUILD_NUMBER}-${env.GIT_SHORT_SHA}"
                    env.FULL_IMAGE = "${env.DOCKER_IMAGE}:${env.IMAGE_TAG}"
                }
            }
        }
        stage('Build Docker Image') {
            steps { sh 'docker build --pull -t "$FULL_IMAGE" .' }
        }
        stage('Trivy Image Scan') {
            steps {
                sh '''
                    trivy image --exit-code 1 --severity "$TRIVY_SEVERITY" \
                      --ignore-unfixed "$FULL_IMAGE"
                '''
            }
        }
        stage('Push Image to Docker Hub') {
            steps {
                withCredentials([usernamePassword(credentialsId: "${DOCKERHUB_CREDENTIALS_ID}",
                    usernameVariable: 'DOCKERHUB_USER', passwordVariable: 'DOCKERHUB_TOKEN')]) {
                    sh '''
                        set +x
                        echo "$DOCKERHUB_TOKEN" | docker login --username "$DOCKERHUB_USER" --password-stdin
                        docker push "$FULL_IMAGE"
                        docker logout
                    '''
                }
            }
        }
        stage('Update GitOps Repository') {
            steps {
                withCredentials([usernamePassword(credentialsId: "${GITOPS_CREDENTIALS_ID}",
                    usernameVariable: 'GIT_USER', passwordVariable: 'GIT_TOKEN')]) {
                    sh '''
                        set -eu
                        rm -rf gitops-work
                        git clone --branch "$GITOPS_BRANCH" \
                          "https://${GIT_USER}:${GIT_TOKEN}@${GITOPS_REPO_URL#https://}" gitops-work
                        cd gitops-work
                        sed -i -E "s#(image: ).*/student-app:[^[:space:]]+#\\1${FULL_IMAGE}#" base/deployment.yaml
                        git config user.name "jenkins-bot"
                        git config user.email "jenkins-bot@example.invalid"
                        git add base/deployment.yaml
                        if ! git diff --cached --quiet; then
                            git commit -m "Deploy student-app ${IMAGE_TAG}"
                            git push origin "$GITOPS_BRANCH"
                        else
                            echo "No manifest change detected."
                        fi
                    '''
                }
            }
        }
    }
    post {
        always {
            sh 'docker image rm "$FULL_IMAGE" 2>/dev/null || true'
            deleteDir()
        }
    }
}
