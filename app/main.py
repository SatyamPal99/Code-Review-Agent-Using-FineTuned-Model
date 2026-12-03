from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.ast_checker import validate_python_syntax
from app.model_loader import model_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    model_manager.load()
    yield


app = FastAPI(
    title="Fine-Tuned Qwen 2.5 Code Review Agent API (GGUF)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class CodeReviewRequest(BaseModel):
    code: str


class CodeReviewResponse(BaseModel):
    syntax_valid: bool
    syntax_error: str | None
    review: str | None


@app.get("/health")
def health_check():
    return {"status": "healthy", "model_ready": model_manager.is_loaded}


@app.post("/api/v1/review", response_model=CodeReviewResponse)
def review_code(payload: CodeReviewRequest):
    if not payload.code.strip():
        raise HTTPException(status_code=400, detail="Code snippet cannot be empty.")

    syntax_check = validate_python_syntax(payload.code)
    if not syntax_check["valid"]:
        return CodeReviewResponse(
            syntax_valid=False,
            syntax_error=syntax_check["error"],
            review="Automated Review Blocked: Please resolve syntax errors prior to LLM inspection.",
        )

    review_text = model_manager.generate_review(payload.code)
    return CodeReviewResponse(
        syntax_valid=True,
        syntax_error=None,
        review=review_text,
    )


@app.post("/api/v1/review/stream")
def review_code_stream(payload: CodeReviewRequest):
    if not payload.code.strip():
        raise HTTPException(status_code=400, detail="Code snippet cannot be empty.")

    syntax_check = validate_python_syntax(payload.code)
    if not syntax_check["valid"]:
        raise HTTPException(status_code=422, detail=syntax_check["error"])

    return StreamingResponse(
        model_manager.stream_review(payload.code),
        media_type="text/plain; charset=utf-8",
    )


# Must stay LAST so it doesn't shadow API routes
app.mount("/", StaticFiles(directory="static", html=True), name="static")