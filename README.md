# Code Review Agent

A local, AST-guarded Python code review service powered by **FastAPI**, **llama-cpp-python** (`Qwen2.5-Coder-7B` GGUF), and a built-in single-page web UI.

Every snippet passes through a deterministic Python `ast.parse()` syntax guardrail before reaching the LLM, preventing wasted inference on invalid code while keeping all code and reviews on your machine.

---

## Features

- **Deterministic AST Guardrail** (`app/ast_checker.py`): Validates Python syntax before invoking the LLM and returns line-numbered syntax errors immediately.
- **Local GGUF Inference** (`app/model_loader.py`): Thread-safe singleton loader using `llama-cpp-python` (CPU by default, configurable GPU offloading via `N_GPU_LAYERS`).
- **Sync & Streaming Endpoints** (`app/main.py`):
  - `POST /api/v1/review` for full JSON responses
  - `POST /api/v1/review/stream` for chunked plain-text streaming
  - `GET /health` for readiness checks
- **Built-in Web UI** (`static/index.html`): Dark-themed editor with line numbers, `Tab` → 4 spaces, `Ctrl/Cmd + Enter` shortcut, copyable review output, and an API endpoint settings popover.
- **Container Ready**: Includes `Dockerfile` (CPU wheel build on `python:3.12-slim`) and `docker-compose.yml` with read-only model weight mounting.

---

## Project Structure

```text
.
├── app/
│   ├── __init__.py
│   ├── ast_checker.py      # Deterministic Python AST syntax validator
│   ├── config.py           # Pydantic settings loaded from environment / .env
│   ├── main.py             # FastAPI app, lifespan hook, API routes, static mount
│   └── model_loader.py     # Singleton GGUF model manager & prompt formatting
├── static/
│   └── index.html          # Single-file web frontend served at /
├── tests/
│   └── test_api.py         # Unit tests for AST syntax validation
├── .github/workflows/
│   └── ci.yml              # GitHub Actions pytest workflow
├── model_weights/          # Place GGUF model binary here (gitignored)
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env                    # Optional local environment overrides (gitignored)
```

---

## Prerequisites & Model Weights

1. **Python 3.12+** (or Docker + Docker Compose).
2. Download a compatible GGUF model (default expected path):
   ```text
   ./model_weights/qwen2.5-coder-7b-q4_k_m.gguf
   ```
   *(If you store the `.gguf` file elsewhere or use a different filename, set `MODEL_PATH` in `.env`.)*

---

## Quick Start

### Option 1: Run Locally

1. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   # Windows (PowerShell)
   .\venv\Scripts\Activate.ps1
   # Linux / macOS
   source venv/bin/activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
   > For prebuilt CPU wheels of `llama-cpp-python`, you can pass `--extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu`.

3. **Start the server**
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

4. Open **http://localhost:8000/** in your browser (interactive API docs are at **http://localhost:8000/docs**).

### Option 2: Run with Docker Compose

Ensure `./model_weights/qwen2.5-coder-7b-q4_k_m.gguf` and an optional `.env` file exist in the project root, then run:

```bash
docker compose up --build
```

The service mounts `./model_weights` read-only at `/app/model_weights` and exposes port `8000`.

---

## Configuration

Settings are managed via `app/config.py` using `pydantic-settings` and automatically read from `.env`:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `MODEL_PATH` | `./model_weights/qwen2.5-coder-7b-q4_k_m.gguf` | Path to the local `.gguf` model file |
| `N_CTX` | `2048` | Context window size in tokens |
| `N_THREADS` | `4` | CPU threads used by `llama.cpp` |
| `N_BATCH` | `512` | Prompt processing batch size |
| `N_GPU_LAYERS` | `0` | Number of layers to offload to GPU (`0` = CPU only) |
| `MAX_TOKENS` | `512` | Maximum tokens generated per review |
| `TEMPERATURE` | `0.2` | Sampling temperature |
| `TOP_P` | `0.9` | Nucleus sampling `top_p` |

---

## API Reference

### `GET /health`
Returns service health and whether the GGUF model is loaded:
```json
{
  "status": "healthy",
  "model_ready": true
}
```

### `POST /api/v1/review`
Validates syntax and returns a full code review.

**Request:**
```json
{
  "code": "def add(a, b):\n    return a + b"
}
```

**Response (`200 OK` — valid syntax):**
```json
{
  "syntax_valid": true,
  "syntax_error": null,
  "review": "..."
}
```

**Response (`200 OK` — syntax error blocked by guardrail):**
```json
{
  "syntax_valid": false,
  "syntax_error": "SyntaxError on line 1: '(' was never closed",
  "review": "Automated Review Blocked: Please resolve syntax errors prior to LLM inspection."
}
```

*(Returns `400 Bad Request` if `code` is empty or whitespace-only.)*

### `POST /api/v1/review/stream`
Streams review tokens as `text/plain; charset=utf-8`.

- Returns `400 Bad Request` if `code` is empty or whitespace-only.
- Returns `422 Unprocessable Entity` with the syntax error detail if AST validation fails.

---

## Running Tests

```bash
pytest tests/
```
