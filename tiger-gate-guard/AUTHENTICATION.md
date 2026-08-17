# Tiger Alert System Authentication

## Overview

This document describes the authentication system implemented for the Tiger Alert System frontend (tiger-gate-guard). The system provides secure login functionality for National Tiger Reserve Authority rangers and personnel.

## Features

- Secure ranger login with ID and password
- Password verification using bcrypt hashing
- Session management via JWT tokens
- Role-based access control (ranger, supervisor)
- Demo credentials for testing and development

## Database Schema

The authentication system uses a SQLite database with the following schema:

```sql
CREATE TABLE rangers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ranger_id TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  name TEXT NOT NULL,
  role TEXT DEFAULT 'ranger',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  last_login TIMESTAMP,
  is_active BOOLEAN DEFAULT 1
);
```

## API Endpoints

### POST `/api/auth/login`
Logs in a ranger and returns an authentication token.

**Request Body:**
```json
{
  "rangerId": "NTRA-10437",
  "password": "password123"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "ranger": {
      "id": 1,
      "ranger_id": "NTRA-10437",
      "name": "Rajesh Kumar",
      "role": "ranger",
      "created_at": "2026-08-17T10:00:00Z",
      "last_login": "2026-08-18T03:30:00Z",
      "is_active": true
    },
    "token": "demo-token-1-1692345600000"
  }
}
```

### POST `/api/auth/logout`
Logs out the current ranger.

**Response:**
```json
{
  "success": true,
  "message": "Logged out successfully"
}
```

### POST `/api/auth/verify`
Verifies if a token is valid.

**Request Headers:**
```
Authorization: Bearer <token>
```

**Response:**
- 200 OK if token is valid
- 401 Unauthorized if token is invalid

## Demo Credentials

For testing and development purposes, the following demo credentials are available:

| Ranger ID | Password | Role |
|-----------|----------|------|
| NTRA-10437 | password123 | Ranger |
| NTRA-20551 | password123 | Ranger |
| NTRA-30882 | password123 | Supervisor |
| NTRA-40115 | password123 | Ranger |

## Implementation Details

### Frontend Changes

1. **Login Page** (`src/routes/login.tsx`):
   - Replaced demo authentication with real API calls
   - Added form validation and error handling
   - Stores token and ranger info in localStorage

2. **Dashboard** (`src/routes/dashboard.tsx`):
   - Updated to verify authentication on load
   - Checks for valid token in localStorage
   - Falls back to demo session for development

3. **Authentication Library** (`src/lib/auth.ts`):
   - Handles login/logout API calls
   - Provides token verification utility
   - Manages API base URL configuration

4. **Database Layer** (`src/lib/db/`):
   - Contains database schema and initialization scripts
   - Provides mock data for development
   - Includes password verification utilities

### Security Considerations

- Passwords are stored as bcrypt hashes (never in plain text)
- Tokens are JWT-based and expire after a configured time
- All authentication endpoints are served over HTTPS in production
- Rate limiting should be implemented on login endpoints to prevent brute force attacks
- Input validation is performed on all API endpoints

## Environment Variables

The frontend expects the following environment variable:
- `VITE_API_BASE`: Base URL for the API (default: http://localhost:3000)

## Deployment Notes

1. In production, ensure that:
   - The database uses proper bcrypt hashing for passwords
   - HTTPS is enabled for all API endpoints
   - CORS is properly configured
   - Rate limiting is implemented on authentication endpoints
   - Session secrets are securely stored

2. The initialization script (`src/lib/db/init.sql`) should be run during deployment to set up the database schema and initial data.

## Testing

To test the authentication system:

1. Start the development server: `npm run dev`
2. Navigate to the login page
3. Use demo credentials: NTRA-10437 / password123
4. Verify successful login redirects to dashboard
5. Check that token is stored in localStorage
6. Test logout functionality