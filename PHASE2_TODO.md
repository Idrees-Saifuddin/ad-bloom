# Ad Bloom: Phase 2 TODO

Written 23 December 2026. Hand one task at a time to a coding assistant (Copilot, opencode, etc.).

## Where the project stands (23 December 2026)
- **Works, tested in a browser:** single ad, Urdu copy, 3 variations, exports. Analyze and regenerate tested through the API.
- **`main`:** has the fix for the HTTP 500 on Generate.
- **`idrees/fix-main`:** also has multi-key rotation and a creative director crash fix. Not yet in `main` (Task 0).
- **Live site** (<https://ad-bloom.amafhhsolz.com/>): works, but does not match GitHub `main` as it was before the 500 fix. Confirm which code is deployed before redeploying.

### Known issues
| Issue | Covered by |
|---|---|
| Single ads in some styles show no price or text | Task 2 |
| Lifestyle image endpoint fails: Gemini image calls are refused on our keys | Drop it, or move it to Cloudflare |
| `POLLINATIONS_API_KEY` is in `.env` but the code never uses it | Remove, or add support |
| Live page logs React error #418 (first render differs from the server) | Fix in `frontend/src/app/page.tsx` |
| Two dependency warnings remain (Next.js, PostCSS) | Upgrade and retest |
| Jobs are lost after expiry or restart of the host | Task 3 |

## The Phase 2 idea
1. Sign in with Google or Facebook.
2. Smarter ads: follow the chosen style and the user's own instructions.
3. User profile, with a resume reader and maker.
4. Text posts for LinkedIn, Facebook, Instagram, dev.to and others, each with a cover image.
5. Post directly to the user's own accounts.
6. Video and animation later.

## Suggested split for five people
Backend and accounts; frontend; AI image quality; posting and integrations; testing and deployment.

## How to use this with an AI assistant

Paste this, with the task number:

> Read PHASE2_TODO.md and do task N only. Read the listed files first and tell me your plan before editing.
> Rules: work on the branch I name; never commit `.env` or any key; no AI co-author lines; keep existing features working;
> add tests; run `cd backend && python -m pytest` and `cd frontend && npm run typecheck && npm run build`.

## Scope

| Order | Task | Size |
|---|---|---|
| 0 | Get `main` ready | Small |
| 1 | Cheaper image model, so free keys last longer | Small |
| 2 | User instructions + smarter ads per style | Medium |
| 3 | Database, login (Google/Facebook), limits | Medium |
| 4 | Text posts with cover images | Medium |
| 5 | Direct posting | Large |
| 6 | Profile + resume reader/maker (optional) | Large |
| Later | Video and animation | |

## Task 0: Get `main` ready
- Merge `idrees/fix-main` into `main` (fast-forward). It holds multi-key rotation and a crash fix.
- Add `pytest` to a new `backend/requirements-dev.txt`, and a GitHub Actions workflow running the three checks above.
- Remove `backend/app/main.py.bak`, `session-ses_d761.md` and `graphify-out/` after the team agrees.
- **Done when:** a new clone passes all checks.

## Task 1: Cheaper image model
Cloudflare gives 10,000 free "Neurons" per account per day, reset at 00:00 UTC (05:00 in Pakistan).

| Model | Used for | About per 1024×1024 image | Free images per day |
|---|---|---|---|
| `flux-2-klein-9b` (current) | studio photo | 1,400–1,550 | about 6 |
| `flux-2-klein-4b` | studio photo | about 110 | about 90 |
| `flux-1-schnell` (4 steps) | background | about 58 | about 170 |

These are estimates from the [pricing page](https://developers.cloudflare.com/workers-ai/platform/pricing/). Text calls use the same allowance.

- Set `CLOUDFLARE_EDIT_MODEL=@cf/black-forest-labs/flux-2-klein-4b` in `backend/.env`.
- Compare 10 real products on both models. Check colour, shape and printed text on the product.
- Files: `backend/app/studio_photo.py`, `backend/.env.example`.
- **Done when:** the team has picked a default and it is documented in `.env.example`.

## Task 2: User instructions and smarter ads
Example: "Promo style, but no discount tag, dark green background."

- `frontend/src/app/page.tsx`: add an "How do you want your ad?" box (limit 300 characters) next to the description box (`id="raw-description"`). Send it as `custom_instructions` in `handleGenerate` and regenerate.
- New `backend/app/instructions.py`: ask the text AI to turn the sentence into fixed options:
  `{show_price, show_discount_badge, show_headline, show_cta, headline_text, background_notes, tone}`.
  Validate with Pydantic. If the AI fails, use the defaults.
- `backend/app/main.py`: accept the field in `/api/generate` and `/api/variations/generate`; pass the options into both pipelines.
- `backend/app/studio_photo.py`: add `background_notes` to the prompt; make `_band_lines` obey the flags.
- `backend/app/templates.py`, `backend/app/ai/multi_variation.py`: obey the same flags.
- Turn text on or off in code. Do not rely on the image model to leave a tag out.
- Give `premium_studio`, `minimalist` and `lifestyle` a price treatment too. Today single ads in these styles show no price.
- **Done when:** tests prove "no discount" removes the badge in single and variation mode, for every style.

## Task 3: Database, login and limits
- Database: Postgres (free plan on Neon or Supabase). Tables: `users`, `jobs`, `assets`, `usage`.
- Frontend: Auth.js (NextAuth) with Google and Facebook providers. New `frontend/src/app/login/`.
- Backend: new `backend/app/auth.py` that verifies a signed token on every `/api/*` route except `/health`.
- Replace the in-memory `JOBS` and `VARIATION_JOBS` dictionaries in `main.py`.
- Only an ad's owner may read it. Today anyone with a link to `/static/outputs/` can.
- Move images to object storage (for example Cloudflare R2).
- Add a daily limit per user. Everyone shares your free keys.
- Split `main.py` into routers while doing this.
- **Done when:** two accounts cannot see each other's ads, and the limit is enforced by the server.

## Task 4: Text posts
The user gives a topic and details; the app writes a post for each chosen platform, with a cover image.

- New `backend/app/posts.py` and `POST /api/posts/generate` (fields: topic, details, platforms, tone, language).
- New page `frontend/src/app/posts/` with an editor, preview and copy button. Put shared parts in `frontend/src/components/`.
- One prompt per platform: LinkedIn (about 3,000 characters maximum), Instagram (about 2,200), Facebook (short), dev.to (Markdown, up to 4 tags). Check current limits before coding.
- The AI must use only facts the user gave. No invented numbers, jobs or results.
- Cover images with Pillow templates, which cost nothing: LinkedIn/Facebook 1200×630, Instagram 1080×1350, dev.to 1000×420.
- **Done when:** one form produces editable posts and correctly sized covers.

## Task 5: Direct posting
Never ask for a user's social media password. Use "Connect account" (OAuth). Encrypt stored tokens. Always show a preview and require a click before posting.

| Platform | What works | What you need |
|---|---|---|
| Copy, download, share links | Everything, immediately | Nothing. Build first |
| dev.to | Publish or save draft | The user's own API key from <https://dev.to/settings/extensions> |
| LinkedIn | Post to own profile (`w_member_social`) | App at <https://www.linkedin.com/developers/apps>; company pages need review |
| Instagram | Business or Creator accounts only | Meta app, plus App Review and Business Verification for other people's accounts |
| Facebook | Pages only, not personal profiles | Meta app at <https://developers.facebook.com/apps>, plus App Review |

- Files: new `backend/app/social/` (one file per platform), new `frontend/src/app/connections/`.
- **Done when:** a test account can connect, preview, post and disconnect.

## Task 6: Profile and resume (optional)
- Profile: name, photo, shop details, logo, brand colours, contact number. The brand details should feed into ads and posts. Do this part first; it helps the main product.
- Resume reader: upload PDF or DOCX, extract details, let the user correct them.
- Resume maker: two or three templates, export to PDF.
- Resumes are sensitive: private storage, a delete button, and check each AI provider's data policy before sending them, especially on free plans.

## Getting API keys
Add extra keys as `NAME_2`, `NAME_3` in `backend/.env` (needs Task 0). Use keys your team members own.

| Provider | Get the key | Setting | Use here | Free allowance |
|---|---|---|---|---|
| Google Gemini | <https://aistudio.google.com/apikey> → Create API key | `GEMINI_API_KEY` | Reads photos, writes copy (`gemini-3.5-flash-lite`) | Text: see the limits shown in AI Studio. Images: none for our keys |
| Groq | <https://console.groq.com/keys> | `GROQ_API_KEY` | Fast text backup (`openai/gpt-oss-20b`) | Daily limits; check the console |
| OpenRouter | <https://openrouter.ai/keys> | `OPENROUTER_API_KEY` | Text and vision backup | `:free` models: about 50 requests a day, more after buying $10 credit. Our default model is not a `:free` one |
| Cloudflare | <https://dash.cloudflare.com> → Workers AI → Use REST API: copy token and account ID | `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` | Images and text | 10,000 Neurons a day |
| Google login | <https://console.cloud.google.com/apis/credentials> → OAuth client ID (Web) | client ID and secret | Task 3 | Free |
| Facebook login | <https://developers.facebook.com/apps> → Create app → Facebook Login | app ID and secret | Task 3 | Free |

Redirect URLs for Auth.js: `http://localhost:3000/api/auth/callback/google` and `.../callback/facebook`, plus the same paths on the live domain.

Free limits change often. Check each provider's page before relying on a number.

## Deployment
- The backend used about 2.2 GB of RAM in testing. Use at least 4 GB, or test the smaller `REMBG_MODEL=u2netp`.
- Set every key in the host's settings. The server does not read your local `.env`.
