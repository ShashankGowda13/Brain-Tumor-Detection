"""
Vercel serverless function entry point for Flask application.
"""
import sys
from pathlib import Path

# Add the parent directory to the path so we can import the app
sys.path.insert(0, str(Path(__file__).parent.parent))

from app import create_app

app = create_app()

# Export the app for Vercel (WSGI application)
# Vercel will automatically detect and use this app variable

