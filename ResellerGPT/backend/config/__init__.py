"""
Multi-Agent System - Configuration Package

This package contains all configuration settings, including model settings,
environment variables, and agent prompts.
"""

from .settings import get_llm, load_environment
from .prompts import AGENT_PROMPTS

__all__ = [
    "get_llm",
    "load_environment",
    "AGENT_PROMPTS"
] 