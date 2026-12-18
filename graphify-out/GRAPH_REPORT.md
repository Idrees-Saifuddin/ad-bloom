# Graph Report - ad-bloom  (2026-12-18)

## Corpus Check
- 21 files · ~9,122 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 3, .example 2, .css 1)

## Summary
- 245 nodes · 407 edges · 14 communities (10 shown, 4 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 11 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `7963e44c`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.py
- package.json
- ai/__init__.py
- pool.py
- UsageTracker
- page.tsx
- test_ai_pool.py
- compilerOptions
- Ad Bloom — AI-Powered Product Photo-to-Ad Generator
- Ad Bloom — AI Product Photo-to-Ad Studio
- postcss.config.mjs

## God Nodes (most connected - your core abstractions)
1. `UsageTracker` - 17 edges
2. `compilerOptions` - 16 edges
3. `FakeProvider` - 15 edges
4. `ProviderUnavailable` - 13 edges
5. `AIProvider` - 13 edges
6. `get_pool()` - 12 edges
7. `_post()` - 12 edges
8. `ProviderPool` - 11 edges
9. `RateLimitError` - 11 edges
10. `resolve_providers()` - 10 edges

## Surprising Connections (you probably didn't know these)
- `ProviderPool` --uses--> `RateLimitError`  [INFERRED]
  backend/app/ai/pool.py → backend/app/ai/providers.py
- `FakeProvider` --uses--> `ProviderUnavailable`  [INFERRED]
  backend/tests/test_ai_pool.py → backend/app/ai/providers.py
- `FakeProvider` --uses--> `RateLimitError`  [INFERRED]
  backend/tests/test_ai_pool.py → backend/app/ai/providers.py
- `ai_providers()` --calls--> `resolve_providers()`  [EXTRACTED]
  backend/app/main.py → backend/app/ai/config.py
- `test_resolve_providers_reads_env()` --calls--> `resolve_providers()`  [EXTRACTED]
  backend/tests/test_ai_pool.py → backend/app/ai/config.py

## Import Cycles
- None detected.

## Communities (14 total, 4 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.06
Nodes (11): remove_background(), ai_providers(), compose_ad_image(), generate_ad(), generate_ai_ad_copy(), GenerateResponse, get_job_status(), health_check() (+3 more)

### Community 1 - "package.json"
Cohesion: 0.07
Nodes (33): nextConfig, dependencies, next@^15.5.31, react@19.1.1, react-dom@19.1.1, devDependencies, autoprefixer@10.4.21, postcss@8.5.3 (+25 more)

### Community 2 - "ai/__init__.py"
Cohesion: 0.13
Nodes (12): AIProvider, CloudflareProvider, create_providers(), extract_image_payload(), GeminiProvider, GroqProvider, _is_rate_limit_response(), OpenRouterProvider (+4 more)

### Community 3 - "pool.py"
Cohesion: 0.17
Nodes (11): ProviderConfig, ProviderSpec, resolve_providers(), TaskSpec, get_pool(), analyze_product(), build_copy_prompt(), generate_ad_copy() (+3 more)

### Community 4 - "UsageTracker"
Cohesion: 0.14
Nodes (5): estimate_cost(), estimate_tokens(), ProviderPool, UsageRecord, UsageTracker

### Community 5 - "page.tsx"
Cohesion: 0.14
Nodes (21): absoluteUrl(), CopyCard(), createDemoWatchFile(), Home(), IconCheck(), IconCopy(), IconDownload(), IconShare() (+13 more)

### Community 6 - "test_ai_pool.py"
Cohesion: 0.17
Nodes (12): FakeProvider, make_pool(), test_all_providers_fail_returns_none(), test_cache_reduces_api_requests(), test_cooldown_excludes_provider(), test_fallback_on_rate_limit(), test_generate_ad_copy_returns_none_on_bad_payload(), test_generate_ad_copy_uses_pool() (+4 more)

### Community 7 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 8 - "Ad Bloom — AI-Powered Product Photo-to-Ad Generator"
Cohesion: 0.15
Nodes (12): 1. `GET /health`, 2. `POST /api/generate`, 3. `GET /api/jobs/{job_id}`, Ad Bloom — AI-Powered Product Photo-to-Ad Generator, API Endpoints, Backend Stack, Configuration, Directory Structure (+4 more)

### Community 9 - "Ad Bloom — AI Product Photo-to-Ad Studio"
Cohesion: 0.33
Nodes (5): Ad Bloom — AI Product Photo-to-Ad Studio, ⚙️ Configuration, ✨ Key Features, 🚀 Quick Local Setup, 🛠 Tech Stack

## Knowledge Gaps
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `UsageTracker` connect `UsageTracker` to `ai/__init__.py`, `pool.py`, `test_ai_pool.py`?**
  _High betweenness centrality (0.045) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `FakeProvider` (e.g. with `ProviderUnavailable` and `RateLimitError`) actually correct?**
  _`FakeProvider` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06025641025641026 - nodes in this community are weakly interconnected._
- **Why does `get_pool()` connect `pool.py` to `main.py`, `ai/__init__.py`, `UsageTracker`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.06685633001422475 - nodes in this community are weakly interconnected._
- **Why does `react` connect `package.json` to `page.tsx`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **Should `ai/__init__.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12773109243697478 - nodes in this community are weakly interconnected._