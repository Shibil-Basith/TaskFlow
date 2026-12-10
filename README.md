# Student Task Manager – Application Repository

Flask REST API backed by Amazon RDS for PostgreSQL. It exposes `/metrics` for Prometheus.

## Endpoints
- `GET /` – API information
- `GET /healthz` – liveness
- `GET /readyz` – database readiness
- `GET/POST /tasks` – list/create tasks
- `PATCH/DELETE /tasks/<id>` – update/delete task
- `GET /metrics` – Prometheus metrics

## Local run
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL='postgresql+psycopg2://USER:PASSWORD@HOST:5432/DBNAME'
python app.py
```
For local tests, use `DATABASE_URL=sqlite:///local.db` and run `pytest -q`.

## Manual SonarQube (not a Jenkins stage)
```bash
sonar-scanner -Dsonar.host.url=http://YOUR_SONARQUBE_HOST:9000 -Dsonar.token=YOUR_TOKEN
```
Never commit the token. Review the Quality Gate manually.

## Jenkins prerequisites
- Jenkins agent has Docker CLI/daemon access, Git and Trivy installed.
- Configure `dockerhub-creds` as Username with password (Docker Hub access token).
- Configure `gitops-repo-creds` as Username with password (GitHub username + fine-grained PAT with Git contents read/write on the GitOps repo).
- Replace `YOUR_DOCKERHUB_USERNAME` and `YOUR_GITHUB_ORG` in the Jenkinsfile.
- Create a Pipeline from SCM or Multibranch Pipeline and configure a GitHub webhook.

Pipeline: checkout → Docker build → Trivy scan → push only if scan succeeds → update image tag in GitOps repo. Image tags use build number plus Git commit SHA. Trivy blocks on unfixed HIGH/CRITICAL findings.
