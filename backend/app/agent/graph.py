"""LangGraph agent for natural-language mortgage credit analysis.

Wires the four LangChain tools into a ReAct-style LangGraph agent.
Outbound LLM requests contain only tool outputs (aggregated/anonymized
data from views), never raw PII.

Requirements: 4.1, 4.5, 4.7
Property 16: AI Agent No PII Leakage
"""

from __future__ import annotations

import os
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.language_models import BaseChatModel
from langgraph.prebuilt import create_react_agent

from app.agent.tools import (
    detect_anomalies_tool,
    get_constructora_stats,
    get_top_constructoras,
    search_credit_answers,
)

_SYSTEM_PROMPT = """You are a mortgage credit analysis assistant for a Chilean bank.
You have access to aggregated, anonymized statistics about construction companies
(constructoras) and their mortgage credit answers. You MUST NOT request or
reveal any personally identifiable information (PII) such as applicant names
or RUTs. Answer questions using only the data returned by your tools.
Always respond in the same language as the user's query."""

_TOOLS = [
    get_constructora_stats,
    get_top_constructoras,
    detect_anomalies_tool,
    search_credit_answers,
]


def _get_llm() -> BaseChatModel:
    """Return an LLM instance based on the LLM_PROVIDER environment variable."""
    provider = os.environ.get("LLM_PROVIDER", "openai").lower()
    api_key = os.environ.get("LLM_API_KEY", "")

    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model="gpt-4o-mini", api_key=api_key, temperature=0)

    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model="claude-3-haiku-20240307", api_key=api_key, temperature=0)

    raise ValueError(f"Unsupported LLM_PROVIDER: {provider!r}. Use 'openai' or 'anthropic'.")


def build_agent():
    """Build and return the LangGraph ReAct agent."""
    llm = _get_llm()
    agent = create_react_agent(
        llm,
        tools=_TOOLS,
        state_modifier=_SYSTEM_PROMPT,
    )
    return agent


async def run_query(query: str) -> dict[str, Any]:
    """Run a natural-language query through the AI agent.

    Args:
        query: Natural-language question from the user.

    Returns:
        Dict with 'answer' (str) and 'tool_calls' (list) for transparency.
    """
    agent = build_agent()
    messages = [HumanMessage(content=query)]
    result = await agent.ainvoke({"messages": messages})

    final_messages = result.get("messages", [])
    answer = ""
    tool_calls_made = []

    for msg in final_messages:
        if hasattr(msg, "content") and msg.__class__.__name__ == "AIMessage":
            if msg.content:
                answer = msg.content
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            tool_calls_made.extend(
                [{"name": tc["name"], "args": tc["args"]} for tc in msg.tool_calls]
            )

    return {"answer": answer, "tool_calls": tool_calls_made}
