# Talent Market Scout Agent — Architecture

## 1. System Overview

Talent Market Scout Agent is an AI-powered market research application that analyzes job postings for a requested role and location.

It uses LangGraph to coordinate request clarification, job search, data collection, market analysis, and report generation.

The application produces structured JSON and Markdown reports covering hiring demand, compensation trends, frequently requested skills, and hiring recommendations.

## 2. System Architecture

```mermaid
flowchart TD
    A[User: Role and Location] --> B[Clarity Assessment]
    B -->|Ambiguous| C[Human-in-the-Loop Clarification]
    C -->|Resume with Command| D[Search Planning]
    B -->|Clear Request| D
    D --> E[LLM Search Agent]
    E --> F[Adzuna Jobs API Tool]
    F --> G[Collect Postings]
    G --> H[Deduplicate Postings]
    H --> I{Enough Postings?}
    I -->|No: Retry Available| J[Broaden Search]
    J --> D
    I -->|Yes or Retry Limit Reached| K[Market Analysis]
    K --> L[Structured Market Brief]
    L --> M[Markdown Report]
    M --> N[JSON and Markdown Outputs]
```

### Main Components

- **LangGraph:** Orchestrates the workflow using a typed state, nodes, and conditional routing.
- **Clarity assessment:** Determines whether the user's request needs clarification.
- **Clarification node:** Uses human-in-the-loop interaction to resolve ambiguous requests.
- **Search planning:** Generates relevant job-title variations.
- **LLM search agent:** Uses Groq and decides when to invoke the available Adzuna search tool.
- **Jobs API tool:** Retrieves job postings and handles API errors.
- **Collection and deduplication:** Extracts results, tracks processed tool calls, and removes duplicate postings.
- **Market analyzer:** Calculates demand, compensation, and skill trends.
- **Brief generator:** Produces structured, validated market insights.
- **Report generator:** Converts the market brief into a Markdown report.
- **Streamlit UI:** Provides an interactive dashboard and clarification workflow.

## 3. Human-in-the-Loop Design

Ambiguous requests are handled using LangGraph's `interrupt()` mechanism.

For example, when a user enters:

- Role: Engineer
- Location: Texas, USA

The system identifies that the engineering discipline is unclear and asks:

"What type of Engineer are you looking for?"

The graph pauses and waits for the user's response.

After receiving the answer, the workflow resumes using `Command(resume=answers)` with the same thread ID and checkpointer configuration.

This preserves the existing workflow state and allows execution to continue without restarting the entire process.

Both the CLI and Streamlit interface support this clarification flow.

## 4. Job Search Strategy

The search workflow uses an LLM connected to the Adzuna job-search tool.

- The initial request is assessed for clarity.
- Relevant job-title variations are generated.
- The LLM can invoke the search tool to retrieve job postings.
- Results are collected and deduplicated.
- Search broadening is attempted when the collected results are insufficient.
- A maximum of two search broadening retries is allowed.
- The workflow proceeds to analysis when the target is reached or the retry limit is exhausted.

The system uses live job-search results and does not intentionally fabricate job postings.

## 5. Market Analysis Strategy

The market analyzer evaluates three primary dimensions.

### Hiring Demand

- Total job postings analyzed.
- Unique employers represented.
- Distribution of postings across job titles.
- Hiring demand patterns.

### Compensation

- Median salary.
- Middle 50% salary range (25th to 75th percentile).
- Salary sample size.
- Compensation grouped by currency and salary period.
- Salary disclosure and data reliability indicators where supported by available data.

Invalid or missing salary values are excluded from salary calculations.

Different currencies and salary periods are kept separate rather than being combined into misleading comparisons.

### Skills Analysis

- Frequently requested technical skills.
- Skill frequency across job postings.
- Controlled skill vocabulary to merge common naming variations.
- Each skill is counted at most once per posting.

### Large Dataset Handling

When more than 200 postings are available, analysis is performed in batches.

Batch-level results are aggregated into a combined analysis. Salary statistics are calculated from the combined salary observations rather than averaging batch medians.

## 6. Structured Market Brief and Reports

The system generates a structured market brief using Pydantic validation.

The output includes:

- Executive summary.
- Market demand insights.
- Compensation insights.
- Frequently requested skills.
- Hiring recommendations.
- Suggested job titles.
- Relevant salary bands and skills for job descriptions, where supported by the data.
- Hiring outlook with supporting reasoning.
- Confidence indicators and the number of postings behind insights.
- Run notes, assumptions, clarification questions, answers, and errors.

The final output is saved in both JSON and Markdown formats.

## 7. Failure Modes and Handling

| Failure mode | Handling |
|---|---|
| Ambiguous job title | Pause for human clarification |
| Insufficient job postings | Broaden search up to two times |
| Duplicate postings | Deduplicate collected records |
| Missing salary information | Exclude invalid observations |
| Mixed currencies | Keep currency groups separate |
| Mixed salary periods | Keep salary-period groups separate |
| API rate limits | Record structured API errors |
| API authentication failure | Report the API error |
| API timeout or connection failure | Handle gracefully and record errors |
| Invalid API response | Handle parsing failures |
| Large posting volume | Process in batches of up to 200 |

The system records errors and relevant run notes to make execution more transparent.

## 8. Technology Stack

| Layer | Technology |
|---|---|
| Programming language | Python |
| Workflow orchestration | LangGraph |
| LLM integration | LangChain, Groq |
| Job data source | Adzuna API |
| Structured output | Pydantic |
| Dashboard | Streamlit |
| Data analysis | Python |
| Testing | Pytest |
| Configuration | Environment variables and `.env` |

## 9. Future Improvements

- Integrate additional job-board and recruitment data sources.
- Add persistent checkpoint storage for long-running workflows.
- Improve salary normalization across currencies and salary periods.
- Track historical hiring demand and compensation trends.
- Improve search relevance evaluation.
- Add automated evaluation of generated market insights.
- Expand monitoring, logging, and production deployment capabilities.

## 10. Engineering Priorities

The implementation prioritizes reliable workflow orchestration, meaningful human-in-the-loop interaction, transparent market metrics, validated structured outputs, and graceful handling of incomplete or inconsistent data.

The system aims to distinguish observed job-market evidence from assumptions so that users can interpret generated insights with appropriate confidence.