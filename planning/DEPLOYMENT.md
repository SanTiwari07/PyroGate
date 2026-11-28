# Deployment & Operations Specification — PyroGate

[Documentation index](../docs/README.md) | [Current implementation checkpoint](PROTOTYPE_STATUS.md)


**Core Requirement:** Remote Arbiter Hacks V1 judges must test the live web app, real ONNX backend, and public Wokwi ESP32 simulation in an incognito browser **without** `localhost`, private credentials, or physical USB hardware.

---

## Current implementation

The verified deployment is local Windows startup through `start.ps1`, including `-Offline` after setup. Cloud hosting, Docker examples and provider pricing below are historical proposals and have not been qualified by the current documentation run. Use the root README and `.env.example` for actual startup and configuration.

## Reading this document

This document retains engineering requirements and historical planning context. Proposed features, target metrics, hosting options and budgets are not evidence of implementation or current service availability. The current local prototype uses experimental ONNX inference with quarantine-or-hold uploads, labeled diagnostic fixtures and separately identified controller simulation. Consult the checkpoint above for executed verification; later accepted ADRs resolve conflicts with earlier plans.


## 1. Hosting Strategy & Free-Tier Analysis

| Component | Recommended Host | Alternative | Free-Tier Constraints & Mitigation |
| :--- | :--- | :--- | :--- |
| **Frontend SPA** (`frontend/`) | **Vercel** | Netlify / Cloudflare Pages | Static Vite build; global HTTPS CDN; zero cold starts; configure `VITE_API_BASE_URL` & `VITE_WOKWI_PROJECT_URL` in Vercel env vars. |
| **Backend + ONNX + SQLite** (`backend/`) | **Deployxa** (if credits active) or **Hugging Face Spaces (Docker SDK)** | **Render Web Service** | Render free tier sleeps after 15 min idle (20–40s cold start) and caps RAM at `512 MB` (tight for OpenCV + ONNX + Uvicorn). HF Spaces free CPU basic offers `2 vCPU / 16 GB RAM` (`7860` port) with much safer memory headroom! |
| **Hardware Simulation** (`wokwi/PyroGate/`) | **Wokwi Public Project** (`wokwi.com`) | `wokwi-cli` local/CI evidence | Unlimited public browser runs; verify `Wokwi-GUEST` outbound HTTPS to deployed backend URL. |

---

## 2. Environment Variables

### Backend (`.env.example`)
```env
PORT=8000
MODEL_PATH=/app/models/pyro_detector.onnx
MODEL_META_PATH=/app/models/metadata.json
DB_PATH=/app/data/pyrogate.db
FRAME_DIR=/app/data/frames
MAX_STORED_FRAMES=500
CORS_ALLOWED_ORIGINS=https://pyrogate.vercel.app
DEVICE_DEMO_TOKEN=change-me-optional-demo-scope
ONNX_INTRA_THREADS=2
RATE_LIMIT_INSPECT_PER_MIN=30
```

### Frontend (`frontend/.env.example`)
```env
VITE_API_BASE_URL=https://your-pyrogate-backend.example.com
VITE_WOKWI_PROJECT_URL=https://wokwi.com/projects/YOUR_PROJECT_ID
```

---

## 3. Production Docker Configuration (`backend/Dockerfile`)

- **Base Image:** `python:3.12-slim`
- **System Deps:** Minimal `libglib2.0-0` / `libgl1` only if needed by OpenCV (note `opencv-python-headless` avoids X11!).
- **Lean Dependencies:** Install `fastapi`, `uvicorn[standard]`, `onnxruntime`, `opencv-python-headless`, `numpy`, `python-multipart`, `pydantic-settings` — **exclude** `torch`, `torchvision`, `ultralytics` from runtime container to keep image `< 450 MB` and boot `< 5 s`.
- **Healthcheck:** `HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz')" || exit 1`
- **Non-Root User:** Run Uvicorn as non-root `appuser` (`--workers 1` so in-memory temporal vote & SQLite write lock stay coherent in single process).

---

## 4. Database Persistence & Ephemeral Disk Mitigation

- On stateless containers (HF Spaces / Render free), local `/app/data/pyrogate.db` resets on container rebuild/sleep.
- **Mitigation:** Initialize schema + optional pre-seeded demo reference sample (clearly flagged or clean boot) idempotently on startup, cap saved frames at `MAX_STORED_FRAMES=500`, and attach a persistent volume if deploying on Deployxa/Render paid disk. Document exact persistence behavior transparently.

---

## 5. HTTPS, CORS, Cold-Start & Rollback

- **HTTPS & CORS:** Both Vercel and backend host serve valid TLS (`https://`); `CORS_ALLOWED_ORIGINS` strictly lists the deployed Vercel origin (never `*` with credentials).
- **Cold-Start Handling:** Frontend polls `GET /healthz` on mount; if initial response takes `> 2 s`, displays `"Warming up edge inference container..."` spinner and retries cleanly; pre-warm backend 10 minutes before filming demo video.
- **Monitoring & Logging:** Structured JSON stdout logs inspected via host log viewer; uptime ping check before Dec 19 submission.
- **Rollback Plan:** Keep tagged Docker image / Git release (`v1.0-freeze` on Dec 14). If a post-freeze hotfix breaks `/healthz`, immediately redeploy previous known-good Git commit on Vercel & backend host.

---

## 6. Deployment Verification Checklist

1. Open deployed Vercel URL in a **fresh incognito browser** (DevTools Network tab open).
2. Confirm `0` requests to `localhost` or `127.0.0.1`.
3. Confirm `/healthz` returns `200 OK` (`onnx_ready: true`, `db_ready: true`).
4. Run 1-click preset inspection (`pet_bottle` & `li_ion_cell`), upload a custom image, and verify Digital Twin updates + Audit Ledger row persists.
5. Click **"Open Interactive Hardware Simulation"** and verify public Wokwi project loads and runs without login.
