# Ad Bloom — AI-Powered Product Photo-to-Ad Generator

## Overview
**Ad Bloom** is an AI-powered micro-SaaS application designed to convert raw product photographs into high-converting, platform-optimized social media advertisements. By integrating computer vision background removal, image composition, and Large Language Model (LLM) copy generation, Ad Bloom automates the ad creative workflow for e-commerce brands and marketers.

---

## Tech Stack & Architecture

### Backend Stack
- **Framework**: Python 3.11 with `FastAPI` & `Uvicorn`
- **Background Removal**: `rembg` (`onnxruntime` CPU engine with pre-cached `u2net` model)
- **Image Processing**: `Pillow` (PIL) for canvas scaling, background canvas synthesis, badge overlay, and composition
- **AI Copy & Creative Generation**: `google-genai` SDK (`gemini-3.6-flash` / `gemini-2.5-flash-lite`) with structured JSON output
- **Form & File Parsing**: `python-multipart` & `pydantic`
- **Environment Management**: `python-dotenv`

### Target Infrastructure
- **Deployment Platform**: Hugging Face Spaces
- **Environment**: Docker (CPU Runtime)
- **Exposed Port**: `7860`

### Configuration
- **Backend**: `backend/.env.example` documents `GEMINI_API_KEY`, `U2NET_HOME`, and the expected `PORT`.
- **Frontend**: `frontend/.env.example` documents `NEXT_PUBLIC_API_URL` for local and deployed API targets.
- **Hugging Face Spaces**: store the real `GEMINI_API_KEY` as a Space Secret, never in tracked files.
- **Ignored locally**: `.env`, `.env.local`, `node_modules/`, `.next/`, and generated output images.

---

## System Workflow & Data Pipeline

```
[User Request] 
      │ (Upload image + Product Name + Style + Platform + Language)
      ▼
[POST /api/generate] ──► Generates uuid4 Job ID ──► Returns HTTP 202 (Processing)
      │
      ▼ Async Background Task
┌────────────────────────────────────────────────────────────────────────┐
│ 1. Save Original Image to static output folder                          │
│ 2. Background Removal (`rembg.remove` with u2net)                      │
│ 3. Creative Canvas Assembly (Pillow styling for post/story layout)      │
│ 4. AI Ad Copy Generation (Gemini API via `google-genai`)               │
│ 5. Update In-Memory `JOBS[job_id]` Status to "done"                    │
└────────────────────────────────────────────────────────────────────────┘
      │
      ▼ Polling
[GET /api/jobs/{job_id}] ──► Returns Job Output (URLs + Copy Payload)
```

---

## API Endpoints

### 1. `GET /health`
Returns the operational status of the service.
- **Response**: `{"status": "ok"}`

### 2. `POST /api/generate`
Initiates an async ad generation pipeline.
- **Form Data**:
  - `file`: Product image (Multipart file)
  - `product_name`: Name/title of the product
  - `style`: `luxury` | `festive` | `minimal` | `sale` | `outdoor` (Default: `luxury`)
  - `platform`: `instagram_post` (1080x1080) | `instagram_story` (1080x1920) (Default: `instagram_post`)
  - `language`: `en` | `bilingual` (Default: `en`)
- **Response**: `{"job_id": "...", "status": "processing"}`

### 3. `GET /api/jobs/{job_id}`
Returns the current status and output payload for a given job.
- **Response**:
  ```json
  {
    "status": "processing" | "done" | "error",
    "original_url": "/static/outputs/{job_id}_original.png",
    "cutout_url": "/static/outputs/{job_id}_cutout.png",
    "ad_url": "/static/outputs/{job_id}_ad.png",
    "headline": "...",
    "caption": "...",
    "hashtags": ["#...", "#..."],
    "cta": "...",
    "badge": "...",
    "error": null
  }
  ```

---

## Directory Structure
```
/AdBloom
├── CONTEXT.md
└── backend/
    ├── Dockerfile
    ├── requirements.txt
    ├── .env.example
    ├── static/
    │   └── outputs/
    └── app/
        ├── __init__.py
        └── main.py
```
