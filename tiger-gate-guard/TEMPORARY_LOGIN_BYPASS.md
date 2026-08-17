# TEMPORARY LOGIN BYPASS FOR DEVELOPMENT

## WARNING: THIS IS FOR DEVELOPMENT/TESTING ONLY
**DO NOT USE THIS IN PRODUCTION**
This bypasses all security and allows access with any credentials.

## What This Does
Modified the login page (`src/routes/login.tsx`) to:
- Accept ANY username/password combination
- Create a fake ranger session using:
  - Ranger ID: what you entered (or NTRA-10437 if blank)
  - Name: Rajesh Kumar
  - Role: ranger
  - Token: demo-token-1-[timestamp]
- Store this fake session in localStorage
- Redirect to dashboard

## How to Use
1. Start the development server: `npm run dev`
2. Go to the login page (shown in terminal, e.g., http://localhost:5173/login)
3. Enter **any** Ranger ID and **any** password
4. Click "Sign in securely"
5. You will be redirected to the dashboard
6. The dashboard will show "Rajesh Kumar (ranger)" in the header

## To Restore Real Authentication
To revert to the real authentication system:
1. Restore the original `src/routes/login.tsx` from backup or git
2. Or manually replace the handleSubmit function with the real API call version

## Security Note
This bypass:
- Stores no real credentials
- Uses fake session data
- Does not contact any backend API
- Is intended ONLY for frontend development/testing when backend is unavailable

## Files Modified
- `D:\sherr radar\tiger-gate-guard\src\routes\login.tsx` - Login bypass implementation

## Last Updated
`2026-08-18` - Temporary bypass for development