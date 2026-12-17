// Test, build, scan, publish and deploy.
//
// Needs the Docker Pipeline and Credentials Binding plugins, an agent with Docker and
// kubectl, and these credentials:
//   registry-login  username and password for the image registry
//   kubeconfig      secret file for the target cluster (deploy only)
pipeline {
    agent any

    parameters {
        string(name: 'IMAGE', defaultValue: 'registry.example.com/secure-rag-assistant', description: 'Image name, including registry')
        booleanParam(name: 'DEPLOY', defaultValue: false, description: 'Publish the image and deploy it to Kubernetes (main branch only)')
    }

    options {
        timeout(time: 45, unit: 'MINUTES')
        disableConcurrentBuilds()
    }

    environment {
        IMAGE_TAG = "${params.IMAGE}:${env.GIT_COMMIT.substring(0, 12)}"
    }

    stages {
        stage('Build') {
            steps {
                sh 'docker build -t "$IMAGE_TAG" .'
            }
        }

        stage('Test') {
            steps {
                // Run the tests inside the image that will ship.
                sh '''
                    docker run --rm -e GEMINI_API_KEY=unused \
                        -v "$WORKSPACE/tests:/app/tests:ro" \
                        "$IMAGE_TAG" python -m pytest -p no:cacheprovider
                '''
            }
        }

        stage('Scan') {
            steps {
                // Stop on critical vulnerabilities that have a fix available.
                sh '''
                    docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
                        ghcr.io/aquasecurity/trivy:0.58.1 image --severity CRITICAL --ignore-unfixed \
                        --exit-code 1 "$IMAGE_TAG"
                '''
            }
        }

        stage('Publish') {
            when {
                branch 'main'
                expression { params.DEPLOY }
            }
            steps {
                withCredentials([usernamePassword(credentialsId: 'registry-login', usernameVariable: 'REGISTRY_USER', passwordVariable: 'REGISTRY_PASSWORD')]) {
                    sh '''
                        echo "$REGISTRY_PASSWORD" | docker login -u "$REGISTRY_USER" --password-stdin "${IMAGE%%/*}"
                        docker push "$IMAGE_TAG"
                    '''
                }
            }
            post {
                always {
                    sh 'docker logout "${IMAGE%%/*}"'
                }
            }
        }

        stage('Deploy') {
            when {
                branch 'main'
                expression { params.DEPLOY }
            }
            steps {
                withCredentials([file(credentialsId: 'kubeconfig', variable: 'KUBECONFIG')]) {
                    sh '''
                        kubectl kustomize k8s \
                            | sed "s|image: secure-rag-assistant:latest|image: $IMAGE_TAG|" \
                            | kubectl apply -f -
                        kubectl -n secure-rag-assistant rollout status deployment/secure-rag-assistant --timeout=5m
                    '''
                }
            }
        }
    }

    post {
        always {
            sh 'docker image rm "$IMAGE_TAG" || true'
        }
    }
}
