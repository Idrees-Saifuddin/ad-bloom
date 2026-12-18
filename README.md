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
| `backend/.env.example` | `GEMINI_API_KEY` | Google Gemini copy/lifestyle generation via `google-genai` |
| `backend/.env.example` | `U2NET_HOME` | Optional local cache path for the pre-downloaded `u2net` model |
| `backend/.env.example` | `PORT` | Informational; Docker/HF Spaces uses port `7860` |
| `frontend/.env.example` | `NEXT_PUBLIC_API_URL` | Browser-side backend URL (`http://localhost:7860` locally) |

Setup notes:
- Copy `backend/.env.example` to `backend/.env` and add your real API key locally only.
- Copy `frontend/.env.example` to `frontend/.env.local`; point `NEXT_PUBLIC_API_URL` at the deployed Space when testing remotely.
- On Hugging Face Spaces, set `GEMINI_API_KEY` under **Settings → Variables and secrets** as a Space Secret.
- Never commit `.env`, `.env.local`, API keys, `node_modules/`, `.next/`, or generated images.
