# Talent Market Scout Agent

An AI-powered talent market research agent built using **LangGraph, LangChain, Groq, and the Adzuna Jobs API**.

The agent researches a job role in a specified location and generates a structured market brief covering hiring demand, compensation trends, and in-demand skills. It supports human-in-the-loop clarification, adaptive search broadening, duplicate removal, batch analysis, and downloadable reports.

## Key Features

- **Human-in-the-loop clarification:** Pauses ambiguous requests and resumes after receiving the user's answer.
- **LangGraph orchestration:** Stateful workflow with conditional routing and tool execution.
- **LLM-powered job search:** Uses a Groq-powered agent with an Adzuna search tool.
- **Adaptive search:** Broadens search terms when the number of retrieved postings is insufficient, with a maximum of two retries.
- **Duplicate removal:** Prevents duplicate job postings from distorting market statistics.
- **Batch processing:** Analyzes postings in batches of up to 200 and merges aggregate results.
- **Market analysis:** Calculates demand, compensation statistics, salary disclosure coverage, and skill frequency.
- **Structured output:** Uses Pydantic models to validate the generated market brief.
- **Report generation:** Exports JSON and Markdown reports.
- **Interactive dashboard:** Streamlit interface for running searches and viewing results.

## Architecture

```mermaid
flowchart TD
    A[User Input] --> B[Assess Request Clarity]
    B -->|Needs clarification| C[Human Clarification]
    C --> D[Resume Graph]
    B -->|Clear request| E[Plan Search]
    D --> E
    E --> F[LLM Search Agent]
    F --> G[Adzuna Jobs API Tool]
    G --> H[Collect Job Postings]
    H --> I[Deduplicate Postings]
    I --> J{Enough Postings?}
    J -->|No, retries remaining| K[Broaden Search]
    K --> F
    J -->|Yes or retry limit reached| L[Batch Market Analysis]
    L --> M[Generate Pydantic Market Brief]
    M --> N[Generate Markdown Report]
    N --> O[Save JSON and Markdown]
```

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Agent orchestration | LangGraph |
| LLM integration | LangChain |
| Language model provider | Groq |
| Job search data | Adzuna API |
| Structured validation | Pydantic |
| Dashboard | Streamlit |
| Testing | Pytest |

## Project Structure

```text
Talent-Market-Scout-Agent/
├── app.py
├── main.py
├── config.py
├── requirements.txt
├── requirements-lock.txt
├── .env.example
├── graph/
│   ├── state.py
│   ├── workflow.py
│   ├── nodes.py
│   ├── edges.py
│   └── tool_workflow.py
├── tools/
│   ├── jobs_api.py
│   └── mock_jobs.py
├── services/
│   ├── llm.py
│   ├── search_planner.py
│   ├── market_analyzer.py
│   ├── brief_generator.py
│   ├── report_generator.py
│   ├── deduplication.py
│   └── tool_agent.py
├── schemas/
│   └── market_brief.py
├── prompts/
├── tests/
└── samples/
```

## Setup and Installation

### 1. Clone the repository

```bash
git clone <YOUR_PUBLIC_REPOSITORY_URL>
cd Talent-Market-Scout-Agent
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements-lock.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a template.

Required variables:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=your_groq_model
ADZUNA_APP_ID=your_adzuna_app_id
ADZUNA_APP_KEY=your_adzuna_app_key
```

Keep credentials private. Never commit `.env` to the repository.

## Running the Application

### Command-line interface

```powershell
python main.py
```

Enter the requested job role and location when prompted.

### Streamlit dashboard

```powershell
streamlit run app.py
```

Use the local URL printed by Streamlit to access the dashboard.

## Human-in-the-Loop Clarification

The agent checks whether the requested role and location are sufficiently specific before beginning the search.

Example:

| Field | Value |
|---|---|
| Initial role | Engineer |
| Location | Texas, USA |
| Clarification question | What type of Engineer are you looking for? |
| User response | Software Engineer |
| Final search role | Software Engineer |

The workflow uses LangGraph's `interrupt()` mechanism to pause execution and `Command(resume=...)` to continue after receiving the user's response.

