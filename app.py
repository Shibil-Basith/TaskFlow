import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
from sqlalchemy import text
from werkzeug.exceptions import BadRequest

db = SQLAlchemy()
REQUESTS = Counter("student_app_http_requests_total", "HTTP requests", ["method", "endpoint"])

def create_app():
    app = Flask(__name__)
    url = os.getenv("DATABASE_URL")
    if not url:
        url = "postgresql+psycopg2://{u}:{p}@{h}:{port}/{name}".format(
            u=os.getenv("DB_USER", "studentapp"), p=os.getenv("DB_PASSWORD", "change-me"),
            h=os.getenv("DB_HOST", "localhost"), port=os.getenv("DB_PORT", "5432"),
            name=os.getenv("DB_NAME", "studentdb"))
    app.config["SQLALCHEMY_DATABASE_URI"] = url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)

    class Task(db.Model):
        id = db.Column(db.Integer, primary_key=True)
        title = db.Column(db.String(200), nullable=False)
        completed = db.Column(db.Boolean, nullable=False, default=False)
        created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
        def as_dict(self):
            return {"id": self.id, "title": self.title, "completed": self.completed,
                    "created_at": self.created_at.isoformat() if self.created_at else None}

    @app.before_request
    def count_request():
        REQUESTS.labels(request.method, request.endpoint or "unknown").inc()

    @app.get("/")
    def index():
        return jsonify(application="Student Task Manager API",
                       endpoints=["/healthz", "/readyz", "/tasks", "/metrics"])

    @app.get("/healthz")
    def health():
        return jsonify(status="ok")

    @app.get("/readyz")
    def readiness():
        try:
            with db.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return jsonify(status="ready", database="connected")
        except Exception:
            app.logger.exception("Database readiness check failed")
            return jsonify(status="not-ready"), 503

    @app.get("/tasks")
    def list_tasks():
        return jsonify([t.as_dict() for t in Task.query.order_by(Task.id).all()])

    @app.post("/tasks")
    def create_task():
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or not str(body.get("title", "")).strip():
            raise BadRequest("JSON body with a non-empty title is required")
        task = Task(title=str(body["title"]).strip())
        db.session.add(task)
        db.session.commit()
        return jsonify(task.as_dict()), 201

    @app.patch("/tasks/<int:task_id>")
    def update_task(task_id):
        task = db.get_or_404(Task, task_id)
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            raise BadRequest("A JSON body is required")
        if "title" in body:
            title = str(body["title"]).strip()
            if not title:
                raise BadRequest("title cannot be empty")
            task.title = title
        if "completed" in body:
            task.completed = bool(body["completed"])
        db.session.commit()
        return jsonify(task.as_dict())

    @app.delete("/tasks/<int:task_id>")
    def delete_task(task_id):
        task = db.get_or_404(Task, task_id)
        db.session.delete(task)
        db.session.commit()
        return "", 204

    @app.get("/metrics")
    def metrics():
        return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}

    with app.app_context():
        db.create_all()  # Demo bootstrap; use Alembic migrations for production.
    return app

app = create_app()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
