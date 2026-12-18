
import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000/api/chat"

st.set_page_config(
    page_title="AI Business Analytics",
    page_icon="📊",
    layout="wide"
)

st.title("AI Business Analytics")
st.caption("AI-powered Business Intelligence and Decision Support")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Sidebar
with st.sidebar:
    st.header("About")
    st.write(
        "Ask questions about business sales data "
        "and uploaded business documents."
    )

    st.divider()

    if st.button("Clear conversation"):
        st.session_state.messages = []
        st.rerun()

# Display previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        if message["role"] == "assistant":
            if message.get("route"):
                st.caption(f"Agent route: {message['route'].upper()}")

            if message.get("sources"):
                with st.expander("Document sources"):
                    for source in message["sources"]:
                        st.write(
                            f"**{source['filename']}** — "
                            f"Page {source['page']}"
                        )

            if message.get("analytics_data"):
                with st.expander("Analytics data"):
                    st.json(message["analytics_data"])

# Chat input
question = st.chat_input("Ask a business question...")

if question:
    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Analyzing your question..."):
            try:
                response = requests.post(
                    API_URL,
                    json={"question": question},
                    timeout=120
                )

                response.raise_for_status()
                result = response.json()

                answer = result.get("answer", "No answer returned.")

                st.markdown(answer)

                route = result.get("route")
                if route:
                    st.caption(f"Agent route: {route.upper()}")

                sources = result.get("sources", [])
                if sources:
                    with st.expander("Document sources"):
                        for source in sources:
                            st.write(
                                f"**{source['filename']}** — "
                                f"Page {source['page']}"
                            )

                analytics_data = result.get("analytics_data")
                if analytics_data:
                    with st.expander("Analytics data"):
                        st.json(analytics_data)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "route": route,
                    "sources": sources,
                    "analytics_data": analytics_data
                })

            except requests.exceptions.RequestException as error:
                error_message = (
                    "Could not connect to the backend. "
                    "Make sure FastAPI is running."
                )
                st.error(error_message)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_message
                })
