# GlycoAdapt public demo deployment

This setup uses Vercel for the Vite frontend, Render for the FastAPI backend, and Supabase PostgreSQL for persistent account/history storage. Free-tier limits can change; Render free services may sleep and model loading may exceed their memory limit. This is a student/research demo, not a clinical service. Do not use real patient data or real Nightscout credentials until security, privacy, and clinical validation have been completed.

## 1. Create the database (Supabase)
1. Create a free project at https://supabase.com/.
2. Open Project Settings -> Database -> Connection string -> URI.
3. Copy the connection URI. If it contains `[YOUR-PASSWORD]`, replace that placeholder with the database password. Keep it private.

## 2. Deploy the API (Render)
1. Push this project to GitHub.
2. In Render, choose New -> Blueprint and select this repository (or create a Web Service manually).
3. For a manual service use Root Directory `backend`, Build Command `pip install -r requirements.txt`, Start Command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
4. Add environment variable `DATABASE_URL` with the Supabase connection URI.
5. Deploy and copy the API URL, e.g. `https://your-api.onrender.com`.
6. Check `https://your-api.onrender.com/api/health`.

## 3. Deploy the frontend (Vercel)
1. Import the same GitHub repository into Vercel.
2. Set Root Directory to `frontend`. Framework should be Vite. Build command `npm run build`; output directory `dist`.
3. Add environment variable `VITE_API_URL` with the Render API URL (no trailing slash), e.g. `https://your-api.onrender.com`.
4. Deploy and copy the public Vercel URL.

## 4. Connect CORS
1. In Render -> your API service -> Environment, set `CORS_ORIGINS` to the exact Vercel URL, e.g. `https://your-app.vercel.app` (no trailing slash).
2. Save changes and let Render redeploy.
3. Open the Vercel site and test registration, login, demo readings, manual readings, and prediction history.

## Notes
- Local development continues to use SQLite when `DATABASE_URL` is empty. Production uses PostgreSQL when it is set.
- Do not commit `.env` files or paste database URLs/passwords into chat.
- Render free instances may sleep when idle. The first request can be slow. The model is loaded at API startup; if the service runs out of memory, this backend will need a host with more RAM or a smaller/optimized inference runtime.
- This project stores password hashes, not plaintext passwords. Still use unique demo passwords and do not collect real health data for a public student demo.
