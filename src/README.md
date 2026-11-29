# Mergington High School Activities API

A simple FastAPI application that lets students view extracurricular activities and teachers manage registrations.

## Features

- View all available extracurricular activities
- Teacher-only sign-up and unregister controls
- Students can view activities and participants without signing in
- Teacher accounts are stored as salted password hashes in a local JSON file

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Configure a stable session signing secret and add teacher accounts:

   ```
   export SESSION_SECRET="replace-with-a-long-random-secret"
   python -m src.manage_teachers add teacher-username
   ```

   The command prompts for a password and stores only its salted hash in
   `src/teachers.json`. That file is local and ignored by Git; use
   `src/teachers.example.json` as the empty format reference. Set the same
   `SESSION_SECRET` whenever the application runs so teacher sessions remain
   valid across restarts.

3. Run the application:

   ```
   uvicorn src.app:app --reload
   ```

4. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| GET    | `/auth/session`                                                   | Check whether a teacher is signed in                                |
| POST   | `/auth/login`                                                     | Sign in as a teacher                                                 |
| POST   | `/auth/logout`                                                    | Sign out the current teacher                                         |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Teacher-only sign-up for an activity                                 |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Teacher-only unregister from an activity                         |

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
