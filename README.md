# Ad Bloom — AI Product Photo-to-Ad Studio

**Ad Bloom** transforms ordinary phone photos of products into high-converting, ready-to-post social media and e-commerce advertisements in seconds.

## ✨ Key Features
- **Multi-Angle Product Understanding:** Upload up to 4 product views (Front, Side, Back, Detail) with optional seller notes for complete visual accuracy.
- **Zero-Distortion Studio Mode:** Local `rembg` background removal (`u2netp` by default) + `Pillow` compositing keeps real product pixels crisp with HD canvases, realistic drop shadows, and light sharpening.
- **Interactive Lifestyle Mode:** Requests a lifestyle scene via the configured image model; if image generation is unavailable or quota-limited, it falls back cleanly to the studio composition instead of failing the job.
- **Smart Pricing & Discount Overlays:** Validates pricing, auto-calculates `% OFF` badges, and renders discounted vs. strikethrough original pricing on the ad.
- **Bilingual Copy & SEO Pack:** Generates professional product descriptions, social captions (English, Urdu, or Bilingual), hashtags, SEO keywords, and CTAs.
- **Platform Formats:** `instagram_post` (1920×1920), `instagram_story` (1080×1920), `facebook_ad` (1920×1080), and `daraz_listing` (1920×1920).
- **Resilient AI Routing:** Priority-ordered provider pool with fallback, per-task image cooldowns, result caching, and local copy fallback when all AI providers are unavailable.

## 🛠 Tech Stack
- **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS
- **Backend:** Python 3.11, FastAPI, `rembg` (ONNX), `Pillow`, `numpy`, `scipy`
- **AI Defaults:** Gemini `gemini-3.5-flash-lite` for text/vision, `gemini-nano-banana-3` for optional image generation; Groq `openai/gpt-oss-20b`; OpenRouter `google/gemini-3.5-flash-lite`

## 🚀 Quick Local Setup
1. **Backend:**
   ```bash
   cd backend
   cp .env.example .env  # Add your GEMINI_API_KEY
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 7860
   ```
2. **Frontend:**
   ```bash
   cd frontend
   cp .env.example .env.local
   npm install
   npm run dev
   ```

## 🔌 API Overview
- `POST /api/generate` — multipart form: `product_images` (up to 4; `file` also accepted for backwards compatibility), `reference_wear_images`, `product_name`, `raw_description`, `style`, `platform`, `language`, `currency`, `original_price`, `discounted_price`, `is_interactive`. Returns `202` with `job_id`.
- `GET /api/jobs/{job_id}` — polling response includes status, asset URLs (`original_url`, `cutout_url`, `ad_url`, `lifestyle_url`), copy fields (`headline`, `caption`, `professional_description`, `hashtags`, `seo_keywords`, `cta`, `badge`), pricing fields (`discount_badge`, `original_price`, `discounted_price`, `currency`), and `error`.
- `POST /api/lifestyle-image` — generates a lifestyle scene URL or returns `503` when the image provider quota/configuration is unavailable.
- `GET /api/ai/providers` — reports configured providers, models, capabilities, availability, and cooldowns.
- `GET /health` — health check.

## ⚙️ Configuration
Configuration is documented in the sample env files:

| File | Setting | Used for |
| --- | --- | --- |
| `backend/.env.example` | `GEMINI_API_KEY`, `GEMINI_MODEL` | Gemini copy/product understanding (default `gemini-3.5-flash-lite`) |
| `backend/.env.example` | `GEMINI_IMAGE_MODEL` | Optional Gemini image model (default `gemini-nano-banana-3`; needs image quota) |
| `backend/.env.example` | `GROQ_API_KEY`, `GROQ_MODEL` | Optional fast Groq fallback (default `openai/gpt-oss-20b`) |
| `backend/.env.example` | `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | Optional OpenRouter fallback (default `google/gemini-3.5-flash-lite`) |
| `backend/.env.example` | `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_TEXT_MODEL`, `CLOUDFLARE_IMAGE_MODEL` | Optional Cloudflare Workers AI (requires both token and account ID) |
| `backend/.env.example` | `<KEY>_2`, `<KEY>_3`, … | Backup keys, used in order when an earlier one runs out of quota |
| `backend/.env.example` | `AI_PROVIDER_TIMEOUT`, `AI_IMAGE_TIMEOUT`, `AI_MAX_OUTPUT_TOKENS` | Provider request limits (defaults 15s, 60s, 2048) |
| `backend/.env.example` | `U2NET_HOME`, `REMBG_MODEL` | rembg cache path and model override (default `u2netp`) |
| `backend/.env.example` | `CORS_ORIGINS`, `CORS_ORIGIN_REGEX` | Browser origin allow list for local/HF Spaces frontends |
| `backend/.env.example` | `MAX_UPLOAD_MB`, `JOB_TTL_SECONDS`, `MAX_JOBS` | Upload limit, job/output expiry, and in-memory job cap |
| `backend/.env.example` | `PORT` | Informational; Docker/HF Spaces uses port `7860` |
| `frontend/.env.example` | `NEXT_PUBLIC_API_URL` | Browser-side backend URL (`http://localhost:7860` locally) |

### AI Provider Pool setup
AI tasks are routed through a provider pool (`backend/app/ai/`) with automatic fallback. To enable providers, copy `backend/.env.example` to `backend/.env` and fill in at least one API key. Providers without credentials are skipped; the app falls back to local default copy generation when no provider is available.

1. Copy `backend/.env.example` to `backend/.env`.
2. Set `GEMINI_API_KEY`. Optionally add Groq, OpenRouter, or Cloudflare credentials for additional fallbacks.
3. Run the backend as usual (`uvicorn app.main:app`).
4. Check `GET /api/ai/providers` to confirm models, availability, and cooldowns.

Image-processing operations (background removal, Pillow composition, drop shadows, pricing, text rendering) stay local and do not consume AI quota. Gemini image generation on free-tier keys may return `429` with zero image quota; interactive jobs detect this, log a warning, and continue with the studio composition.

Setup notes:
- Copy `backend/.env.example` to `backend/.env` and add real keys locally only.
- Copy `frontend/.env.example` to `frontend/.env.local`; point `NEXT_PUBLIC_API_URL` at the deployed Space when testing remotely.
- On Hugging Face Spaces, set provider keys under **Settings → Variables and secrets** as Space Secrets, and set `CORS_ORIGINS` to your frontend origin(s).
- Never commit `.env`, `.env.local`, API keys, `node_modules/`, `.next/`, or generated images.

## 🧪 Tests
From the repository root:

```bash
python -m pytest backend/tests
```

## 📦 Large model file
`backend/.u2net/` is ignored by `.gitignore`, and models are downloaded at runtime / Docker build. If `backend/.u2net/u2net.onnx` was previously committed, untrack it with `git rm --cached backend/.u2net/u2net.onnx`; use Git LFS or rewrite history if an existing remote commit already contains the ~168 MB file.
