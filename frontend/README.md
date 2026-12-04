# NetPulse Frontend

React + TypeScript + Vite dashboard for the NetPulse FastAPI device inventory.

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

Vite proxies `/devices`, `/alerts`, and `/health` to `http://127.0.0.1:8000`. The dashboard fetches the persisted device list from the API; it does not contain sample device data.
