# Network Monitoring API

A small FastAPI modular monolith for managing network devices. Device data is held in memory and resets when the process restarts; no database is configured.

Install the dependencies and start the development server from the project root:

```bash
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`, with interactive documentation at `/docs`. Run tests with `pytest`.