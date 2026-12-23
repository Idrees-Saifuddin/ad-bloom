# Ad Bloom: Phase 2, 48-hour plan

Read sections 0–3 first. Then do your tasks in order.

## 0. Goal and limits
Two people carry the code. Three help with testing and presentation. The clock is 48 hours, about 55–60 useful hours between the two main members. All hour figures are rough guesses, assuming AI coding tools.

**Build:** smarter ads with user instructions, text posts with cover images, Google login with history, dev.to publishing, deployment.

**Do not build:** Instagram or Facebook posting (needs Meta review), Facebook login, LinkedIn posting (bonus only), resume reader or maker, video, payments.

**If behind, drop in this order:** task F (dev.to), then task E (login and history). Never drop C or D.

| Hours | Person 1 (backend) | Person 2 (frontend) |
|---|---|---|
| 0–4 | Tasks A, B | Run the project, task C frontend |
| 4–14 | Task C | Task C, then task D page |
| 14–24 | Task D, first deploy | Task D, test on phone |
| 24–36 | Task E backend | Task E frontend, task F |
| 36 | **Stop adding features** | **Stop adding features** |
| 36–48 | Fix bugs, deploy, rehearse | Fix bugs, polish, record backup demo |

## 1. Set up your computer (everyone who runs the app)
Install [Git](https://git-scm.com), [Python 3.11](https://www.python.org/downloads/), [Node.js 22](https://nodejs.org) and [VS Code](https://code.visualstudio.com). On Windows, use WSL (Ubuntu).

```bash
git clone https://github.com/Idrees-Saifuddin/ad-bloom.git
cd ad-bloom
git switch plan/phase2

# Terminal 1: backend
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt pytest
cp .env.example .env          # then put your keys in .env
uvicorn app.main:app --port 7860

# Terminal 2: frontend
cd frontend
cp .env.example .env.local
npm install
npm run dev
```
Open <http://localhost:3000>. The first start downloads an image model and takes a few minutes.

## 2. Working with an AI assistant (works for non-coders)
Make a branch for each task:
```bash
git switch plan/phase2 && git pull
git switch -c feat/task-c
```
Paste this into Copilot, opencode or similar, changing the letter:

> Read PHASE2_TODO.md and do task C only. Read every file the task names before editing.
> Tell me your plan in simple words first and wait for my OK.
> Never commit `.env` or any key. No AI co-author lines. Do not touch `main`.
> Do not break existing features. Add tests. Then run `cd backend && python -m pytest` and
> `cd frontend && npm run typecheck && npm run build` and show me the results.

Then do the task's **Check it** steps yourself in the browser. If something fails, paste the full error back to the assistant. When it works:
```bash
git add -A
git status                      # make sure no .env file is listed
git commit -m "Task C: user instructions"
git push -u origin feat/task-c
```
On GitHub open a pull request **into `plan/phase2`**. The other main member reviews and merges it.

## 3. Map of the code
| File | What it does |
|---|---|
| `frontend/src/app/page.tsx` | The whole screen (about 4,000 lines). `handleGenerate` sends the form. Put new screens in new files |
| `backend/app/main.py` | All API routes, job storage, both ad pipelines |
| `backend/app/studio_photo.py` | Redraws the photo with Cloudflare; `_band_lines` writes price text |
| `backend/app/compose.py`, `templates.py` | Draw text on ads (single and variation layouts) |
| `backend/app/ai/multi_variation.py` | 3 and 5 variations |
| `backend/app/ai/services.py` | Prompts for copy and photo analysis |
| `backend/app/ai/pool.py`, `providers.py`, `config.py`, `keys.py` | AI providers and key rotation |
| `backend/.env` | Your keys and settings. Never commit |

Ask the AI for text like this: `get_pool().execute("marketing_content", request={"prompt": prompt})`. It returns text, or `None` if every provider failed. Always handle `None`.

## 4. Task A: keys and settings (Person 1, 1 hour)
Extra keys are `NAME_2`, `NAME_3`. A Cloudflare token and account ID with the same number belong together. Use keys your team members own.

| Provider | Where to get the key | Setting |
|---|---|---|
| Google Gemini | <https://aistudio.google.com/apikey> → Create API key | `GEMINI_API_KEY` |
| Groq | <https://console.groq.com/keys> | `GROQ_API_KEY` |
| OpenRouter | <https://openrouter.ai/keys> | `OPENROUTER_API_KEY` |
| Cloudflare | <https://dash.cloudflare.com> → Workers AI → Use REST API | `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` |

Gemini image generation was refused on our keys; images come from Cloudflare.

**Check it:** open <http://localhost:7860/api/ai/providers>. Your providers show `"available": true`.

## 5. Task B: cheaper image model (Person 1 + a helper, 1–2 hours)
Cloudflare gives 10,000 free units per account per day, reset at 05:00 Pakistan time.

| Model | About units per 1024×1024 image | Free images per day |
|---|---|---|
| `flux-2-klein-9b` (current) | 1,400–1,550 | about 6 |
| `flux-2-klein-4b` | about 110 | about 90 |

Estimates from the [pricing page](https://developers.cloudflare.com/workers-ai/platform/pricing/). Text calls use the same allowance.

1. In `backend/.env` add `CLOUDFLARE_EDIT_MODEL=@cf/black-forest-labs/flux-2-klein-4b`. Restart the backend.
2. A helper makes the same 10 products on both models and compares colour, shape and printed text.
3. Keep the winner and add the line to `backend/.env.example`.

## 6. Task C: user instructions and smarter ads (12 hours)
Example: "Promo style but no discount tag, dark green background."

**Rule:** code decides what text appears. Never rely on the image model to leave text out.

**Backend**
1. New file `backend/app/instructions.py`:
```python
from typing import Optional
from pydantic import BaseModel

class AdOptions(BaseModel):
    show_price: bool = True
    show_discount: bool = True
    show_headline: bool = True
    show_cta: bool = True
    headline_text: Optional[str] = None
    background_notes: str = ""

def parse_instructions(text: str) -> AdOptions: ...
def apply_options(copy: dict, pricing: dict, options: AdOptions) -> tuple[dict, dict]: ...
```
 - `parse_instructions`: empty text returns `AdOptions()` without calling AI. Otherwise ask the AI for JSON with exactly these keys, parse it (see `_parse_json_object` in `services.py`), and return `AdOptions()` on any failure. Cut input to 300 characters.
 - `apply_options`: return **copies**. Hide discount: set `discount_badge` to `""`, show only the selling price (`original_price` = discounted or original, `discounted_price` = `None`), and clear badges that mention a discount. Hide price: clear both prices.
2. `main.py`: add `custom_instructions: str = Form("")` to `/api/generate` and `/api/variations/generate`. Pass it to `run_ad_generation_pipeline` and `run_multi_variation_pipeline`. Call `apply_options` just before rendering. Store the options with the variation job so regenerate keeps them.
3. `studio_photo.py`: add `background_notes` to the prompt. Add `premium_studio`, `minimalist` and `lifestyle` to `BANDS` so they show price too. Skip the band when it would be empty.
4. `compose.py`, `templates.py`, `ai/multi_variation.py`: these may refill an empty headline, button or badge with a default. Find those fallbacks and make them respect the options.
5. New `backend/tests/test_instructions.py`: hidden discount stays hidden; AI failure gives defaults.

**Frontend** (`page.tsx`)
- Add state `customInstructions`. Under the `raw-description` box add a box labelled "How should your ad look? (optional)", `maxLength={300}`, with three example chips.
- In `handleGenerate` and the regenerate function: `formData.append("custom_instructions", customInstructions.trim())`.
- Include it in the saved draft (`SavedDraft`) and clear it on "Start Fresh".

**Check it:** enter prices 5000 and 3500, choose Promo, type "no discount tag". No "% OFF" appears anywhere on the image, in single and in 3 variations. Repeat for every style.

## 7. Task D: text posts with cover images (12 hours)
**Backend**
1. New `backend/app/posts.py` with `POST /api/posts/generate`, JSON body:
```json
{"topic": "...", "details": "...", "platforms": ["linkedin", "instagram"], "tone": "friendly", "language": "en"}
```
Reply:
```json
{"posts": [{"platform": "linkedin", "title": "...", "body": "...", "hashtags": ["#..."], "cover_url": "/static/outputs/<id>_cover.png"}]}
```
2. Register it in `main.py` with `app.include_router(posts.router)`.
3. Rules per platform:

| Platform | Style | Limit to enforce | Cover size |
|---|---|---|---|
| `linkedin` | Professional, short paragraphs | 3,000 characters | 1200×627 |
| `instagram` | Hook first, hashtags at end | 2,200 characters, 5 hashtags | 1080×1350 |
| `facebook` | Short and friendly | 1,000 characters | 1200×630 |
| `devto` | Markdown article with title | 4 tags | 1000×420 |

4. Tell the AI: use only facts the user gave; never invent numbers, names or results.
5. Draw covers with Pillow (no AI cost): gradient background, wrapped title, optional user logo. Reuse fonts in `app/assets/fonts` and the `_font` helper in `templates.py`. Check Urdu text displays correctly.
6. If the AI returns nothing, reply with HTTP 503 and a clear message.
7. New `backend/tests/test_posts.py` with a fake AI.

**Frontend**
- New `frontend/src/app/posts/page.tsx`: form, platform checkboxes, one card per result with editable text, character count, "Copy" and "Download cover".
- Put the header in `frontend/src/components/Header.tsx` with links "Ads" and "Posts".

**Check it:** one topic, all four platforms. Each post fits its limit, each cover has the right size.

## 8. Task E: Google login and history (10 hours)
**Google setup:** <https://console.cloud.google.com/apis/credentials> → Create credentials → OAuth client ID → Web application. Under "Authorized JavaScript origins" add `http://localhost:3000` and your live address. Copy the Client ID. No client secret is needed for this method.

**Settings**
```
# backend/.env
GOOGLE_CLIENT_ID=...
JWT_SECRET=          # make one: python3 -c "import secrets;print(secrets.token_hex(32))"
DATABASE_URL=sqlite:///./adbloom.db
DAILY_AD_LIMIT=20
# frontend/.env.local
NEXT_PUBLIC_GOOGLE_CLIENT_ID=...
```
Add the empty names to both `.env.example` files. Add `*.db` to `.gitignore`. Add `SQLAlchemy`, `PyMySQL`, `google-auth`, `PyJWT` to `backend/requirements.txt`.

**Database** (`backend/app/db.py`, create tables at startup)

| Table | Columns |
|---|---|
| `users` | `id` int PK; `google_sub` varchar(64) unique; `email` varchar(255); `name` varchar(255); `picture` varchar(500); `created_at` datetime |
| `history` | `id` int PK; `user_id` FK users, indexed; `kind` varchar(10) (`ad` or `post`); `title` varchar(200); `image_url` varchar(500); `text` text; `created_at` datetime |
| `usage_daily` | `user_id` FK users; `day` date; `count` int; primary key (`user_id`, `day`) |

**Backend** (`backend/app/auth.py`)
- `POST /api/auth/google` body `{"credential": "..."}`. Verify with `google.oauth2.id_token.verify_oauth2_token(credential, google.auth.transport.requests.Request(), GOOGLE_CLIENT_ID)`. Create or update the user. Return `{"token": <JWT, 7 days>, "user": {...}}`.
- A dependency `current_user` reads `Authorization: Bearer <token>`. Require it on every `POST /api/*` route except `/api/auth/google`, including analyze and lifestyle image.
- Check and increase `usage_daily` before generating; reply 429 when over the limit.
- `GET /api/history` returns only the current user's rows. `DELETE /api/history/{id}` removes only their own.
- Generated files are deleted after 24 hours (`JOB_TTL_SECONDS`). When an ad or cover finishes, **copy** it to `backend/static/history/<user_id>/<random-uuid>.png` and save that address. Add this folder to `.gitignore`.

**Frontend**
- New `frontend/src/lib/api.ts`: one `apiFetch` function that adds the token. Use it for every API call.
- New `frontend/src/app/login/page.tsx` with the Google button (script `https://accounts.google.com/gsi/client`).
- New `frontend/src/app/history/page.tsx`.

**Check it:** two Google accounts see only their own history. Calling `/api/generate` without a token returns 401.

## 9. Task F: share and dev.to (4 hours)
- Copy, download and share buttons on every result.
- dev.to: the user creates a key at <https://dev.to/settings/extensions> and pastes it in the page. Backend `POST /api/publish/devto` calls `https://dev.to/api/articles` with header `api-key` and body `{"article": {"title": "...", "body_markdown": "...", "tags": [], "published": false}}`.
- Save as **draft** by default. Do not store or log the key. Check the [API docs](https://developers.forem.com/api/v1).

## 10. Deploy on cPanel
**The live site already runs on your cPanel server** (cPanel 134, Apache 2.4, MariaDB 10.11): Apache serves the frontend files and passes API requests to the backend. So you are **updating** a working setup, not building a new one.

**Location:** everything is under `~/public_html/ad-bloom.amafhhsolz.com` (subdomain `ad-bloom.amafhhsolz.com`), and the team has full access.

**Keep private files private.** Because the code is inside `public_html`, the web server must block `.env`, `.git` and `backend/`. These returned 403 when last checked. Do not delete or overwrite the `.htaccess` or server rule that does this. After every deploy, open these in a browser; each must show "Forbidden" or "Not Found", never file contents:
- `https://ad-bloom.amafhhsolz.com/.env`
- `https://ad-bloom.amafhhsolz.com/backend/.env`
- `https://ad-bloom.amafhhsolz.com/.git/config`

The same files are reachable through the main domain (`https://amafhhsolz.com/ad-bloom.amafhhsolz.com/...`), so check those addresses there too.

**Recommended: move the backend and `.env` out of `public_html`**, for example to `~/adbloom/backend` (section 10.3). Apache passes requests to a local port, so the backend does not need to be in a web folder, and a changed server rule then cannot expose your keys. Keep only the built frontend in `public_html`. Run `chmod 600 .env`. Point the start method at the new folder, test, then remove the old copy.

**Still to find out:** how the backend is started and restarted. Write it here: ______

To find out yourself, open cPanel → Terminal and run:
```bash
ps aux | grep [u]vicorn                  # is it visible, and which user runs it?
ls -l /proc/$(pgrep -f uvicorn | head -1)/cwd     # its folder
ls -a ~/public_html/ad-bloom.amafhhsolz.com        # what is there now
crontab -l                               # started by cron?
systemctl list-units | grep -i bloom     # started as a service?
```
If nothing shows, it runs under another user or root: ask that person. **Back up both folders before changing anything.** Skip steps 10.3 and 10.4 if the backend is already running and connected; use 10.5.

Replace `USER` with your cPanel user. `DOMAIN` is `ad-bloom.amafhhsolz.com`.

### 10.1 Frontend (plain files, no Node on the server)
In `frontend/next.config.ts` replace the config with:
```ts
const nextConfig: NextConfig = { output: "export", images: { unoptimized: true } };
```
Then on your computer:
```bash
cd frontend
NEXT_PUBLIC_API_URL=https://DOMAIN NEXT_PUBLIC_GOOGLE_CLIENT_ID=your-id npm run build
cd out && zip -r ../site.zip .
```
cPanel → File Manager → `public_html/ad-bloom.amafhhsolz.com` → upload `site.zip` → Extract. Keep a copy of the old files. After any change to a `NEXT_PUBLIC_` value, build and upload again.

### 10.2 Database
cPanel → MySQL Databases: create a database, create a user, "Add User To Database" with all privileges. Then in the server's `.env`:
```
DATABASE_URL=mysql+pymysql://USER_dbuser:PASSWORD@localhost/USER_adbloom?charset=utf8mb4
```
If the password has symbols such as `@` or `#`, URL-encode them.

### 10.3 Backend (first-time setup only)
cPanel → Terminal (or SSH), as the cPanel user:
```bash
git clone https://github.com/Idrees-Saifuddin/ad-bloom.git ~/adbloom
cd ~/adbloom && git switch plan/phase2
curl -LsSf https://astral.sh/uv/install.sh | sh
source ~/.local/bin/env
cd backend
uv venv --python 3.11 venv
uv pip install --python venv/bin/python -r requirements.txt
cp .env.example .env
nano .env                 # real keys, DATABASE_URL, GOOGLE_CLIENT_ID, JWT_SECRET
chmod 600 .env
```
As root, create `/etc/systemd/system/adbloom.service`:
```ini
[Unit]
Description=Ad Bloom API
After=network.target mysqld.service mariadb.service

[Service]
User=USER
WorkingDirectory=/home/USER/adbloom/backend
ExecStart=/home/USER/adbloom/backend/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 7860 --workers 1
Restart=always

[Install]
WantedBy=multi-user.target
```
Keep `--workers 1`: running jobs live in memory.
```bash
systemctl daemon-reload
systemctl enable --now adbloom
curl http://127.0.0.1:7860/health        # expect {"status":"ok"}
journalctl -u adbloom -n 50              # errors appear here
```

### 10.4 Connect Apache to the backend (first-time setup only, needs root)
Create `/etc/apache2/conf.d/userdata/ssl/2_4/USER/DOMAIN/adbloom.conf`:
```apache
ProxyPreserveHost On
ProxyTimeout 300
ProxyPass        /api    http://127.0.0.1:7860/api
ProxyPassReverse /api    http://127.0.0.1:7860/api
ProxyPass        /static http://127.0.0.1:7860/static
ProxyPassReverse /static http://127.0.0.1:7860/static
ProxyPass        /health http://127.0.0.1:7860/health
```
```bash
/scripts/rebuildhttpdconf
/scripts/restartsrv_httpd
```
If proxying fails, enable `mod_proxy` and `mod_proxy_http` in WHM → EasyApache 4. For HTTPS use cPanel → SSL/TLS Status → Run AutoSSL.

### 10.5 Update later
```bash
cd ~/adbloom && git pull
cd backend && uv pip install --python venv/bin/python -r requirements.txt
sudo systemctl restart adbloom    # or the restart method you noted above
```
Then rebuild and upload the frontend if it changed.

### 10.6 Check the live site
- [ ] `https://DOMAIN/health` shows ok
- [ ] The three private addresses in section 10 are still blocked
- [ ] One single ad and one set of 3 variations
- [ ] One text post with cover
- [ ] Login and history on a phone

## 11. Tasks for the three helpers (no coding)
1. Photograph 20 real products on plain and busy backgrounds.
2. Do task B's comparison and record results.
3. After each merge, run every "Check it" step on a phone and a laptop.
4. Report bugs as: what I did, what I expected, what happened, screenshot.
5. Write demo sample posts and ads.
6. Prepare slides: problem, users, live demo, what is next.
7. Record a backup demo video at hour 40.

## 12. Before the clock starts (only if the rules allow)
- [ ] All API keys tested
- [ ] Google Client ID created
- [ ] Restart method written in section 10; MySQL database created
- [ ] Everyone can run the project (section 1)

## 13. Open questions
- What are the judging criteria or theme? They may change priorities.
- May code be written before the 48 hours start?

## Where the project stands
- Works: single ad, Urdu copy, 3 variations, exports, analyze, regenerate, multi-key rotation.
- This branch is ahead of `main`. Bring changes into `main` only by a pull request the team agrees to.
- The live site did not match GitHub `main` when last checked. Confirm what is deployed before replacing it.
- Known: the separate lifestyle image endpoint fails (Gemini refuses images); `POLLINATIONS_API_KEY` is unused; the live page logs React error #418; two dependency warnings remain (Next.js, PostCSS).
- Later: LinkedIn and Meta posting, profile and resume tools, video, subscriptions.
