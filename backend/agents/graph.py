
from langgraph.graph import StateGraph, START, END

from backend.agents.state import AgentState
from backend.agents.router import classify_question
from backend.agents.sql_agent import sql_agent
from backend.agents.rag_agent import rag_agent
from backend.agents.hybrid_agent import hybrid_agent


def route_question(state: AgentState):
    return state["route"]


def build_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("classifier", classify_question)
    workflow.add_node("sql_agent", sql_agent)
    workflow.add_node("rag_agent", rag_agent)
    workflow.add_node("hybrid_agent", hybrid_agent)

    workflow.add_edge(START, "classifier")

    workflow.add_conditional_edges(
        "classifier",
        route_question,
        {
            "sql": "sql_agent",
            "rag": "rag_agent",
            "hybrid": "hybrid_agent"
        }
    )

    workflow.add_edge("sql_agent", END)
    workflow.add_edge("rag_agent", END)
    workflow.add_edge("hybrid_agent", END)

    return workflow.compile()


business_graph = build_graph()