The same thread configuration and checkpointer are reused during resumption, preserving the workflow state.

## Search Strategy

1. Assess the role and location.
2. Identify whether clarification is required.
3. Plan relevant search titles.
4. Invoke the Adzuna search tool through the LLM-powered agent.
5. Collect and deduplicate job postings.
6. Check whether enough postings have been retrieved.
7. Broaden the search if necessary, up to two retries.
8. Analyze the collected postings.
9. Generate the structured market brief and reports.

The agent uses retrieved job-posting data rather than inventing job records.

## Batch Processing

The market analyzer uses a batch size of **200 postings**.

For datasets exceeding 200 postings, it:

- Splits the postings into batches.
- Aggregates posting volume and job-title counts.
- Merges company counts across batches.
- Counts each skill at most once per posting.
- Combines salary observations before calculating overall statistics.

Salary observations are grouped by currency and salary period. Incompatible salary groups are not combined into a misleading single salary statistic.

## Market Analysis

### Demand analysis
- Total job postings analyzed.
- Number of companies hiring.
- Job-title distribution.
- Overall demand classification.

### Compensation analysis
- Salary disclosure and missing-salary counts.
- Median salary.
- Middle 50% salary range where available.
- Currency and salary-period grouping.
- Salary data reliability.

### Skills analysis
- Frequently requested skills.
- Number of postings mentioning each skill.
- Aggregated skill frequency across batches.

## Structured Market Brief

The Pydantic-validated market brief includes:

- Executive summary.
- Market insights with confidence levels and supporting posting counts.
- Hiring recommendations.
- Suggested job titles.
- Salary recommendations where reliable data is available.
- Relevant skills for job descriptions.
- Hiring outlook with supporting reasoning.
- Limitations and assumptions.

The Markdown report presents these findings in a readable format. JSON output preserves structured data and run metadata.

## Sample Runs

The `samples/` directory contains example JSON and Markdown reports.

### Example 1: Clear request
- Role: Data Analyst
- Location: Bangalore, India
- Demonstrates a direct search and market analysis.

### Example 2: Ambiguous request
- Initial role: Engineer
- Location: Texas, USA
- Clarification response: Software Engineer
- Demonstrates graph interruption, user clarification, and workflow resumption.

The saved run metadata includes clarification questions and answers, postings analyzed, assumptions, and analysis results.

## Testing

Run all tests:

```powershell
python -m pytest -q
```

Run market analyzer tests:

```powershell
python -m pytest tests\test_market_analyzer.py -v
```

The test suite covers:

- Demand analysis.
- Compensation calculations.
- Skills aggregation.
- Batch-processing boundaries.
- Merging company and job-title counts.
- Preventing duplicate skill counts within a posting.
- Salary-statistic aggregation across batches.
- Mixed currency and salary-period handling.
- Invalid batch-size validation.
- API error handling.
- Graph and human-in-the-loop behavior.
- Report generation.

## Error Handling and Limitations

- Missing API credentials are handled with structured errors.
- API rate limits and server errors are handled without treating failed requests as successful searches.
- Authentication failures, timeouts, request exceptions, and invalid API responses are handled.
- Small or niche markets may return insufficient postings.
- Job-board coverage affects the completeness of the results.
- Salary data may be missing or reported in different currencies or periods.
- Salary periods are not inferred when the source does not provide them.
- Confidence in market insights depends on sample size and data quality.
- The current `MemorySaver` checkpointer is in-memory; state is not persisted across application restarts.

## Security

- Store API credentials in `.env`.
- Keep `.env`, `.venv`, private logs, and credentials out of version control.
- Use `.env.example` to document required environment variables without exposing secrets.
- Do not upload private assessment documents or API keys to the public repository.

## Future Improvements

- Persistent checkpoint storage.
- Additional job-board integrations.
- Historical market trend tracking.
- More advanced salary normalization.
- Better geographic and seniority-based comparisons.
- Production deployment with authentication and persistent storage.

## License

Add an appropriate open-source license before distributing this repository publicly.
