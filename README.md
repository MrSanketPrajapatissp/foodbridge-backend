# FoodBridge Backend API

FoodBridge is a food donation platform solving real-world food waste problems. It connects food donors such as restaurants, hotels, and households with NGOs and volunteers who collect surplus food and distribute it to people in need.

## Architecture

* Backend: Django 4.2.8 + Django REST Framework
* Database: PostgreSQL 15 + PostGIS 3.3 for geospatial matching
* Task Queue: Celery + Redis for async jobs and periodic holds
* Authentication: JWT with RBAC
* Notifications: Built-in Django EmailBackend
* Storage: Local FileSystem in dev, S3-compatible in deployment

## Quick Start (Local Development)

1. Clone the repository and navigate to `foodbridge-backend`.
2. Start the database and Redis services:
   ```bash
   docker-compose up -d
   ```
3. Create a python virtual environment and activate it.
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Apply migrations:
   ```bash
   python manage.py migrate
   ```
6. Run the local development server:
   ```bash
   python manage.py runserver
   ```
7. In a new terminal, start the celery worker:
   ```bash
   celery -A core worker -l info
   ```
8. In another terminal, start the celery beat scheduler:
   ```bash
   celery -A core beat -l info
   ```

### Notifications

> **NOTE:** In local development, the app uses console email backend. All OTPs and notification emails will print to the terminal where you are running `python manage.py runserver`. This is Terminal 1.

### Postman Setup

* Import `docs/FoodBridge.postman_collection.json` and `docs/FoodBridge.postman_environment.json`.
* The POST Login request automatically captures the token using a Scripts test hook.
* Run API endpoints sequentially!

### Testing

Run `pytest` to execute the complete test suite. Coverage is configured to fail under 80%.

## Deployment

Check `docs/CLOUD_MIGRATION.md` for information on deployment. Everything runs efficiently and securely using Docker on Railway, Supabase PostGIS, and Upstash Redis.
