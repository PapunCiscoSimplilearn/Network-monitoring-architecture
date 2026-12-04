# NetPulse Frontend

React + TypeScript + Vite dashboard for the NetPulse FastAPI device inventory.

## Project Structure

- `src/App.tsx`: dashboard state and component composition.
- `src/components/`: dashboard header, inventory, summary, analytics, and registration dialog.
- `src/api/netpulse.ts`: API requests and response validation.
- `src/types.ts`: shared device, analytics, and form types.
- `src/App.css` and `src/index.css`: dashboard and global styles.

Start the backend from the repository root in another terminal:

```bash
cd backend
python -m uvicorn app.main:app --reload
```

Run the frontend from this directory:

```bash
npm install
npm run build
npm run dev
```

Vite proxies `/devices`, `/alerts`, `/health`, and `/analytics` to `http://127.0.0.1:8000`. The dashboard fetches persisted data from the API; it does not contain sample device data. Use **Add Device** to register a device through `POST /devices`. Search, status, and device-type filters are sent to `GET /devices`; the summary cards remain based on the full inventory from `GET /devices/summary`.

Device ID is optional because the API generates a UUID when it is omitted. Device names are required, device types are `router`, `switch`, or `server`, and addresses must be IPv4. The dashboard does not include pagination or status editing.

Device and alert analytics are loaded from `GET /analytics/devices`, including grouped type/status counts, total alerts, repeated-alert devices, and latest alerts. Analytics values are not hardcoded in React.
