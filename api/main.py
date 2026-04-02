"""FastAPI application for the aviation operations agent."""

import logging
import os
from fastapi import FastAPI, Request
from pydantic import BaseModel
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from starlette.responses import JSONResponse

from agent.orchestrator import run_agent
from agent.tool_registry import TOOLS

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Agentic AI - Havacılık Operasyonları",
    description="Turkish Technology Akıllı Otomasyon - Havacılık operasyonları için Agentic AI sistemi",
    version="1.0.0",
)
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"error": "Rate limit exceeded. Lütfen biraz bekleyip tekrar deneyin."},
    )


class QueryRequest(BaseModel):
    prompt: str


class QueryResponse(BaseModel):
    answer: str
    tools_used: list
    execution_steps: list
    processing_time: float


@app.get("/health")
def health_check():
    return {"status": "ok", "tools_available": len(TOOLS)}


@app.get("/tools")
def list_tools():
    return TOOLS


@app.post("/query", response_model=QueryResponse)
@limiter.limit("10/minute")
def query(request: QueryRequest, req: Request):
    logger.info("Query received: %s", request.prompt[:100])
    result = run_agent(request.prompt)
    logger.info("Query completed in %.2fs, tools: %s", result["processing_time"], result["tools_used"])
    return QueryResponse(**result)
