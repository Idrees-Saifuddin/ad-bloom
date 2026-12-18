import os
import io
import uuid
import json
import re
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from rembg import remove, new_session

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ad_bloom")

# Initialize FastAPI App
app = FastAPI(
    title="Ad Bloom API",
    description="AI-powered Product Photo-to-Ad Generator",
    version="1.0.0"
)

# Enable CORS for all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup directories
BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
OUTPUT_DIR = STATIC_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Mount /static directory to serve generated images
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# In-memory storage for jobs
JOBS: Dict[str, Dict[str, Any]] = {}

# Initialize rembg session once for fast inference
REMBG_SESSION = new_session("u2net")


# Pydantic Schemas
class GenerateResponse(BaseModel):
    job_id: str
    status: str

class JobStatusResponse(BaseModel):
    status: str
    original_url: Optional[str] = None
    cutout_url: Optional[str] = None
    ad_url: Optional[str] = None
    headline: Optional[str] = None
    caption: Optional[str] = None
    hashtags: Optional[List[str]] = None
    cta: Optional[str] = None
    badge: Optional[str] = None
    error: Optional[str] = None


# Helper: Gemini AI Copy Generation
def generate_ai_ad_copy(product_name: str, style: str, platform: str, language: str) -> Dict[str, Any]:
    """
    Generates structured ad copy using google-genai SDK with Gemini model.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    style_key = style.strip().lower()
    style_prompt = (
        "Auto (choose the most fitting aesthetic for this product)"
        if style_key == "auto"
        else style
    )
    
    prompt = f"""
You are an expert e-commerce copywriter. Create a high-converting social media ad campaign for the product described below:
- Product Name: {product_name}
- Aesthetic/Style: {style_prompt}
- Social Media Platform: {platform}
- Target Language: {language} (If 'bilingual', provide headline/caption in English with a secondary translated tagline).

