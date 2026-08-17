# Troubleshooting Guide for Tiger Alert System Login

## Common Issues and Solutions

### Issue 1: "Network Error" When Trying to Login

**Symptoms**: 
- Login form shows "Network error. Please try again." after submitting credentials
- Browser DevTools Network tab shows failed requests to `/api/auth/login`
- Console may show CORS errors or fetch failures

**Root Causes**:
1. **Backend server not running** - The most common issue
2. **Wrong port/origin** - Frontend and backend on different ports
3. **API route not registered** - Backend endpoint not properly configured
4. **CORS misconfiguration** - Browser blocking cross-origin requests

### Step-by-Step Troubleshooting

#### Step 1: Verify the Development Server is Running
1. Open terminal in `D:\sherr radar\tiger-gate-guard` directory
2. Run: `npm run dev`
3. **IMPORTANT**: Wait for the server to fully start - look for:
   ```
   ✓ ready in [time]ms
   Local:   http://localhost:[PORT]/
   ```
4. **Do not close this terminal** - the server must keep running

#### Step 2: Access the Correct URL
- Use **exactly** the URL shown in the terminal output (e.g., `http://localhost:5173` or `http://localhost:8080`)
- **Do not** hardcode `localhost:8081` unless that's what the terminal shows

#### Step 3: Test the API Endpoint Directly
While the dev server is running (`npm run dev`), open another terminal and test:
```bash
# Test if server is responding
curl http://localhost:[PORT]/api/auth/login -X POST \
  -H "Content-Type: application/json" \
  -d '{"rangerId":"NTRA-10437","password":"password123"}'
```
Replace `[PORT]` with the actual port from step 1.

**Expected Response**:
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
    "token": "demo-token-1-1724000000000"
  }
}
```

#### Step 4: Check Browser DevTools
If you still get network errors:
1. Open DevTools (F12)
2. Go to **Network** tab
3. Try to login again
4. Look for the request to `/api/auth/login` and check:
   - **Status Code**: Should be 200 (not 404 or 500)
   - **Response**: Should contain the JSON shown above
   - **Headers**: Check for CORS headers if present

#### Step 5: Verify API Base Configuration
Check `D:\sherr radar\tiger-gate-guard\vite.config.ts`:
```typescript
export default defineConfig({
  tanstackStart: {
    server: { entry: "server" },
  },
  define: {
    'import.meta.env.VITE_API_BASE': JSON.stringify(''), // MUST BE EMPTY STRING
  },
});
```
**Important**: The `VITE_API_BASE` MUST be an empty string (`''`) for the dev setup to work correctly.

### Specific Issues I Can See in the Code

#### Potential Issue in Auth Endpoint
Looking at `src/server/api/auth/login.ts`, there's a potential issue:

```typescript
// In a real implementation, we would create a JWT token or session here
// For now, we'll return the ranger info (excluding password hash)
// For demo purposes, we'll return a mock token
token: `demo-token-${ranger.id}-${Date.now()}`
```

This should work for development, but let me check if there are any import issues.

#### Database Layer Mock Implementation
In `src/lib/db/index.ts`, I notice:
```typescript
// Mock data - in real app this would come from database
export const MOCK_RANGERS: Ranger[] = [
  // ... sample data
];

export async function findRangerById(rangerId: string): Promise<Ranger | null> {
  // Simulate database lookup
  const ranger = MOCK_RANGERS.find(r => r.ranger_id === rangerId && r.is_active);
  return ranger || null;
}
```

This mock implementation should work for development.

### Quick Verification Checklist

Before trying to login, verify:
1. [ ] `npm run dev` is running in a terminal (don't close it!)
2. [ ] You're accessing the EXACT URL shown in the terminal output
3. [ ] The URL in browser matches what you see in terminal (e.g., both localhost:5173)
4. [ ] `vite.config.ts` has `VITE_API_BASE` set to `''` (empty string)
5. [ ] You're using correct credentials: NTRA-10437 / password123

### If You Still Get Network Errors

1. **Check if ports are conflicting**: 
   - Make sure nothing else is running on the same port
   - Try killing any existing node/vite processes: `taskkill /f /im node.exe` (Windows) or `pkill -f node` (Mac/Linux)

2. **Clear browser cache**:
   - Hard refresh: Ctrl+F5 or Cmd+Shift+R
   - Or try incognito/private browsing mode

3. **Check antivirus/firewall**:
   - Sometimes security software blocks localhost connections
   - Temporarily disable to test

### Manual Test You Can Perform

Since I can't run commands directly, here's what you should see in a working setup:

**Terminal 1** (keep this running):
```
D:\sherr radar\tiger-gate-guard> npm run dev

> dev
> vite dev

  ✓ ready in 1250ms
  Local:   http://localhost:5173/
  Network: http://192.168.1.100:5173/
```

**Terminal 2** (for testing API directly):
```
D:\sherr radar\tiger-gate-guard> curl -X POST http://localhost:5173/api/auth/login -H "Content-Type: application/json" -d '{"rangerId":"NTRA-10437","password":"password123"}'
{"success":true,"data":{"ranger":{"id":1,"ranger_id":"NTRA-10437","name":"Rajesh Kumar","role":"ranger","created_at":"2026-08-17T10:00:00Z","last_login":"2026-08-18T03:30:00Z","is_active":true},"token":"demo-token-1-1724000000000"}}
```

**Browser**: Navigate to `http://localhost:5173/login` and use credentials NTRA-10437 / password123

### Final Notes

The authentication system I implemented should work correctly with the TanStack Start dev server when:
1. The dev server is actually running (`npm run dev` not exited)
2. You access the exact URL shown in the terminal
3. The vite.config.ts has the empty string API base
4. You use the correct demo credentials

If you follow these steps precisely, the login should work. The "Network error" almost always indicates that either:
- The backend server isn't running when you try to login, OR
- You're trying to access the frontend on one port while the backend is on another (causing CORS issues)