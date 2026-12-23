"""Agentic RAG for the incident response assistant.

    from rag import retrieve
    result = retrieve("pods restart, OOMKilled", service="search-api", version="5.0.2")
"""
from .agent import AgenticRAG, build_query, retrieve

__all__ = ["AgenticRAG", "build_query", "retrieve"]
