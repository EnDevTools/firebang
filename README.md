# Django Crash Game

A Bustabit-like crash game built with Django.

## Features

- Real-time multiplier updates
- Place bets and cash out functionality
- User registration and authentication
- Balance management
- Bustabit-style interface with bet list and bankroll stats
- Responsive web interface

## Installation

1. Extract the ZIP file
2. Create a virtual environment: `python -m venv venv`
3. Activate the virtual environment:
   - Windows: `venv\Scripts\activate`
   - Linux/Mac: `source venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Run migrations: `python manage.py migrate`
6. Create a superuser: `python manage.py createsuperuser`
7. Run the development server: `python manage.py runserver`

## Usage

1. Open your browser and go to `http://localhost:8000`
2. Register a new account or login
3. Place bets and try to cash out before the crash
4. View real-time bet list and bankroll statistics

## Admin Interface

Access the admin interface at `http://localhost:8000/admin` to manage games, players, and bets.
