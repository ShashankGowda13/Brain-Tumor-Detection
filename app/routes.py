from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import login_required
from werkzeug.utils import secure_filename

from .tumor_model import InvalidMRIImageError, predictor

main_bp = Blueprint("main", __name__, template_folder="templates")


@main_bp.route("/")
def index():
    return redirect(url_for("main.dashboard"))


@main_bp.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


@main_bp.route("/predict", methods=["POST"])
@login_required
def predict():
    if "image" not in request.files:
        flash("No file part in the request.", "error")
        return redirect(url_for("main.dashboard"))

    file = request.files["image"]

    if file.filename == "":
        flash("Please select an image.", "error")
        return redirect(url_for("main.dashboard"))

    file_ext = os.path.splitext(file.filename)[1].lower()
    allowed = current_app.config["UPLOAD_EXTENSIONS"]
    if file_ext not in allowed:
        flash(f"Unsupported file type: {file_ext}", "error")
        return redirect(url_for("main.dashboard"))

    filename = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}_{secure_filename(file.filename)}"
    upload_dir = Path(current_app.instance_path) / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    saved_path = upload_dir / filename
    file.save(saved_path)

    try:
        result = predictor.predict_from_path(saved_path)
    except InvalidMRIImageError as exc:
        saved_path.unlink(missing_ok=True)
        flash(str(exc), "error")
        return redirect(url_for("main.dashboard"))
    except Exception as exc:  # pragma: no cover - display-friendly error
        flash(f"Failed to analyze image: {exc}", "error")
        return redirect(url_for("main.dashboard"))

    return render_template(
        "result.html",
        filename=filename,
        result=result,
    )


@main_bp.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename: str):
    upload_dir = Path(current_app.instance_path) / "uploads"
    return send_from_directory(upload_dir, filename)


