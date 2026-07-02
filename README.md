# ColdSignal

Paste company URLs → get personalized cold outreach emails, each grounded in a specific fact about that company.

**Replaces Apollo + Instantly (₹3–8k/mo) with ₹0.**

---

## How it works

```
URL → Scrape (Crawl4AI) → Extract hook (LLM → JSON) → Write email (LLM) → Preview / Export CSV
```

1. Visits the company's website (homepage, pricing, careers pages)
2. Extracts one specific hook — a recent event, niche, problem they solve, or differentiator
3. Writes a concise cold email built around that hook
4. Displays the email in the UI and lets you export a CSV

All LLM calls route through a **LiteLLM proxy** on port 4000, which handles failover, retries, and multi-provider routing.

---

## Quick Start

### 1. Install

```bash
cd coldsignal
pip install -e ".[dev]"
crawl4ai-setup        # installs Playwright browsers (required for scraping)
```

### 2. Configure

```bash
cp .env.example .env
# Open .env and fill in your keys (minimum: GROQ_API_KEY and LITELLM_MASTER_KEY)
```

Key variables to set:

| Variable | Required | Description |
|---|---|---|
| `GROQ_API_KEY` | Yes (at least one) | [console.groq.com](https://console.groq.com/) |
| `LITELLM_MASTER_KEY` | Yes | Set to any secret string e.g. `sk-coldsignal` |
| `GEMINI_API_KEY` | Optional | [aistudio.google.com](https://aistudio.google.com/) |
| `CEREBRAS_API_KEY` | Optional | [cloud.cerebras.ai](https://cloud.cerebras.ai/) |
| `OPENROUTER_API_KEY` | Optional | [openrouter.ai](https://openrouter.ai/) |
| `SENDER_NAME` | Optional | Your name shown in email sign-off |
| `SENDER_ROLE` | Optional | Your role shown in email sign-off |
| `SENDER_OFFER` | Optional | What you offer (used to personalise email body) |

### 3. Start the LiteLLM Proxy (Terminal 1)

**This must be running before you use the UI or API.**

```bash
cd coldsignal
make litellm-proxy
# Proxy starts at http://localhost:4000
```

### 4. Run the Gradio UI (Terminal 2)

```bash
cd coldsignal
make dev
# Opens at http://localhost:7860
```

Paste one or more company URLs (one per line) → click **Generate Emails** → select a company from the dropdown to preview its full email → click **Export to CSV**.

### 5. Run the API instead (Terminal 2)

```bash
cd coldsignal
make api
# Swagger docs at http://localhost:8000/docs
```

---

## LLM Providers (all free, no card required)

| Provider | Free Limits | Notes |
|----------|-------------|-------|
| Groq | 30 RPM, ~1k req/day | Fastest — recommended default |
| Gemini | ~1.5k req/day | High daily limit |
| Cerebras | ~1M tokens/day | High throughput |
| OpenRouter | 20 RPM, 50 req/day | Good fallback |
| Ollama (local) | Unlimited | Fully private, no key needed |
| LM Studio (local) | Unlimited | Fully private, no key needed |

Stack multiple free tiers by setting:

```env
LLM_FAILOVER_ORDER=groq,gemini,cerebras,openrouter
```

The router tries providers in order and automatically fails over on rate limits or errors.

---

## Local Models (Offline / Private)

```bash
# Ollama
ollama pull llama3.2
# In .env: LLM_PROVIDER=ollama

# LM Studio — download the app, load a model, start its local server
# In .env: LLM_PROVIDER=lmstudio
```

Set `PRIVACY_MODE=true` to restrict to providers that don't train on your data (Groq, Cerebras, Ollama, LM Studio).

---

## LiteLLM Proxy

All cloud LLM calls route through a local LiteLLM proxy (`litellm_config.yaml`). This gives you:

- Unified API across Groq, Gemini, Cerebras, OpenRouter
- Automatic retries (3 retries, 5s backoff)
- A single place to add or swap providers

The proxy runs on `http://localhost:4000`. The app authenticates with `LITELLM_MASTER_KEY`.

To add a new provider, add a block to `litellm_config.yaml`:

```yaml
- model_name: provider/model-name
  litellm_params:
    model: provider/model-name
    api_key: os.environ/YOUR_API_KEY_VAR
```

---

## Per-Task Model Routing

The router uses different models for different pipeline steps:

| Task | Env var | Default |
|------|---------|---------|
| Signal extraction | `LLM_SIGNAL_MODEL` | `groq/llama-3.3-70b-versatile` |
| Email writing | `LLM_EMAIL_MODEL` | `groq/llama-3.1-8b-instant` |

Model names must use LiteLLM format: `provider/model-name`.

---

## API Usage

```bash
# Submit a batch job
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"urls": ["https://stripe.com", "https://vercel.com"]}'

# Check job status
curl http://localhost:8000/jobs/{job_id}

# Export results as CSV
curl http://localhost:8000/jobs/{job_id}/export -o results.csv
```

---

## Docker

```bash
docker-compose up -d
# Starts: litellm proxy (4000) + api (8000) + ui (7860)
```

---

## Project Structure

```
coldsignal/
├── litellm_config.yaml   LiteLLM proxy model definitions
├── .env                  All secrets and config (never commit this)
├── main.py               CLI entry point
└── coldsignal/
    ├── config/           settings.py, providers.py
    ├── llm/              router (failover + load balance + cache), tracker, base provider
    ├── scrape/           Crawl4AI wrapper + disk cache
    ├── signal/           hook extractor (scrape → JSON)
    ├── writer/           email composer + banned-phrase filter
    ├── api/              FastAPI batch endpoint + job worker
    └── ui/               Gradio interface
```

---

## License

Apache-2.0
