
# HomeHub — Residential Building & Community Management System

**Live Application:** [https://homehub-vftk.onrender.com/](https://homehub-vftk.onrender.com/)  
**Repository:** [https://github.com/VeskoTonev/Homehub](https://github.com/VeskoTonev/Homehub)

HomeHub is a full-stack web application built with **Django** and **Django REST Framework** for managing residential buildings, apartments, monthly maintenance fees, repair requests, and general assemblies. The platform provides role-based access control for building managers and residents, asynchronous background processing with Celery, and a REST API.

---

## Key Features

* **Authentication & Role-Based Access Control (RBAC):**
  * Custom user registration, login, logout, and profile management.
  * Distinct user roles and permission groups (**Building Managers** and **Residents**) restricting access to administrative and management actions.
* **Building & Apartment Management:**
  * Structured management of residential buildings, entrances, apartments, and resident assignments.
* **Monthly Fees & Financial Tracking:**
  * Creation, tracking, and status management of monthly maintenance fees and building expenses.
* **Maintenance & Repair Requests:**
  * Residents can submit repair tickets for common areas or building issues; building managers can review, update statuses, and resolve requests.
* **General Assemblies & Announcements:**
  * Scheduling building meetings, publishing agendas/announcements, and tracking community updates.
* **REST API:**
  * Dedicated `api` application built with **Django REST Framework** exposing structured JSON endpoints for programmatic access.
* **Asynchronous Tasks:**
  * Background task support powered by **Celery** and **Redis** (e.g., notifications and scheduled checks).

---

## Tech Stack

* **Backend:** Python 3.14, Django 6.1, Django REST Framework 3.18
* **Database:** PostgreSQL (Production on Render), SQLite / PostgreSQL (Local Development)
* **Async & Messaging:** Celery 5.6, Redis 8.1
* **Static Files & WSGI Server:** WhiteNoise 6.12, Gunicorn 26.2
* **Frontend:** Django Templates (HTML5, CSS3, JavaScript)
* **Deployment:** Render (Web Service + Managed PostgreSQL)

---

## Project Structure

```text
HomeHub/
├── homehub/                # Project configuration (settings.py, urls.py, wsgi.py, celery.py)
├── api/                    # Django REST Framework endpoints & serializers
├── <core_apps>/            # Domain applications (accounts, buildings, fees, repairs, meetings, etc.)
├── templates/              # HTML templates & custom error pages (404, etc.)
├── static/                 # Static assets (CSS, JS, images)
├── manage.py               # Django management utility
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variables template
└── README.md               # Project documentation
```
## Local Setup & Installation
```text
1. Clone the Repository
Bash
git clone [https://github.com/VeskoTonev/Homehub.git](https://github.com/VeskoTonev/Homehub.git)
cd Homehub

2. Create and Activate a Virtual Environment
Windows (PowerShell):
PowerShell
python -m venv .venv
.venv\Scripts\Activate.ps1
macOS / Linux:
Bash
python3 -m venv .venv
source .venv/bin/activate

3. Install Dependencies
Bash
pip install -r requirements.txt

4. Configure Environment Variables
Create a .env file in the project root based on .env.example:
Фрагмент от код
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
DATABASE_URL=sqlite:///db.sqlite3
CELERY_BROKER_URL=redis://localhost:6379/0
(If DATABASE_URL is omitted locally, Django falls back to the default local database configuration in settings.py.)

5. Apply Migrations & Create a Superuser
Bash
python manage.py migrate
python manage.py createsuperuser

6. Collect Static Files & Run the Development Server
Bash
python manage.py collectstatic --noinput
python manage.py runserver
The application will be available at http://127.0.0.1:8000/.
(Optional) To run the Celery worker locally (requires a running Redis instance):
Bash
celery -A homehub worker -l info
## Cloud Deployment (Render)
The application is deployed on Render using a Web Service connected to a managed PostgreSQL database:
Build Command:
Bash
pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate
```
Start Command:
Bash
gunicorn homehub.wsgi:application --bind 0.0.0.0:$PORT

Required Production Environment Variables:
SECRET_KEY — Strong random secret key
DEBUG — False
ALLOWED_HOSTS — .onrender.com
DATABASE_URL — Render PostgreSQL Internal Database URL

## Demo Access & Testing
Live URL: https://homehub-vftk.onrender.com/
Admin Panel: https://homehub-vftk.onrender.com/admin/
User Roles: Register a new account via the public registration page or log in with assigned group permissions (Building Managers / Residents) to test role-specific views and actions.


## Author - VeskoTonev

