import os

from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
login_manager = LoginManager()


def create_app(test_config: dict | None = None) -> Flask:
    # Check if we're in a serverless environment (Vercel)
    is_serverless = os.environ.get("VERCEL") == "1"
    
    # For serverless, don't use instance_relative_config
    # For local dev, use instance folder
    if is_serverless:
        app = Flask(__name__)
        app.instance_path = None  # Disable instance folder in serverless
    else:
        app = Flask(__name__, instance_relative_config=True)
    
    # For Vercel, use PostgreSQL if DATABASE_URL is set, otherwise SQLite for local dev
    database_url = os.environ.get("DATABASE_URL")
    if database_url and database_url.startswith("postgres"):
        # Vercel Postgres or other PostgreSQL
        db_uri = database_url
    elif database_url:
        # Use provided DATABASE_URL as-is
        db_uri = database_url
    else:
        # Local development with SQLite
        if is_serverless:
            # In serverless without DB, use in-memory SQLite (not recommended for production)
            db_uri = "sqlite:///:memory:"
        else:
            instance_path = app.instance_path if hasattr(app, 'instance_path') and app.instance_path else os.path.join(os.getcwd(), 'instance')
            os.makedirs(instance_path, exist_ok=True)
            db_uri = f"sqlite:///{os.path.join(instance_path, 'app.db')}"
    
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "change-me"),
        SQLALCHEMY_DATABASE_URI=db_uri,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=10 * 1024 * 1024,  # 10 MB uploads
        UPLOAD_EXTENSIONS={".jpg", ".jpeg", ".png", ".bmp"},
    )

    if test_config is not None:
        app.config.update(test_config)

    # Only create instance directory for local SQLite (not serverless)
    if not is_serverless and (not database_url or database_url.startswith("sqlite")):
        if app.instance_path:
            os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"

    from . import models  # noqa: F401  ensure models are registered

    with app.app_context():
        db.create_all()

    from .auth import auth_bp
    from .routes import main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    return app



















