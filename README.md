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

### What the guardrails catch

| Stage | Checks for |
|---|---|
| Input | Prompt injection, jailbreaks, prompt or secret extraction, violent or illegal requests, self-harm, hate and harassment, sexual content |
| Output | Prompt leaks, made-up discounts or refunds, unsafe content, jailbroken personas |

A blocked message gets one consistent refusal that points the shopper to customer care.

## Features

### AI shopping assistant

- Chat widget available on every page, with product cards that link to the catalog.
- Understands requests such as *"men's shirts under 2000"*.
- Matches every word of a search phrase, so *"Slim Fit Jeans"* still finds *"Slim Fit Blue Jeans"*.
- Instructed never to invent product names, prices or details.
- Falls back to a friendly customer-care message if the agent fails.

### Storefront and catalog

- Browse Men, Women and Kids clothing and filter by price range.
- Product pages with description, price, sizes, colours and image, plus a placeholder when no image exists.
- Hash-based routing, fixed navigation, active-category highlight and smooth scroll to results.

### Cart and orders

- Guest shopping through an auto-generated session, no account needed to check out.
- Repeat additions increase quantity, with a live cart badge and running total.
- "Buy All Now" records a timestamped order with the price for each cart line; no payment processing.
- Order history, newest first.

### Accounts and profile

- Register and sign in with email or username; passwords are hashed with bcrypt.
- Google Sign-In with server-side ID-token verification.
- Current password required to change username, email or password.
- Avatar upload, shown in the header, and password-confirmed account deletion.

### Admin and bulk import

- Add, edit, delete and delete-all products, with image upload.
- Bulk add as JSON, or import an Excel workbook plus a ZIP of images.
- The importer validates required columns, matches image names case-insensitively, skips bad rows without losing good ones and returns a row-by-row error report.

## Reliability and observability

- Unique MongoDB indexes on email and username.
- Pydantic validation on request models, and HTML escaping of user and database text in the UI.
- 20-second request timeout and consistent error handling in the frontend API client.
- Password hashes are never returned by the API.
- Logfire traces for FastAPI requests, Pydantic validation, agent runs, guardrail blocks and errors.

## Tech stack

| Technology | Role |
|---|---|
| JavaScript ES modules, CSS | Storefront and chat widget, no build step |
| Python 3.11, FastAPI, Uvicorn | REST API and static site hosting in one process |
| Pydantic, pydantic-settings | Request validation and typed configuration |
| MongoDB Atlas, PyMongo | Users, products, carts and orders |
| Pydantic AI, Groq | Tool-calling agent and model inference |
| Pydantic Evals | Evaluation suite and LLM-as-a-judge |
| Pydantic Logfire | Tracing and logging |
| Portkey (optional) | LLM gateway in front of Groq |
| bcrypt, google-auth | Password hashing and Google token verification |
| openpyxl, python-multipart | Excel import and file uploads |
| Docker, Cloud Build, Artifact Registry | Container build and image storage |
| Secret Manager, Cloud Run | Secrets and managed hosting |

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
