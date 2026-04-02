"""Agent orchestrator - agentic loop with Claude tool use."""

import json
import logging
import os
import time
from dotenv import load_dotenv

load_dotenv()

import anthropic

logger = logging.getLogger(__name__)

from agent.prompts import SYSTEM_PROMPT
from agent.tool_registry import TOOLS
from tools import (
    flight_status,
    passenger_complaints,
    ticket_cancellation,
    weather_api,
    maintenance_logs,
    crew_assignments,
    cross_analysis,
)

TOOL_MAP = {
    "get_flight_status": flight_status.query,
    "get_passenger_complaints": passenger_complaints.query,
    "get_ticket_cancellations": ticket_cancellation.query,
    "get_weather_reports": weather_api.query,
    "get_maintenance_logs": maintenance_logs.query,
    "get_crew_assignments": crew_assignments.query,
    "run_cross_analysis": cross_analysis.query,
}

MAX_ITERATIONS = 10


def execute_tool(tool_name: str, tool_input: dict) -> dict:
    """Route to the correct tool function."""
    func = TOOL_MAP.get(tool_name)
    if not func:
        return {"error": f"Bilinmeyen araç: {tool_name}"}
    try:
        return func(**tool_input)
    except Exception as e:
        return {"error": str(e)}


def run_agent(user_prompt: str) -> dict:
    """Run the agentic loop until Claude produces a final answer."""
    client = anthropic.Anthropic()
    messages = [{"role": "user", "content": user_prompt}]
    execution_steps = []
    tools_used = []
    start_time = time.time()

    for iteration in range(MAX_ITERATIONS):
        logger.info("Iteration %d - sending request to Claude", iteration + 1)
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        # If Claude is done
        if response.stop_reason == "end_turn":
            final_text = ""
            for block in response.content:
                if block.type == "text":
                    final_text += block.text
            elapsed = round(time.time() - start_time, 2)
            logger.info("Agent completed in %.2fs, used tools: %s", elapsed, tools_used)
            return {
                "answer": final_text,
                "tools_used": tools_used,
                "execution_steps": execution_steps,
                "processing_time": elapsed,
            }

        # If Claude wants to use tools
        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    logger.info("Calling tool: %s with input: %s", block.name, json.dumps(block.input, ensure_ascii=False))
                    step_info = {
                        "iteration": iteration + 1,
                        "tool": block.name,
                        "input": block.input,
                    }

                    result = execute_tool(block.name, block.input)
                    step_info["output_summary"] = _summarize_result(result)
                    execution_steps.append(step_info)

                    if block.name not in tools_used:
                        tools_used.append(block.name)

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result, ensure_ascii=False, default=str),
                    })

            messages.append({"role": "user", "content": tool_results})

    # Max iterations reached
    return {
        "answer": "Maksimum iterasyon sayısına ulaşıldı. Lütfen sorunuzu daraltmayı deneyin.",
        "tools_used": tools_used,
        "execution_steps": execution_steps,
        "processing_time": round(time.time() - start_time, 2),
    }


def _summarize_result(result: dict) -> str:
    """Create a brief summary of tool results for the execution trace."""
    if "error" in result:
        return f"Hata: {result['error']}"
    if "summary" in result:
        summary = result["summary"]
        parts = []
        for key, value in summary.items():
            if key not in ("showing", "total_matching"):
                parts.append(f"{key}: {value}")
        return "; ".join(parts)
    return f"{len(result)} sonuç"
