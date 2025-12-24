# Vercel Deployment Guide

This project has been configured for deployment on Vercel.

## Entry Point

The main entry point for Vercel is: **`api/index.py`**

## Configuration Files

- `vercel.json` - Vercel configuration
- `api/index.py` - Serverless function entry point
- `.vercelignore` - Files to exclude from deployment

## Environment Variables

Set these in your Vercel project settings:

1. **SECRET_KEY** (Required)
   - A secret key for Flask sessions
   - Generate one: `python -c "import secrets; print(secrets.token_hex(32))"`
   - Example: `your-secret-key-here`

2. **DATABASE_URL** (Recommended for production)
   - For production, use Vercel Postgres or another PostgreSQL database
   - Format: `postgresql://user:password@host:port/database`
   - If not set, the app will use in-memory SQLite (data will be lost on each request)

## Deployment Steps

1. Install Vercel CLI (if not already installed):
   ```bash
   npm i -g vercel
   ```

2. Login to Vercel:
   ```bash
   vercel login
   ```

3. Deploy:
   ```bash
   vercel
   ```

4. For production deployment:
   ```bash
   vercel --prod
   ```

## Important Notes

- **Database**: For production, you MUST set up a PostgreSQL database (Vercel Postgres recommended). SQLite won't work reliably in serverless environments.
- **File Uploads**: Uploaded images are processed in memory and displayed as base64. They are not persisted to disk in serverless environments.
- **Static Files**: Static files (CSS) are served by Flask automatically.

## Local Testing

To test locally with the same configuration:
```bash
python run.py
```

The app will detect the environment and use SQLite for local development.

