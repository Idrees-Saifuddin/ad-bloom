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
