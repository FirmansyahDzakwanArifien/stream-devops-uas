"""Bagian yang dipakai kedua service: database, /health, /metrics, CSRF, dan log."""
import hashlib
import hmac
import logging
import os
import time

from flask import Flask, Response, g, jsonify, request
from flask_wtf.csrf import CSRFError, CSRFProtect
from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError


def database_url():
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    return "postgresql+psycopg://{}:{}@{}/{}".format(
        os.environ.get("DB_USER", "lapak"), os.environ.get("DB_PASSWORD", ""),
        os.environ.get("DB_HOST", "db"), os.environ.get("DB_NAME", "lapak"))


def secret_key():
    """Kunci penanda token CSRF. Harus sama di app dan order, jadi diturunkan dari alamat database
    (memuat password, berbeda tiap environment) bila SECRET_KEY tidak diisi."""
    return os.environ.get("SECRET_KEY") or hmac.new(
        database_url().encode(), b"lapak-csrf", hashlib.sha256).hexdigest()


def create_base(service, url=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
    app = Flask(__name__)
    app.log = logging.getLogger(service)
    app.engine = create_engine(url or database_url(), pool_pre_ping=True)
    version = os.environ.get("APP_VERSION", "dev")
    deploy_env = os.environ.get("DEPLOY_ENV", "production")
    app.config.update(
        DEPLOY_ENV=deploy_env, MAX_CONTENT_LENGTH=16 * 1024, SECRET_KEY=secret_key(),
        # staging dan production satu host, hanya beda port: nama cookie tidak boleh sama
        SESSION_COOKIE_NAME=f"lapak_{deploy_env}", SESSION_COOKIE_SAMESITE="Lax",
        WTF_CSRF_TIME_LIMIT=None,
        # dicek di before_request: /internal/ dipanggil antar service tanpa cookie dan ditutup Nginx
        WTF_CSRF_CHECK_DEFAULT=False)
    registry = CollectorRegistry()
    requests_total = Counter("http_requests_total", "Jumlah request HTTP",
                             ["service", "method", "path", "status"], registry=registry)
    duration = Histogram("http_request_duration_seconds", "Lama request HTTP",
                         ["service", "path"], registry=registry)

    @app.before_request
    def start_timer():
        g.started = time.perf_counter()

    @app.after_request
    def record(response):
        path = request.url_rule.rule if request.url_rule else "tidak-dikenal"
        if path not in ("/metrics", "/health"):
            requests_total.labels(service, request.method, path, response.status_code).inc()
            duration.labels(service, path).observe(time.perf_counter() - g.started)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
        return response

    csrf = CSRFProtect(app)

    @app.before_request
    def check_csrf():
        if request.method == "POST" and not request.path.startswith("/internal/"):
            csrf.protect()

    @app.errorhandler(CSRFError)
    def csrf_failed(error):
        app.log.warning("token CSRF ditolak di %s: %s", request.path, error.description)
        return jsonify(error="Sesi halaman tidak valid. Muat ulang lalu coba lagi."), 400

    @app.get("/health")
    def health():
        body = {"service": service, "version": version, "env": deploy_env}
        try:
            with app.engine.connect() as db:
                db.execute(text("SELECT 1"))
        except SQLAlchemyError:
            app.log.error("database tidak bisa dihubungi")
            return jsonify(status="error", **body), 503
        return jsonify(status="ok", **body)

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(registry), content_type=CONTENT_TYPE_LATEST)

    return app


def wait_for_database(engine, attempts=30, delay=2):
    for attempt in range(1, attempts + 1):
        try:
            with engine.connect() as db:
                db.execute(text("SELECT 1"))
            return
        except SQLAlchemyError:
            if attempt == attempts:
                raise
            logging.getLogger("db").warning("database belum siap, percobaan %s", attempt)
            time.sleep(delay)
