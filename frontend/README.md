# NetPulse Frontend

React + TypeScript + Vite dashboard for the NetPulse FastAPI device inventory.

## Project Structure

- `src/App.tsx`: dashboard state and component composition.
- `src/AuthContext.tsx`: in-memory user session and sign-in state.
- `src/components/`: login, dashboard header, inventory, summary, analytics, and registration dialog.
- `src/api/client.ts`: authenticated API requests and session handling.
- `src/api/netpulse.ts`: device and analytics requests and response validation.
- `src/types.ts`: shared device, analytics, and form types.
- `src/App.css` and `src/index.css`: dashboard and global styles.

Start the backend from the repository root in another terminal:

```bash
cd backend
python -m uvicorn app.main:app --reload --port 8001
```

Run the frontend from this directory:

```bash
npm install
npm run build
npm run dev
```

Vite proxies `/auth`, `/devices`, `/alerts`, `/health`, and `/analytics` to `http://127.0.0.1:8001`. Sign in with an account created as described in the [root README](../README.md#hands-on-9-authentication-and-secure-coding). The dashboard fetches persisted data from the API; it does not contain sample device data. Admin users can register devices and update status; viewer accounts have read-only access. Search, status, and device-type filters are sent to `GET /devices`; summary cards remain based on the full inventory from `GET /devices/summary`.

Device ID is optional because the API generates a UUID when it is omitted. Device names are required, device types are `router`, `switch`, or `server`, and addresses must be IPv4. The dashboard does not include pagination controls.

Device and alert analytics are loaded from `GET /analytics/devices`, including grouped type/status counts, total alerts, repeated-alert devices, and latest alerts. Analytics values are not hardcoded in React.
