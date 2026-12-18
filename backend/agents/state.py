from typing import TypedDict, Optional, Any


class AgentState(TypedDict):
    question: str
    route: Optional[str]
    answer: Optional[str]
    sources: list[dict[str, Any]]
    analytics_data: Optional[Any]