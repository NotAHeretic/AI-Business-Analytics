from backend.rag.answer_generator import answer_question


def rag_agent(state):
    question = state["question"]

    result = answer_question(question)

    return {
        "answer": result["answer"],
        "sources": result["sources"]
    }