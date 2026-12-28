import hmac
import os
import secrets
from functools import wraps
from datetime import datetime

from flask import Flask, abort, jsonify, redirect, render_template, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
database_path = os.path.join(app.root_path, "studenthub.db")


def database_uri_from_environment(database_url, local_database_path):
    if database_url:
        if database_url.startswith("postgres://"):
            return "postgresql+psycopg://" + database_url[len("postgres://") :]
        if database_url.startswith("postgresql://"):
            return "postgresql+psycopg://" + database_url[len("postgresql://") :]
        return database_url
    return f"sqlite:///{local_database_path.replace(os.sep, '/')}"


app.config["SQLALCHEMY_DATABASE_URI"] = database_uri_from_environment(
    os.environ.get("DATABASE_URL"), database_path
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app_environment = os.environ.get("STUDENTHUB_ENV", "development").lower()
# Render sets RENDER=true automatically. Treat its services as production even
# when STUDENTHUB_ENV has not been configured in the dashboard.
is_render = os.environ.get("RENDER", "").lower() == "true"
is_production = app_environment == "production" or is_render
secret_key = os.environ.get("STUDENTHUB_SECRET_KEY") or os.environ.get("SECRET_KEY")
if is_production and not secret_key:
    raise RuntimeError("A production secret key must be set in the environment.")
app.config["SECRET_KEY"] = secret_key or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=is_production,
    SESSION_COOKIE_SAMESITE="Lax",
)

db = SQLAlchemy(app)

MAX_LENGTHS = {
    "name": 100,
    "email": 120,
    "password": 256,
    "title": 200,
    "description": 2000,
    "subject": 100,
    "content": 10000,
}
ALLOWED_ASSIGNMENT_STATUSES = {"Pending", "Completed"}
