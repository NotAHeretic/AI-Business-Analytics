import os
import requests
import streamlit as st
import plotly.express as px
import pandas as pd


BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

API_BASE_URL = f"{BACKEND_URL}/api"
REQUEST_TIMEOUT = 60
MAX_FILE_SIZE = 20 * 1024 * 1024


st.set_page_config(
    page_title="AI Business Analytics",
    page_icon="📊",
    layout="wide"
)


# --------------------------------------------------
# API HELPERS
# --------------------------------------------------

def fetch_analytics(endpoint):
    try:
        response = requests.get(
            f"{API_BASE_URL}/analytics/{endpoint}",
            timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
        return response.json()

    except requests.exceptions.RequestException as error:
        st.error(f"Could not load {endpoint} analytics: {error}")
        return None


def to_dataframe(data):
    if isinstance(data, list):
        return pd.DataFrame(data)

    if isinstance(data, dict):
        if isinstance(data.get("data"), list):
            return pd.DataFrame(data["data"])

        return pd.DataFrame([data])

    return pd.DataFrame()


def format_currency(value):
    return f"${value:,.2f}"


def render_answer(answer):
    """Render AI responses without breaking currency formatting."""
    st.markdown(answer.replace("$", r"\$"))


def upload_file(endpoint, uploaded_file, content_type, timeout=300):
    """Send an uploaded file to the backend."""

    response = requests.post(
        f"{API_BASE_URL}/upload/{endpoint}",
        files={
            "file": (
                uploaded_file.name,
                uploaded_file.getvalue(),
                content_type
            )
        },
        timeout=timeout
    )

    response.raise_for_status()
    return response.json()


def show_upload_error(error):
    """Display backend upload errors."""

    try:
        detail = error.response.json().get(
            "detail",
            "Upload failed."
        )
    except (ValueError, AttributeError):
        detail = "Upload failed."

    st.error(f"Upload failed: {detail}")


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "business_insights" not in st.session_state:
    st.session_state.business_insights = None


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:
    st.title("InsightIQ")
    st.caption("AI Business Intelligence Platform")

    st.divider()

    page = st.radio(
        "Navigation",
        ["Dashboard", "AI Assistant", "Document Upload"]
    )

    st.divider()

    st.caption("Powered by FastAPI, LangGraph and Gemini")


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

if page == "Dashboard":

    st.title("Business Overview")
    st.caption("Sales and profitability analysis")

    with st.spinner("Loading business analytics..."):

        summary_data = fetch_analytics("summary")
        category_data = fetch_analytics("category")
        region_data = fetch_analytics("region")
        monthly_data = fetch_analytics("monthly")
        subcategory_data = fetch_analytics("subcategory")
        top_products_data = fetch_analytics("top-products")
        worst_products_data = fetch_analytics("worst-products")
        anomalies_data = fetch_analytics("anomalies")

    if summary_data is None:
        st.error("Dashboard could not load. Check the FastAPI backend.")
        st.stop()

    if "data" in summary_data and isinstance(summary_data["data"], dict):
        summary = summary_data["data"]
    else:
        summary = summary_data

    total_sales = summary.get("total_sales", 0)
    total_profit = summary.get("total_profit", 0)
    total_orders = summary.get("total_orders", 0)
    total_quantity = summary.get("total_quantity", 0)

    # KPI CARDS

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Sales", format_currency(total_sales))
    col2.metric("Total Profit", format_currency(total_profit))
    col3.metric("Total Orders", f"{total_orders:,}")
    col4.metric("Units Sold", f"{total_quantity:,}")

    st.divider()

    # AI BUSINESS INSIGHTS

    st.subheader("AI-Generated Business Insights")

    if st.button("Generate Business Insights", type="primary"):

        try:
            with st.spinner("Analyzing business data with Gemini..."):

                response = requests.get(
                    f"{API_BASE_URL}/analytics/insights",
                    timeout=120
                )

                response.raise_for_status()

                result = response.json()

                st.session_state.business_insights = result.get(
                    "insights",
                    "No insights returned."
                )

        except requests.exceptions.RequestException as error:
            st.error(f"Could not generate business insights: {error}")

    if st.session_state.business_insights:
        render_answer(st.session_state.business_insights)
    else:
        st.info(
            "Click the button to generate AI-powered business insights."
        )

    st.divider()

    # CATEGORY AND REGION

    col1, col2 = st.columns(2)

    category_df = to_dataframe(category_data)
    region_df = to_dataframe(region_data)

    with col1:
        st.subheader("Sales by Category")

        if not category_df.empty:
            fig = px.bar(
                category_df,
                x="category",
                y="total_sales",
                color="category",
                title="Category Revenue",
                labels={
                    "category": "Category",
                    "total_sales": "Sales"
                }
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Category data unavailable.")

    with col2:
        st.subheader("Sales by Region")

        if not region_df.empty:
            fig = px.bar(
                region_df,
                x="region",
                y="total_sales",
                color="region",
                title="Regional Revenue",
                labels={
                    "region": "Region",
                    "total_sales": "Sales"
                }
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Regional data unavailable.")

    st.divider()

    # MONTHLY SALES TREND

    st.subheader("Monthly Sales Trend")

    monthly_df = to_dataframe(monthly_data)

    if not monthly_df.empty:
        monthly_df["month"] = pd.to_datetime(monthly_df["month"])

        fig = px.line(
            monthly_df,
            x="month",
            y="total_sales",
            markers=True,
            title="Monthly Revenue",
            labels={
                "month": "Month",
                "total_sales": "Sales"
            }
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Monthly sales data unavailable.")

    st.divider()

    # ANOMALY DETECTION

    st.subheader("Detected Business Anomalies")

    if anomalies_data and isinstance(anomalies_data, dict):

        anomalies = anomalies_data.get("anomalies", [])

        st.metric(
            "Total Anomalies Detected",
            anomalies_data.get("total_anomalies", 0)
        )

        if anomalies:
            anomaly_df = pd.DataFrame(anomalies)

            anomaly_df["metric"] = anomaly_df["metric"].replace({
                "total_sales": "Total Sales",
                "total_profit": "Total Profit"
            })

            anomaly_df["value"] = anomaly_df["value"].apply(
                format_currency
            )

            st.dataframe(
                anomaly_df,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.success("No unusual monthly values detected.")

    else:
        st.info("Anomaly data unavailable.")

    st.divider()

    # SUBCATEGORY PROFITABILITY

    st.subheader("Subcategory Profitability")

    subcategory_df = to_dataframe(subcategory_data)

    if not subcategory_df.empty:
        subcategory_df = subcategory_df.sort_values(
            "total_profit",
            ascending=True
        )

        fig = px.bar(
            subcategory_df,
            x="total_profit",
            y="sub_category",
            color="total_profit",
            orientation="h",
            color_continuous_scale="RdYlGn",
            title="Profit and Loss by Subcategory",
            labels={
                "total_profit": "Profit",
                "sub_category": "Subcategory"
            }
        )

        fig.add_vline(x=0, line_dash="dash")

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Subcategory data unavailable.")

    st.divider()

    # PRODUCT PERFORMANCE

    col1, col2 = st.columns(2)

    top_df = to_dataframe(top_products_data)
    worst_df = to_dataframe(worst_products_data)

    with col1:
        st.subheader("Top Performing Products")

        if not top_df.empty:
            st.dataframe(
                top_df,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("Top product data unavailable.")

    with col2:
        st.subheader("Worst Performing Products")

        if not worst_df.empty:
            st.dataframe(
                worst_df,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("Worst product data unavailable.")


# --------------------------------------------------
# AI ASSISTANT
# --------------------------------------------------

elif page == "AI Assistant":

    st.title("AI Business Assistant")

    st.caption(
        "Ask questions about sales, profitability and business documents."
    )

    if st.button("Clear conversation"):
        st.session_state.messages = []
        st.rerun()

    # DISPLAY CONVERSATION HISTORY

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            if message["role"] == "assistant":
                render_answer(message["content"])
            else:
                st.markdown(message["content"])

            if message["role"] == "assistant":

                if message.get("route"):
                    st.caption(
                        f"Agent route: {message['route'].upper()}"
                    )

                if message.get("sources"):
                    with st.expander("Document Sources"):
                        for source in message["sources"]:
                            st.write(
                                f"**{source['filename']}** "
                                f"— Page {source['page']}"
                            )

                if message.get("analytics_data"):
                    with st.expander("Analytics Data"):
                        st.json(message["analytics_data"])

    # CHAT INPUT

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
                        f"{API_BASE_URL}/chat",
                        json={"question": question},
                        timeout=120
                    )

                    response.raise_for_status()
                    result = response.json()

                    answer = result.get(
                        "answer",
                        "No answer returned."
                    )

                    route = result.get("route")
                    sources = result.get("sources", [])
                    analytics_data = result.get("analytics_data")

                    render_answer(answer)

                    if route:
                        st.caption(f"Agent route: {route.upper()}")

                    if sources:
                        with st.expander("Document Sources"):
                            for source in sources:
                                st.write(
                                    f"**{source['filename']}** "
                                    f"— Page {source['page']}"
                                )

                    if analytics_data:
                        with st.expander("Analytics Data"):
                            st.json(analytics_data)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "route": route,
                        "sources": sources,
                        "analytics_data": analytics_data
                    })

                except requests.exceptions.RequestException:
                    error_message = (
                        "Could not connect to the backend. "
                        "Check whether FastAPI is running."
                    )

                    st.error(error_message)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_message
                    })


# --------------------------------------------------
# DOCUMENT UPLOAD
# --------------------------------------------------

elif page == "Document Upload":

    st.title("Data and Document Upload")

    st.caption(
        "Upload business reports and datasets "
        "to make them available to the AI platform."
    )

    # --------------------------------------------------
    # PDF UPLOAD
    # --------------------------------------------------

    st.subheader("Upload PDF")

    st.caption(
        "PDF documents are processed into searchable text chunks "
        "with embeddings."
    )

    uploaded_pdf = st.file_uploader(
        "Choose a PDF document",
        type=["pdf"],
        accept_multiple_files=False,
        key="pdf_uploader"
    )

    if uploaded_pdf is not None:

        st.info(
            f"Selected file: {uploaded_pdf.name} "
            f"({uploaded_pdf.size / (1024 * 1024):.2f} MB)"
        )

        if uploaded_pdf.size > MAX_FILE_SIZE:
            st.error("File size cannot exceed 20 MB.")

        elif st.button("Upload and Process PDF", type="primary"):

            try:
                with st.spinner(
                    "Extracting text and generating embeddings..."
                ):
                    result = upload_file(
                        endpoint="pdf",
                        uploaded_file=uploaded_pdf,
                        content_type="application/pdf"
                    )

                data = result["data"]

                st.success(result["message"])

                col1, col2, col3 = st.columns(3)

                col1.metric("Document ID", data["document_id"])
                col2.metric("Total Pages", data["total_pages"])
                col3.metric("Total Chunks", data["total_chunks"])

                st.write(f"**Filename:** {data['filename']}")

            except requests.exceptions.HTTPError as error:
                show_upload_error(error)

            except requests.exceptions.RequestException as error:
                st.error(f"Backend connection failed: {error}")

    st.divider()

    # --------------------------------------------------
    # CSV UPLOAD
    # --------------------------------------------------

    st.subheader("Upload CSV Dataset")

    st.caption(
        "CSV datasets are stored in separate PostgreSQL tables. "
        "The existing sales table is not modified."
    )

    uploaded_csv = st.file_uploader(
        "Choose a CSV dataset",
        type=["csv"],
        accept_multiple_files=False,
        key="csv_uploader"
    )

    if uploaded_csv is not None:

        st.info(
            f"Selected file: {uploaded_csv.name} "
            f"({uploaded_csv.size / (1024 * 1024):.2f} MB)"
        )

        if uploaded_csv.size > MAX_FILE_SIZE:
            st.error("File size cannot exceed 20 MB.")

        elif st.button("Upload CSV Dataset", type="primary"):

            try:
                with st.spinner(
                    "Validating CSV and storing dataset in PostgreSQL..."
                ):
                    result = upload_file(
                        endpoint="csv",
                        uploaded_file=uploaded_csv,
                        content_type="text/csv"
                    )

                data = result["data"]

                if data.get("duplicate"):
                    st.warning(
                        "This dataset already exists. Existing dataset returned."
                    )
                else:
                    st.success(result["message"])

                col1, col2, col3 = st.columns(3)

                col1.metric("Dataset ID", data["dataset_id"])
                col2.metric("Total Rows", f"{data['total_rows']:,}")
                col3.metric("Total Columns", data["total_columns"])

                st.write(f"**Filename:** {data['filename']}")
                st.write(f"**Database table:** `{data['table_name']}`")

                with st.expander("Dataset column mapping"):
                    st.json(data["columns"])

            except requests.exceptions.HTTPError as error:
                show_upload_error(error)

            except requests.exceptions.RequestException as error:
                st.error(f"Backend connection failed: {error}")
