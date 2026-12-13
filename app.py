
import json
import uuid

import pandas as pd
import streamlit as st

from langgraph.types import Command
from graph.workflow import graph
from main import create_initial_state


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Talent Market Scout",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .stApp {
        background-color: #0b1120;
    }
    [data-testid="stSidebar"] {
        background-color: #111827;
    }
    .main-title {
        font-size: 2.4rem;
        font-weight: 750;
        color: #f8fafc;
        margin-bottom: 0;
    }
    .subtitle {
        color: #94a3b8;
        margin-top: 5px;
        margin-bottom: 25px;
    }
    .section-title {
        color: #f8fafc;
        font-size: 1.25rem;
        font-weight: 650;
        margin-top: 20px;
    }
    div[data-testid="stMetric"] {
        background: #172033;
        border: 1px solid #29364d;
        padding: 16px;
        border-radius: 12px;
    }
    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

defaults = {
    "result": None,
    "config": None,
    "pending_interrupts": [],
    "running": False,
    "error": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def get_interrupt_payload(interrupt):
    payload = interrupt.value

    if isinstance(payload, dict):
        return payload

    return {"message": str(payload), "questions": []}


def build_answers(interrupts, responses):
    answers = {}

    for index, interrupt in enumerate(interrupts):
        payload = get_interrupt_payload(interrupt)
        questions = payload.get("questions", [])

        for question_index, question in enumerate(questions):
            response_key = f"answer_{index}_{question_index}"
            answer = responses.get(response_key, "").strip()

            if not answer:
                continue

            normalized = question.lower()

            if any(word in normalized for word in [
                "location", "city", "country", "where"
            ]):
                answers["location"] = answer
            else:
                answers["discipline"] = answer

    return answers


def format_indian_number(value):
    """Format numbers using Indian comma grouping."""

    number = f"{value:.2f}"
    integer, decimal = number.split(".")

    if len(integer) <= 3:
        return f"{integer}.{decimal}"

    last_three = integer[-3:]
    remaining = integer[:-3]

    groups = []

    while remaining:
        groups.insert(0, remaining[-2:])
        remaining = remaining[:-2]

    formatted_integer = ",".join(groups) + "," + last_three

    return f"{formatted_integer}.{decimal}"


def format_salary(value, currency):
    """Format salary according to the currency."""

    if value is None:
        return "N/A"

    try:
        amount = float(value)

        if amount <= 0:
            return "N/A"

        currency = str(currency or "").upper()

        symbols = {
            "INR": "₹",
            "USD": "$",
            "GBP": "£",
            "EUR": "€",
            "CAD": "C$",
            "AUD": "A$",
            "SGD": "S$"
        }

        if currency == "INR":
            return "₹" + format_indian_number(amount)

        symbol = symbols.get(currency)

        if symbol:
            return symbol + f"{amount:,.2f}"

        return f"{currency} {amount:,.2f}".strip()

    except (ValueError, TypeError):
        return "N/A"


def make_export(result):
    brief = result.get("market_brief") or {}
    compensation = result.get("compensation_analysis") or {}

    export_data = {
        "role": result.get("role"),
        "location": result.get("location"),
        "market_brief": brief,
        "run_metadata": {
            "postings_analyzed": result.get("total_postings", 0),
            "target_postings": result.get("target_postings", 50),
            "search_retries": result.get("retry_count", 0),
            "date_range": result.get("date_range"),
            "currency": (
                compensation.get("currency")
                or result.get("currency")
            ),
            "search_titles": result.get("search_titles", []),
            "clarification_questions": result.get(
                "clarification_questions", []
            ),
            "clarification_answers": result.get(
                "clarification_answers"
            ),
            "run_notes": result.get("run_notes", []),
            "assumptions": brief.get("data_limitations", []),
            "errors": result.get("errors", [])
        }
    }

    return json.dumps(
        export_data,
        indent=4,
        ensure_ascii=False,
        default=str
    )


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

def display_dashboard(result):
    brief = result.get("market_brief") or {}
    demand = result.get("demand_analysis") or {}
    compensation = result.get("compensation_analysis") or {}
    skills = result.get("skills_analysis") or {}

    st.markdown("---")
    st.markdown("## Market Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Job Postings",
        result.get("total_postings", 0)
    )

    col2.metric(
        "Companies Hiring",
        demand.get("companies_hiring", 0)
    )

    col3.metric(
        "Demand Level",
        demand.get("demand_level", "Unknown")
    )

    col4.metric(
        "Search Retries",
        result.get("retry_count", 0)
    )

    # Executive summary
    st.markdown("### Executive Summary")

    st.info(
        brief.get(
            "executive_summary",
            "No executive summary available."
        )
    )

    # Hiring outlook
    outlook = brief.get("hiring_outlook") or {}

    st.markdown("### Hiring Outlook")

    status = outlook.get("status", "Unknown")
    explanation = outlook.get(
        "explanation",
        "No explanation available."
    )

    with st.container(border=True):
        st.markdown(f"**Market Status: {status}**")
        st.write(explanation)

    # Compensation
    st.markdown("### Compensation Analysis")

    currency = (
        compensation.get("currency")
        or result.get("currency")
        or ""
    )

    median = compensation.get("median_salary")

    formatted_salary = format_salary(median, currency)

    salary_col1, salary_col2, salary_col3 = st.columns(3)

    salary_col1.metric(
        "Median Salary",
        formatted_salary
    )

    salary_col2.metric(
        "Salary Disclosures",
        compensation.get("salary_disclosed_count", 0)
    )

    salary_col3.metric(
        "Missing Salaries",
        compensation.get("salary_missing_count", 0)
    )

    if median is not None:
        salary_period = compensation.get(
            "salary_period",
            "unspecified"
        )

        st.caption(
            f"Currency: {currency or 'Not specified'} | "
            f"Salary period: {salary_period}"
        )

    if compensation.get("salary_groups"):
        st.markdown("#### Salary Breakdown")

        st.dataframe(
            pd.DataFrame(compensation["salary_groups"]),
            use_container_width=True,
            hide_index=True
        )

    # Skills
    st.markdown("### Most Requested Skills")

    top_skills = skills.get("top_skills", [])

    if top_skills:
        skills_df = pd.DataFrame(top_skills)

        skills_df = skills_df.rename(columns={
            "posting_count": "Postings",
            "percentage": "Percentage"
        })

        st.bar_chart(
            skills_df.set_index("skill")["Postings"],
            horizontal=True
        )

        st.dataframe(
            skills_df,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.warning("No skill data available.")

    # Insights
    st.markdown("### Key Market Insights")

    for insight in brief.get("key_insights", []):
        with st.expander(
            f"{insight.get('category', 'Insight')} — "
            f"{insight.get('confidence', 'Unknown')} confidence"
        ):
            st.write(insight.get("insight", ""))

            st.caption(
                f"Evidence: {insight.get('evidence', 'Not available')}"
            )

    # Recommendations
    st.markdown("### Hiring Recommendations")

    recommendations = brief.get("hiring_recommendations", [])

    if recommendations:
        for item in recommendations:
            with st.expander(
                f"{item.get('priority', 'Normal')} Priority"
            ):
                st.write(item.get("recommendation", ""))
                st.caption(item.get("reason", ""))
    else:
        st.info("No recommendations available.")

    # Limitations
    limitations = brief.get("data_limitations", [])

    if limitations:
        st.markdown("### Data Limitations")

        for limitation in limitations:
            st.warning(limitation)

    # Errors
    errors = result.get("errors", [])

    if errors:
        st.markdown("### Search Errors")

        for error in errors:
            st.error(error)

    # Downloads
    st.markdown("### Download Reports")

    download_col1, download_col2 = st.columns(2)

    export_json = make_export(result)

    with download_col1:
        st.download_button(
            "Download JSON",
            data=export_json,
            file_name="talent_market_report.json",
            mime="application/json",
            use_container_width=True
        )

    with download_col2:
        st.download_button(
            "Download Markdown",
            data=result.get("markdown_report") or "",
            file_name="talent_market_report.md",
            mime="text/markdown",
            use_container_width=True
        )


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:
    st.markdown("## 📊 Talent Scout")

    st.caption("AI-powered hiring market intelligence")

    st.markdown("---")

    st.markdown("### About")

    st.write(
        "Analyze job postings, compensation, hiring demand "
        "and technical skills using an AI-powered LangGraph agent."
    )

    st.markdown("---")

    st.caption("Powered by LangGraph, Groq and Adzuna")


# --------------------------------------------------
# MAIN HEADER
# --------------------------------------------------

st.markdown(
    '<div class="main-title">Talent Market Scout</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'AI-driven hiring market intelligence dashboard'
    '</div>',
    unsafe_allow_html=True
)


# --------------------------------------------------
# SEARCH FORM
# --------------------------------------------------

st.markdown("### Search Hiring Market")

with st.form("market_search_form"):
    col1, col2 = st.columns(2)

    with col1:
        role = st.text_input(
            "Target Job Role",
            placeholder="e.g. Data Analyst"
        )

    with col2:
        location = st.text_input(
            "Target Location",
            placeholder="e.g. Bangalore, India"
        )

    submitted = st.form_submit_button(
        "🔍 Analyze Market",
        type="primary",
        use_container_width=True
    )


if submitted:
    if not role.strip() or not location.strip():
        st.warning("Please enter both a job role and location.")

    else:
        st.session_state.result = None
        st.session_state.pending_interrupts = []
        st.session_state.error = None

        st.session_state.config = {
            "configurable": {
                "thread_id": f"joveo-ui-{uuid.uuid4().hex}"
            }
        }

        initial_state = create_initial_state(
            role=role.strip(),
            location=location.strip()
        )

        try:
            with st.spinner("Analyzing the hiring market..."):
                result = graph.invoke(
                    initial_state,
                    config=st.session_state.config
                )

            if result.get("__interrupt__"):
                st.session_state.pending_interrupts = (
                    result["__interrupt__"]
                )
            else:
                st.session_state.result = result

        except Exception as exc:
            st.session_state.error = str(exc)


# --------------------------------------------------
# HUMAN-IN-THE-LOOP CLARIFICATION
# --------------------------------------------------

if st.session_state.pending_interrupts:
    st.markdown("---")
    st.markdown("## Additional Information Required")

    st.info(
        "The AI agent needs clarification before continuing "
        "the market search."
    )

    responses = {}

    with st.form("clarification_form"):
        for index, interrupt in enumerate(
            st.session_state.pending_interrupts
        ):
            payload = get_interrupt_payload(interrupt)

            message = payload.get(
                "message",
                "Please clarify your request."
            )

            st.write(message)

            questions = payload.get("questions", [])

            for question_index, question in enumerate(questions):
                responses[
                    f"answer_{index}_{question_index}"
                ] = st.text_input(
                    question,
                    key=f"clarification_{index}_{question_index}"
                )

        resume_clicked = st.form_submit_button(
            "Submit Answers and Resume",
            type="primary",
            use_container_width=True
        )

    if resume_clicked:
        answers = build_answers(
            st.session_state.pending_interrupts,
            responses
        )

        if not answers:
            st.warning("Please provide an answer before continuing.")

        else:
            try:
                with st.spinner("Resuming the AI agent..."):
                    result = graph.invoke(
                        Command(resume=answers),
                        config=st.session_state.config
                    )

                st.session_state.pending_interrupts = (
                    result.get("__interrupt__", [])
                )

                if not st.session_state.pending_interrupts:
                    st.session_state.result = result

                st.rerun()

            except Exception as exc:
                st.session_state.error = str(exc)


# --------------------------------------------------
# ERROR DISPLAY
# --------------------------------------------------

if st.session_state.error:
    st.error(
        f"Something went wrong: {st.session_state.error}"
    )


# --------------------------------------------------
# RESULTS
# --------------------------------------------------

if st.session_state.result:
    result = st.session_state.result

    st.markdown("---")

    st.markdown(
        f"### Results: {result.get('role', 'Unknown')} "
        f"— {result.get('location', 'Unknown')}"
    )

    display_dashboard(result)

elif not st.session_state.pending_interrupts:
    st.markdown("---")

    st.markdown(
        """
        <div style="
            background:#172033;
            border:1px solid #29364d;
            border-radius:12px;
            padding:28px;
            text-align:center;
        ">
            <div style="font-size:38px;">📈</div>
            <h3 style="color:#f8fafc;">Ready to explore the talent market?</h3>
            <p style="color:#94a3b8;">
                Enter a job role and location above to generate
                your hiring market intelligence report.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )
