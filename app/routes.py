from __future__ import annotations

import base64
import os
import tempfile
from datetime import datetime
from io import BytesIO
from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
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
    
    # For Vercel/serverless: use temporary file that will be cleaned up
    # Check if we're in a serverless environment (Vercel)
    instance_path = getattr(current_app, 'instance_path', None)
    is_serverless = os.environ.get("VERCEL") == "1" or instance_path is None or not os.path.exists(instance_path)
    
    # Read file content for base64 encoding (for display in result page)
    file.seek(0)
    file_content = file.read()
    file.seek(0)  # Reset for saving
    
    # Encode image as base64 for inline display (works in serverless)
    image_base64 = base64.b64encode(file_content).decode('utf-8')
    image_data_uri = f"data:image/{file_ext[1:] if file_ext else 'jpeg'};base64,{image_base64}"
    
    if is_serverless:
        # Use temporary file for serverless environments
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            file.save(tmp_file.name)
            saved_path = Path(tmp_file.name)
    else:
        # Local development: save to instance/uploads
        upload_dir = Path(current_app.instance_path) / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        saved_path = upload_dir / filename
        file.save(saved_path)

    try:
        result = predictor.predict_from_path(saved_path)
        
        # For serverless, clean up temp file after prediction
        if is_serverless:
            saved_path.unlink(missing_ok=True)
    except InvalidMRIImageError as exc:
        saved_path.unlink(missing_ok=True)
        flash(str(exc), "error")
        return redirect(url_for("main.dashboard"))
    except Exception as exc:  # pragma: no cover - display-friendly error
        saved_path.unlink(missing_ok=True)
        flash(f"Failed to analyze image: {exc}", "error")
        return redirect(url_for("main.dashboard"))

    return render_template(
        "result.html",
        filename=filename,
        result=result,
        image_data_uri=image_data_uri,
        is_serverless=is_serverless,
    )


@main_bp.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename: str):
    # For serverless environments, uploaded files are not persisted
    # This route is kept for compatibility but won't work in serverless
    instance_path = getattr(current_app, 'instance_path', None)
    is_serverless = os.environ.get("VERCEL") == "1" or instance_path is None or not os.path.exists(instance_path)
    
    if is_serverless:
        flash("File preview not available in serverless environment.", "info")
        return redirect(url_for("main.dashboard"))
    
    upload_dir = Path(instance_path) / "uploads"
    from flask import send_from_directory
    return send_from_directory(upload_dir, filename)


