"""FastAPI application for the aviation operations agent."""

import json
from fastapi import FastAPI
from pydantic import BaseModel

from agent.orchestrator import run_agent
from agent.tool_registry import TOOLS

app = FastAPI(
    title="Agentic AI - Havacılık Operasyonları",
    description="Turkish Technology Akıllı Otomasyon - Havacılık operasyonları için Agentic AI sistemi",
    version="1.0.0",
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
def query(request: QueryRequest):
    result = run_agent(request.prompt)
    return QueryResponse(**result)
