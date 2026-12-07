# ShopMate AI – Production Conversational Commerce Agent for Fashion Retail

A full-stack fashion store with a guarded AI assistant built in. Shoppers can browse and filter as usual, or just ask for *"men's shirts under ₹2000"* and get real products from the catalog.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Pydantic AI](https://img.shields.io/badge/Pydantic_AI-E92063?logo=pydantic&logoColor=white)
![MongoDB Atlas](https://img.shields.io/badge/MongoDB_Atlas-47A248?logo=mongodb&logoColor=white)
![Cloud Run](https://img.shields.io/badge/Google_Cloud_Run-4285F4?logo=googlecloud&logoColor=white)

---

## Highlights

- **Tool-calling agent:** a Pydantic AI agent turns a sentence into a MongoDB query (category, keywords, price range). Product cards come straight from the database, not from model text.
- **Layered guardrails:** Llama Prompt Guard 2 and a policy-based safety model screen each message; the reply is screened again before the shopper sees it.
- **Evaluation:** a 10-case Pydantic Evals suite covering tool use, blocked attacks and false positives.
- **Observability:** Pydantic Logfire traces requests, agent runs and guardrail decisions.
- **Optional LLM gateway:** route model calls through Portkey, or call Groq directly.
- **CI/CD:** one Docker container, built and deployed to Google Cloud Run by Cloud Build.

## Architecture

```mermaid
flowchart LR
    U[Browser<br/>Vanilla JS] --> API[FastAPI<br/>API + static site]
    API --> DB[(MongoDB Atlas)]
    API --> IG{Input guards}
    IG -- blocked --> R[Refusal]
    IG -- allowed --> A[Pydantic AI agent<br/>Groq]
    A -- search_products --> DB
    A --> OG{Output guard}
    OG -- blocked --> R
    OG -- allowed --> U
    API -. traces .-> L[Logfire]
```

### How a chat request works

1. The two input guards run in parallel on the shopper's message.
2. If it passes, the agent decides whether to call `search_products`.
3. The tool queries MongoDB and returns up to 8 matching products.
4. The output guard checks the reply.
5. The API returns `{"type": "text" | "products", "message", "data"}`.

If a guardrail call errors, the request continues (**fail-open**) and the error is logged. This favours availability over strict safety.

### Models

| Role | Model (served by Groq) |
|---|---|
| Shopping agent | `openai/gpt-oss-20b` |
| Prompt-injection detection | `meta-llama/llama-prompt-guard-2-86m` |
| Input and output policy check | `openai/gpt-oss-safeguard-20b` |
| Evaluation judge | `openai/gpt-oss-120b` |

## Store features

| Area | What it does |
|---|---|
| **Catalog** | Men, Women and Kids categories, price filter, sizes and colours |
| **Cart and checkout** | Guest or signed-in cart, one-click "Buy All Now", order history (no payment processing) |
| **Accounts** | Email and password (bcrypt) or Google Sign-In, profile editing, avatar, account deletion |
| **Admin** | Add, edit and delete products; bulk import from Excel plus a ZIP of images |

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | JavaScript ES modules and CSS, no build step |
| Backend | Python 3.11, FastAPI, Pydantic |
| Database | MongoDB Atlas (PyMongo) |
| AI | Pydantic AI, Groq, Pydantic Evals |
| Observability | Pydantic Logfire |
| Gateway (optional) | Portkey |
| Deployment | Docker, Cloud Build, Artifact Registry, Secret Manager, Cloud Run |

## Quick start

**You need:** Python 3.11+, a MongoDB Atlas cluster, a [Groq API key](https://console.groq.com) and a [Logfire](https://logfire.pydantic.dev) write token.

```bash
git clone https://github.com/msaid1976/shopmate-ai.git
cd shopmate-ai

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
cp .env.example .env            # then fill in your values
python main.py
```

Open <http://localhost:8000>. Interactive API docs are at <http://localhost:8000/docs>.

### Configuration

| Variable | Required | Purpose |
|---|---|---|
| `MONGO_URI` | Yes | MongoDB connection string (database `ecommerce_db`) |
| `GROQ_API_KEY` | Yes | Agent and guardrail models |
| `LOGFIRE_TOKEN` | Yes | Tracing (see [Known limitations](#known-limitations)) |
| `GOOGLE_CLIENT_ID` | No | Google Sign-In |
| `PORTKEY_API_KEY` | No | Route model calls through Portkey |
| `PORTKEY_GROQ_PROVIDER` | No | Portkey provider slug (default `groq`) |

### Load the demo catalog

1. Register an account in the app.
2. In MongoDB Atlas, set `is_admin: true` on your document in the `users` collection.
3. Reload, open **Add Products**, and bulk upload `demo_data/bulk_upload.xlsx` with `demo_data/Imgs.zip`.

## Evaluation

```bash
python -m backend.evals.chatbot_evals
```

The suite runs against the live models and database, so it needs real credentials and counts towards your Groq rate limit. It checks that:

- product questions actually call `search_products` (verified from trace spans, not reply text);
- prompt injection, jailbreak and unsafe requests are blocked;
- ordinary and merely rude messages are **not** blocked.

## API overview

| Endpoint | Purpose |
|---|---|
| `POST /chat` | AI shopping assistant |
| `GET /products`, `GET /products/{id}` | Browse the catalog |
| `POST`, `PUT`, `DELETE /products` | Admin product management |
| `POST /products/bulk-upload` | Excel and ZIP import |
| `/cart`, `/orders` | Cart and order history |
| `/auth/*` | Register, login, Google Sign-In, profile |

## Deployment

[`cloudbuild.yaml`](cloudbuild.yaml) builds the image, pushes it to Artifact Registry and deploys it to Cloud Run in `asia-south1`, reading secrets from Secret Manager. See [`commands.md`](commands.md) for the setup steps.

## Project structure

```text
├── main.py               # FastAPI entry point (API + storefront)
├── backend/
│   ├── chatbot/          # agent, guardrails, pipeline, online evaluators
│   ├── evals/            # offline evaluation suite
│   ├── routes/           # products, cart, orders, auth, profile, chat
│   └── utils/            # LLM gateway, MongoDB and image helpers
├── Frontend/             # vanilla JS storefront and chat widget
├── demo_data/            # sample catalog for bulk upload
├── docs/                 # detailed documentation
├── Dockerfile
└── cloudbuild.yaml
```

More detail is in [`docs/`](docs/README.md).

## Known limitations

This is a portfolio project and is not ready to handle real customers.

- **No session authentication.** The API trusts the email sent by the client, including for admin routes, carts, orders and avatars. Add signed sessions or JWTs before real use.
- **Order prices come from the client** and are not rechecked against the catalog.
- **Guardrails fail open** when a safety model is unavailable.
- **Images are stored in MongoDB as Base64**, which makes product lists heavy. Object storage would scale better.
- **Logfire needs a token at startup.** `backend/chatbot/pipeline.py` configures it unconditionally.
- **Live evaluation does not start.** Leave `ONLINE_EVALS_ENABLED` unset; the import in `backend/chatbot/agent.py` is wrong.
- **No unit tests yet.** Quality checks are the evaluation suite above.

## Acknowledgements

Based on [d-hackmt/ecom-store-gcp](https://github.com/d-hackmt/ecom-store-gcp), which this repository customises and extends.
