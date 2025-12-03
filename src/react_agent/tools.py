"""This module provides example tools for web scraping and search functionality.

It includes a basic Tavily search function (as an example)

These tools are intended as free examples to get started. For production use,
consider implementing more robust and specialized tools tailored to your needs.
"""

from typing import Any, Callable, List, Optional, Union, cast

from langchain_core.tools import StructuredTool
from langchain_tavily import TavilySearch
from langgraph.runtime import get_runtime
from pydantic import BaseModel, Field

from react_agent.context import Context
from react_agent.tools_model_builders import MODEL_BUILDER_TOOLS
from react_agent.tools_wavefield_analysis import WAVEFIELD_ANALYSIS_TOOLS
from react_agent.tools_quality_control import QUALITY_CONTROL_TOOLS
from react_agent.tools_visualization import VISUALIZATION_TOOLS
from react_agent.tools_seismic_engines import SEISMIC_ENGINE_TOOLS


# Pydantic schema for search tool
class SearchInput(BaseModel):
    """Input schema for search tool."""

    query: str = Field(
        description="Search query string to look up on the web"
    )


async def search(query: str) -> Optional[dict[str, Any]]:
    """Search for general web results.

    This function performs a search using the Tavily search engine, which is designed
    to provide comprehensive, accurate, and trusted results. It's particularly useful
    for answering questions about current events.
    """
    runtime = get_runtime(Context)
    wrapped = TavilySearch(max_results=runtime.context.max_search_results)
    return cast(dict[str, Any], await wrapped.ainvoke({"query": query}))


# Wrap the search function as a StructuredTool
SEARCH_TOOL = StructuredTool.from_function(
    func=search,
    name="search",
    description=(
        "Search for general web results using Tavily search engine. "
        "Useful for answering questions about current events, recent information, "
        "or any topic that requires up-to-date web search results."
    ),
    args_schema=SearchInput,
    coroutine=search,  # Specify the async coroutine
)


TOOLS: List[Union[StructuredTool, Callable[..., Any]]] = [
    SEARCH_TOOL,
    *MODEL_BUILDER_TOOLS,
    *WAVEFIELD_ANALYSIS_TOOLS,
    *QUALITY_CONTROL_TOOLS,
    *VISUALIZATION_TOOLS,
    *SEISMIC_ENGINE_TOOLS,  # External Engines: Devito/PyKonal/Reflectivity
]
