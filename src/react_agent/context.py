"""Define the configurable parameters for the agent."""

from __future__ import annotations

import os
from dataclasses import dataclass, field, fields
from typing import Annotated

from . import prompts

# Load environment variables early - before dataclass field defaults are evaluated
try:
    from dotenv import load_dotenv
    load_dotenv()  # Current directory
    load_dotenv("../.env")  # Parent directory (root of project)
    load_dotenv("../../.env")  # Two levels up
except ImportError:
    pass  # dotenv not installed, rely on system environment variables


@dataclass(kw_only=True)
class Context:
    """The context for the agent."""

    system_prompt: str = field(
        default=prompts.SYSTEM_PROMPT,
        metadata={
            "description": "The system prompt to use for the agent's interactions. "
            "This prompt sets the context and behavior for the agent."
        },
    )

    model: Annotated[str, {"__template_metadata__": {"kind": "llm"}}] = field(
        default="openai/gpt-4o-mini",
        metadata={
            "description": "The name of the language model to use for the agent's main interactions. "
            "Should be in the form: provider/model-name."
        },
    )

    max_search_results: int = field(
        default=10,
        metadata={
            "description": "The maximum number of search results to return for each search query."
        },
    )

    # ========================================================================
    # Phase 8: LLM 工具选择配置参数
    # ========================================================================

    enable_dynamic_tools: bool = field(
        default=True,
        metadata={
            "description": "Enable intelligent dynamic tool selection. "
            "When True, uses a dedicated LLM to analyze the query and conversation history "
            "to select only the most relevant tools. "
            "When False, all tools will be loaded (original behavior). "
            "This can significantly improve response time and accuracy."
        },
    )

    tool_selector_model: str = field(
        default="gpt-4o-mini",
        metadata={
            "description": "The LLM model to use for tool selection. "
            "Recommended: 'gpt-4o-mini' for cost-effective selection, "
            "'deepseek-r1-0528' for fast selection without rate limits. "
            "This is separate from the main agent model."
        },
    )

    min_tool_relevance: float = field(
        default=0.6,
        metadata={
            "description": "Minimum relevance score (0.0-1.0) for a tool to be selected. "
            "Higher values = more selective (only highly relevant tools). "
            "Lower values = more permissive (may include tangentially related tools). "
            "Recommended: 0.5-0.7."
        },
    )

    show_tool_recommendations: bool = field(
        default=True,
        metadata={
            "description": "Show tool recommendation details in CLI before agent response. "
            "When True, displays which tools were selected, their relevance scores, and reasons. "
            "Provides transparency about the agent's tool selection process."
        },
    )

    show_performance_metrics: bool = field(
        default=True,
        metadata={
            "description": "Show performance metrics (response time, token usage, tool calls) after agent response. "
            "Useful for monitoring and optimizing system performance."
        },
    )

    # ========================================================================
    # Phase 9.6: 速率限制配置（Rate Limiting）
    # ========================================================================

    enable_rate_limiting: bool = field(
        default=True,
        metadata={
            "description": "Enable global rate limiting for LLM API calls. "
            "When True, uses a sliding window algorithm to prevent 429 rate limit errors. "
            "Automatically waits when approaching rate limits."
        },
    )

    max_calls_per_minute: int = field(
        default=10,
        metadata={
            "description": "Maximum number of LLM API calls allowed per minute. "
            "Recommended values: 10 (very conservative), 20 (conservative), 30 (moderate). "
            "Adjust based on your API plan limits. "
            "Default lowered to 10 for third-party gateways with strict limits."
        },
    )

    min_call_interval: float = field(
        default=1.0,
        metadata={
            "description": "Minimum time (seconds) between consecutive LLM API calls. "
            "Prevents burst requests. Recommended: 0.5-2.0 seconds. "
            "Lower values = faster response, higher 429 risk. "
            "Default increased to 1.0 for better rate limit compliance."
        },
    )

    # ========================================================================
    # Phase 9: 工作流编排配置（Workflow Orchestration）
    # ========================================================================

    enable_workflow_detection: bool = field(
        default=True,
        metadata={
            "description": "Enable intent classification and workflow detection. "
            "When True, uses IntentRouter to detect predefined workflows (e.g., SEISMIC_FORWARD_1D). "
            "Workflows reduce token usage by 76% (5k vs 21k tokens) for complex multi-step tasks."
        },
    )

    intent_router_model: str = field(
        default="gpt-4o-mini",
        metadata={
            "description": "The LLM model to use for intent classification. "
            "Used to detect which predefined workflow (if any) matches the user's request."
        },
    )

    def __post_init__(self) -> None:
        """Fetch env vars for attributes that were not passed as args.

        This method checks if each field has its default value, and if so,
        attempts to override it with an environment variable.
        Since load_dotenv() is called at module import time, environment
        variables from .env files are available here.
        """
        for f in fields(self):
            if not f.init:
                continue

            # Only override if current value equals the default
            if getattr(self, f.name) == f.default:
                env_var_name = f.name.upper()
                env_value = os.environ.get(env_var_name)

                if env_value is not None:
                    # Convert environment variable to the correct type
                    # Get the actual type by checking the current field value's type
                    current_value = getattr(self, f.name)
                    field_type = type(current_value)

                    # Handle bool fields
                    if field_type is bool:
                        converted_value = env_value.lower() in ('true', '1', 'yes', 'on')
                    # Handle int fields
                    elif field_type is int:
                        try:
                            converted_value = int(env_value)
                        except ValueError:
                            converted_value = f.default
                    # Handle float fields
                    elif field_type is float:
                        try:
                            converted_value = float(env_value)
                        except ValueError:
                            converted_value = f.default
                    # Handle string fields and other types
                    else:
                        converted_value = env_value

                    setattr(self, f.name, converted_value)
