# Ad Bloom — AI Product Photo-to-Ad Studio

**Ad Bloom** transforms ordinary phone photos of products into high-converting, ready-to-post social media and e-commerce advertisements in seconds.

## ✨ Key Features
- **Multi-Angle Product Understanding:** Upload up to 4 product views (Front, Side, Back, Detail) for complete visual accuracy.
- **Zero-Distortion Studio Mode:** Local `rembg` background removal + Python `Pillow` compositing keeps real product pixels crisp with realistic drop shadows.
- **Interactive Lifestyle Mode:** Generates realistic human-model scenes (wearing apparel/accessories or using laptops/books) via Gemini multimodal generation.
- **Smart Pricing & Discount Overlays:** Auto-calculates `% OFF` badges and renders strikethrough original vs. discounted pricing cleanly.
- **Bilingual Copy & SEO Pack:** Generates professional product descriptions, social captions (English, Urdu, or Bilingual), hashtags, and high-intent search keywords for Instagram, Facebook, and Daraz.

## 🛠 Tech Stack
- **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS
- **Backend:** Python 3.11, FastAPI, `rembg` (ONNX), `Pillow`
- **AI Models:** Google Gemini (`gemini-3.6-flash` & `gemini-nano-banana-3` via Interactions API)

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

## ⚙️ Configuration
Configuration is documented directly in the sample env files so the team can copy them locally:

| File | Setting | Used for |
| --- | --- | --- |
| `backend/.env.example` | `GEMINI_API_KEY` | Google Gemini copy/product understanding/image generation via the AI Provider Pool |
| `backend/.env.example` | `GEMINI_MODEL` | Optional Gemini model override (default `gemini-3.6-flash`) |
| `backend/.env.example` | `GROQ_API_KEY` / `GROQ_MODEL` | Optional Groq provider for fast text tasks (default `llama-3.1-8b-instant`) |
| `backend/.env.example` | `OPENROUTER_API_KEY` / `OPENROUTER_MODEL` | Optional OpenRouter provider for alternative models (default `google/gemini-2.5-flash`) |
| `backend/.env.example` | `CLOUDFLARE_API_TOKEN` / `CLOUDFLARE_WORKERS_MODEL` | Optional Cloudflare Workers AI provider (default model `@cf/aiproxy/gemini-2.5-flash`) |
| `backend/.env.example` | `U2NET_HOME` | Optional local cache path for the pre-downloaded `u2net` model |
| `backend/.env.example` | `PORT` | Informational; Docker/HF Spaces uses port `7860` |
| `frontend/.env.example` | `NEXT_PUBLIC_API_URL` | Browser-side backend URL (`http://localhost:7860` locally) |

### AI Provider Pool setup
AI tasks are routed through a provider pool (`backend/app/ai/`) with automatic fallback. To enable providers, copy `backend/.env.example` to `backend/.env` and fill in at least one API key. Providers without credentials are skipped; the app falls back to local default copy generation when no provider is available.

1. Copy `backend/.env.example` to `backend/.env`.
2. Set `GEMINI_API_KEY` (required for the default flow). Optionally set `GEMINI_MODEL`, `GROQ_API_KEY`/`GROQ_MODEL`, `OPENROUTER_API_KEY`/`OPENROUTER_MODEL`, or `CLOUDFLARE_API_TOKEN`/`CLOUDFLARE_WORKERS_MODEL` to add more providers.
3. Run the backend as usual (`uvicorn app.main:app`).
4. `GET /api/ai/providers` reports configured providers and their current availability.

Image-processing operations (background removal, Pillow composition, drop shadows, pricing, text/logo rendering) stay local and do not consume AI API quota.

Setup notes:
- Copy `backend/.env.example` to `backend/.env` and add your real API key locally only.
- Copy `frontend/.env.example` to `frontend/.env.local`; point `NEXT_PUBLIC_API_URL` at the deployed Space when testing remotely.
- On Hugging Face Spaces, set provider keys (e.g. `GEMINI_API_KEY`) under **Settings → Variables and secrets** as Space Secrets.
- Never commit `.env`, `.env.local`, API keys, `node_modules/`, `.next/`, or generated images.

### Large model file

The `backend/.u2net/u2net.onnx` model used by `rembg` is ~168 MB, which exceeds GitHub's 100 MB file limit. Two options are available:

1. **Ignore it locally** – add `backend/.u2net/` to `.gitignore` (recommended). The model will still be used at runtime because the Dockerfile and the Python code reference that path.

2. **Use Git LFS** – if you want the model to be part of the repo, enable Git LFS (`git lfs track "backend/.u2net/u2net.onnx"`) and push using LFS. This requires LFS setup on the repository.

For most users, option 1 is simpler and keeps the repo size small.