Return ONLY a valid raw JSON object without markdown formatting, code blocks, or extra text:
{{
  "headline": "A short, punchy 3-6 word headline",
  "caption": "An engaging 2-3 sentence ad caption highlighting benefits and value proposition.",
  "hashtags": ["#tag1", "#tag2", "#tag3", "#tag4", "#tag5"],
  "cta": "Call to action button phrase (e.g. Shop Now, Claim Offer, Explore Collection)",
  "badge": "A short badge text (2-4 words, e.g. PREMIUM QUALITY, LIMITED EDITION, 30% OFF)"
}}
"""

    if api_key:
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            
            # Try interaction client API or standard models API
            response_text = ""
            if hasattr(client, "interactions") and hasattr(client.interactions, "create"):
                response = client.interactions.create(
                    model="gemini-3.6-flash",
                    input=prompt
                )
                response_text = getattr(response, "text", str(response))
            else:
                response = client.models.generate_content(
                    model="gemini-3.6-flash",
                    contents=prompt
                )
                response_text = response.text

            # Clean JSON response
            cleaned_text = response_text.strip()
            if cleaned_text.startswith("```"):
                cleaned_text = re.sub(r"^```(?:json)?\n?", "", cleaned_text)
                cleaned_text = re.sub(r"\n?```$", "", cleaned_text)
            
            parsed_data = json.loads(cleaned_text)
            return {
                "headline": parsed_data.get("headline", f"Discover {product_name}"),
                "caption": parsed_data.get("caption", f"Elevate your experience with {product_name}. Crafted for quality and elegance."),
                "hashtags": parsed_data.get("hashtags", ["#Product", "#ShopNow", "#Trending", "#AdBloom"]),
                "cta": parsed_data.get("cta", "Shop Now"),
                "badge": parsed_data.get(
                    "badge",
                    "FEATURED SELECTION" if style_key == "auto" else f"{style.upper()} COLLECTION",
                )
            }
        except Exception as e:
            logger.warning(f"Gemini API call warning/fallback: {e}")

    # Fallback default ad copy generator
    style_badges = {
        "auto": "FEATURED SELECTION",
        "luxury": "EXCLUSIVE EDITION",
        "festive": "FESTIVE SPECIAL",
        "minimal": "ESSENTIAL COLLECTION",
        "sale": "LIMITED TIME OFFER",
        "outdoor": "FRESH ARRIVAL"
    }
    
    style_headlines = {
        "auto": f"Discover {product_name}",
        "luxury": f"Unmatched Elegance: {product_name}",
        "festive": f"Celebrate in Style with {product_name}",
        "minimal": f"Pure Simplicity. {product_name}",
        "sale": f"Huge Savings on {product_name}",
        "outdoor": f"Explore More with {product_name}"
    }

    style_hashtag = "#Featured" if style_key == "auto" else f"#{style.strip().capitalize()}Style"

    return {
        "headline": style_headlines.get(style_key, f"Introducing {product_name}"),
        "caption": f"Experience superior quality and design with {product_name}. Perfect for modern lifestyles and crafted to impress.",
        "hashtags": [f"#{product_name.replace(' ', '')}", style_hashtag, "#ShopOnline", "#AdBloom", "#MustHave"],
        "cta": "Get 30% Off Today" if style_key == "sale" else "Shop Now",
        "badge": style_badges.get(style_key, "SPECIAL SELECTION")
    }


# Helper: Canvas Composition with Pillow
def compose_ad_image(cutout_img: Image.Image, product_name: str, style: str, platform: str, badge_text: str, headline_text: str) -> Image.Image:
    """
    Synthesizes background design, applies shadow effects, and overlays product cutout with typography.
    """
    # Canvas Sizing
    if platform == "instagram_story":
        width, height = 1080, 1920
    else:
        width, height = 1080, 1080

    # Color Schemes based on style
    palettes = {
        "luxury": {
            "bg_top": (20, 20, 25),
            "bg_bottom": (45, 38, 28),
            "accent": (212, 175, 55),
            "text": (255, 255, 255),
            "badge_bg": (212, 175, 55),
            "badge_fg": (0, 0, 0)
        },
        "festive": {
            "bg_top": (120, 15, 30),
            "bg_bottom": (50, 5, 15),
            "accent": (255, 215, 0),
            "text": (255, 255, 255),
            "badge_bg": (255, 215, 0),
            "badge_fg": (120, 15, 30)
        },
        "minimal": {
            "bg_top": (245, 243, 238),
            "bg_bottom": (230, 226, 218),
            "accent": (60, 60, 60),
            "text": (30, 30, 30),
            "badge_bg": (40, 40, 40),
            "badge_fg": (255, 255, 255)
        },
        "sale": {
            "bg_top": (220, 38, 38),
            "bg_bottom": (153, 27, 27),
            "accent": (254, 240, 138),
            "text": (255, 255, 255),
            "badge_bg": (254, 240, 138),
            "badge_fg": (153, 27, 27)
        },
        "outdoor": {
            "bg_top": (30, 81, 40),
            "bg_bottom": (15, 45, 22),
            "accent": (234, 179, 8),
            "text": (255, 255, 255),
            "badge_bg": (234, 179, 8),
            "badge_fg": (20, 50, 25)
        }
    }

    theme_key = style.strip().lower()
    if theme_key == "auto":
        theme_key = "luxury"
    theme = palettes.get(theme_key, palettes["luxury"])

    # Build Vertical Linear Gradient Canvas
    base = Image.new("RGB", (width, height), theme["bg_top"])
    draw = ImageDraw.Draw(base)

    for y in range(height):
        r = int(theme["bg_top"][0] + (theme["bg_bottom"][0] - theme["bg_top"][0]) * (y / height))
        g = int(theme["bg_top"][1] + (theme["bg_bottom"][1] - theme["bg_top"][1]) * (y / height))
        b = int(theme["bg_top"][2] + (theme["bg_bottom"][2] - theme["bg_top"][2]) * (y / height))
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Add subtle graphic aesthetic shapes/accents
    accent_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    accent_draw = ImageDraw.Draw(accent_layer)
    accent_color = theme["accent"] + (35,) # 35 opacity

    if theme_key in ["luxury", "minimal"]:
        # Frame border
        accent_draw.rectangle([40, 40, width - 40, height - 40], outline=accent_color, width=4)
    elif theme_key == "festive":
        # Decorative corners
        accent_draw.ellipse([-100, -100, 300, 300], fill=accent_color)
        accent_draw.ellipse([width - 300, height - 300, width + 100, height + 100], fill=accent_color)
    elif theme_key == "sale":
        # Diagonal banner highlight
        accent_draw.polygon([(0, 0), (width, height // 3), (width, height // 3 + 150), (0, 150)], fill=accent_color)

    base = Image.alpha_composite(base.convert("RGBA"), accent_layer).convert("RGB")

    # Resize Product Cutout Proportionally
    max_prod_w = int(width * 0.70)
    max_prod_h = int(height * 0.45 if platform == "instagram_story" else height * 0.55)
    
    cutout_w, cutout_h = cutout_img.size
    scale = min(max_prod_w / cutout_w, max_prod_h / cutout_h)
    new_w, new_h = max(1, int(cutout_w * scale)), max(1, int(cutout_h * scale))
    resized_cutout = cutout_img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    # Generate Drop Shadow for Product
    shadow_mask = resized_cutout.split()[3]
    shadow = Image.new("RGBA", resized_cutout.size, (0, 0, 0, 140))
    shadow_canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    
    # Position product in canvas center-ish
    prod_x = (width - new_w) // 2
    prod_y = (height - new_h) // 2 + (40 if platform == "instagram_story" else 20)
    
    shadow_canvas.paste(shadow, (prod_x + 15, prod_y + 25), mask=shadow_mask)
    shadow_canvas = shadow_canvas.filter(ImageFilter.GaussianBlur(25))

    # Composite Shadow & Product onto Base
    ad_canvas = Image.alpha_composite(base.convert("RGBA"), shadow_canvas)
    ad_canvas.paste(resized_cutout, (prod_x, prod_y), mask=resized_cutout)

    # Draw Badge & Text Overlay
    final_draw = ImageDraw.Draw(ad_canvas)

    # Draw Badge
    badge_x, badge_y = 70, 70
    badge_w, badge_h = 280, 50
    final_draw.rounded_rectangle([badge_x, badge_y, badge_x + badge_w, badge_y + badge_h], radius=10, fill=theme["badge_bg"])
    
    # Try default font
    try:
        font_badge = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
        font_title = ImageFont.truetype("DejaVuSans-Bold.ttf", 46)
        font_sub = ImageFont.truetype("DejaVuSans.ttf", 26)
    except IOError:
        font_badge = ImageFont.load_default()
        font_title = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    # Draw Badge Text
    final_draw.text((badge_x + 20, badge_y + 13), badge_text.upper(), fill=theme["badge_fg"], font=font_badge)

    # Draw Headline / Title at Bottom or Top
    text_y = height - (240 if platform == "instagram_story" else 180)
    
    # Title shadow & text
    final_draw.text((width // 2 + 2, text_y + 2), product_name.upper(), fill=(0, 0, 0), font=font_title, anchor="mm")
    final_draw.text((width // 2, text_y), product_name.upper(), fill=theme["text"], font=font_title, anchor="mm")

    # Headline Subtitle
    final_draw.text((width // 2, text_y + 60), headline_text, fill=theme["accent"], font=font_sub, anchor="mm")

    return ad_canvas.convert("RGB")


# Async Background Pipeline Task
def run_ad_generation_pipeline(job_id: str, original_path: Path, product_name: str, style: str, platform: str, language: str):
    try:
        logger.info(f"Starting pipeline for Job ID: {job_id}")

        # 1. Load Original Image
        with Image.open(original_path) as img:
            original_img = img.convert("RGBA")

        # 2. Remove Background using rembg
        logger.info(f"Processing background removal for Job ID: {job_id}")
        cutout_img = remove(original_img, session=REMBG_SESSION)
        
        cutout_filename = f"{job_id}_cutout.png"
        cutout_path = OUTPUT_DIR / cutout_filename
        cutout_img.save(cutout_path, format="PNG")

        # 3. Generate AI Copy with Gemini
        logger.info(f"Generating AI copy for Job ID: {job_id}")
        copy_data = generate_ai_ad_copy(product_name, style, platform, language)

        # 4. Synthesize Creative Ad Canvas with Pillow
        logger.info(f"Composing final ad creative image for Job ID: {job_id}")
        ad_img = compose_ad_image(
            cutout_img=cutout_img,
            product_name=product_name,
            style=style,
            platform=platform,
            badge_text=copy_data.get("badge", style.upper()),
            headline_text=copy_data.get("headline", "")
        )

        ad_filename = f"{job_id}_ad.png"
        ad_path = OUTPUT_DIR / ad_filename
        ad_img.save(ad_path, format="PNG")

        # 5. Update Job Status to done
        JOBS[job_id] = {
            "status": "done",
            "original_url": f"/static/outputs/{job_id}_original.png",
            "cutout_url": f"/static/outputs/{cutout_filename}",
            "ad_url": f"/static/outputs/{ad_filename}",
            "headline": copy_data.get("headline"),
            "caption": copy_data.get("caption"),
            "hashtags": copy_data.get("hashtags"),
            "cta": copy_data.get("cta"),
            "badge": copy_data.get("badge"),
            "error": None
        }
        logger.info(f"Pipeline completed successfully for Job ID: {job_id}")

    except Exception as e:
        logger.error(f"Pipeline failed for Job ID {job_id}: {str(e)}", exc_info=True)
        JOBS[job_id] = {
            "status": "error",
            "original_url": f"/static/outputs/{job_id}_original.png",
            "cutout_url": None,
            "ad_url": None,
            "headline": None,
            "caption": None,
            "hashtags": None,
            "cta": None,
            "badge": None,
            "error": str(e)
        }


# API Endpoints
@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/generate", status_code=status.HTTP_202_ACCEPTED, response_model=GenerateResponse)
async def generate_ad(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    product_name: str = Form(...),
    style: str = Form("auto"),
    platform: str = Form("instagram_post"),
    language: str = Form("en")
):
    """
    Accepts product image and settings, initializes an async background job, and returns job_id.
    """
    if not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File provided must be an image."
        )

    job_id = str(uuid.uuid4())
    original_filename = f"{job_id}_original.png"
    original_path = OUTPUT_DIR / original_filename

    # Save uploaded file asynchronously
    contents = await file.read()
    with open(original_path, "wb") as f:
        f.write(contents)

    # Initialize Job state
    JOBS[job_id] = {
        "status": "processing",
        "original_url": f"/static/outputs/{original_filename}",
        "cutout_url": None,
        "ad_url": None,
        "headline": None,
        "caption": None,
        "hashtags": None,
        "cta": None,
        "badge": None,
        "error": None
    }

    # Dispatch background task so HTTP request returns immediately
    background_tasks.add_task(
        run_ad_generation_pipeline,
        job_id=job_id,
        original_path=original_path,
        product_name=product_name,
        style=style,
        platform=platform,
        language=language
    )

    return {"job_id": job_id, "status": "processing"}


@app.get("/api/jobs/{job_id}", response_model=JobStatusResponse)
def get_job_status(job_id: str):
    """
    Retrieves the status and generated ad assets for a given job ID.
    """
    if job_id not in JOBS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job ID not found."
        )
    return JOBS[job_id]
