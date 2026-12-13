
import os
import re
import requests

from dotenv import load_dotenv
from langchain_core.tools import tool

load_dotenv()

ADZUNA_BASE_URL = "https://api.adzuna.com/v1/api/jobs"

COUNTRY_CURRENCY = {
    "in": "INR",
    "us": "USD",
    "gb": "GBP",
    "au": "AUD",
    "ca": "CAD",
    "de": "EUR",
    "fr": "EUR",
    "sg": "SGD",
}

SKILL_PATTERNS = {
    "Python": r"\bpython\b",
    "SQL": r"\bsql\b",
    "Java": r"\bjava\b",
    "JavaScript": r"\bjavascript\b",
    "TypeScript": r"\btypescript\b",
    "C++": r"\bc\+\+",
    "C#": r"\bc#",
    "Go": r"\bgolang\b|\bgo language\b",
    "Scala": r"\bscala\b",
    "Rust": r"\brust\b",
    "Machine Learning": r"\bmachine learning\b",
    "Deep Learning": r"\bdeep learning\b",
    "NLP": r"\bnlp\b|\bnatural language processing\b",
    "Computer Vision": r"\bcomputer vision\b",
    "Generative AI": r"\bgenerative ai\b|\bgenai\b",
    "Artificial Intelligence": r"\bartificial intelligence\b",
    "LLMs": r"\bllms?\b|\blarge language models?\b",
    "RAG": r"\brag\b|\bretrieval augmented generation\b",
    "Prompt Engineering": r"\bprompt engineering\b",
    "Agentic AI": r"\bagentic ai\b",
    "AI Agents": r"\bai agents?\b",
    "Transformers": r"\btransformers\b",
    "LangChain": r"\blangchain\b",
    "LangGraph": r"\blanggraph\b",
    "CrewAI": r"\bcrewai\b",
    "Hugging Face": r"\bhugging face\b",
    "PyTorch": r"\bpytorch\b",
    "TensorFlow": r"\btensorflow\b",
    "Scikit-learn": r"\bscikit.learn\b|\bsklearn\b",
    "Keras": r"\bkeras\b",
    "OpenCV": r"\bopencv\b",
    "MLOps": r"\bmlops\b",
    "Fine-tuning": r"\bfine.tuning\b",
    "Model Evaluation": r"\bmodel evaluation\b",
    "Vector Embeddings": r"\bvector embeddings?\b",
    "Semantic Search": r"\bsemantic search\b",
    "FastAPI": r"\bfastapi\b",
    "Flask": r"\bflask\b",
    "Django": r"\bdjango\b",
    "Streamlit": r"\bstreamlit\b",
    "REST API": r"\brest apis?\b",
    "GraphQL": r"\bgraphql\b",
    "Microservices": r"\bmicroservices\b",
    "AWS": r"\baws\b|amazon web services",
    "Azure": r"\bazure\b",
    "Google Cloud": r"\bgoogle cloud\b|\bgcp\b",
    "Docker": r"\bdocker\b",
    "Kubernetes": r"\bkubernetes\b",
    "Terraform": r"\bterraform\b",
    "CI/CD": r"\bci/cd\b",
    "Git": r"\bgit\b",
    "GitHub": r"\bgithub\b",
    "Jenkins": r"\bjenkins\b",
    "PostgreSQL": r"\bpostgresql\b|\bpostgres\b",
    "MySQL": r"\bmysql\b",
    "MongoDB": r"\bmongodb\b",
    "Redis": r"\bredis\b",
    "FAISS": r"\bfaiss\b",
    "Pinecone": r"\bpinecone\b",
    "ChromaDB": r"\bchromadb\b",
    "Elasticsearch": r"\belasticsearch\b",
    "Vector Databases": r"\bvector databases?\b",
    "Pandas": r"\bpandas\b",
    "NumPy": r"\bnumpy\b",
    "Apache Spark": r"\bapache spark\b|\bpyspark\b",
    "Airflow": r"\bairflow\b",
    "Tableau": r"\btableau\b",
    "Power BI": r"\bpower.?bi\b",
    "Excel": r"\bexcel\b",
    "ETL": r"\betl\b",
    "Data Engineering": r"\bdata engineering\b",
    "Data Analysis": r"\bdata analysis\b",
}


def extract_skills(text: str) -> list[str]:
    """Extract recognized technical skills using a controlled vocabulary."""
    if not text:
        return []

    return [
        skill
        for skill, pattern in SKILL_PATTERNS.items()
        if re.search(pattern, text, flags=re.IGNORECASE)
    ]


def detect_country(location: str) -> str:
    value = location.lower()

    if any(x in value for x in [
        "india", "mumbai", "bangalore", "bengaluru",
        "delhi", "pune", "hyderabad", "chennai"
    ]):
        return "in"

    if any(x in value for x in [
        "usa", "united states", "texas", "austin",
        "new york", "california"
    ]):
        return "us"

    if any(x in value for x in [
        "uk", "united kingdom", "london", "england"
    ]):
        return "gb"

    if "australia" in value or "sydney" in value:
        return "au"
    if "canada" in value or "toronto" in value:
        return "ca"
    if "germany" in value or "berlin" in value:
        return "de"
    if "france" in value or "paris" in value:
        return "fr"
    if "singapore" in value:
        return "sg"

    raise ValueError(
        f"Could not determine country from location: {location}"
    )


def normalize_job(raw_job: dict, country: str) -> dict:
    location_data = raw_job.get("location") or {}
    company_data = raw_job.get("company") or {}

    title = raw_job.get("title", "")
    description = raw_job.get("description", "")
    skills = extract_skills(f"{title} {description}")

    return {
        "id": str(raw_job.get("id", "")),
        "title": title,
        "company": company_data.get("display_name", "Unknown"),
        "location": location_data.get("display_name", ""),
        "description": description,
        "skills": skills,
        "salary_min": raw_job.get("salary_min"),
        "salary_max": raw_job.get("salary_max"),
        "salary_currency": COUNTRY_CURRENCY.get(country, "Unknown"),
        "salary_period": "unspecified",
        "salary_is_predicted": raw_job.get("salary_is_predicted"),
        "created": raw_job.get("created"),
        "url": raw_job.get("redirect_url", ""),
        "source": "Adzuna",
        "data_type": "live"
    }


@tool

def search_adzuna_jobs(roles: list[str], location: str) -> dict:
    """Search real job postings using Adzuna with graceful error handling."""
    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")

    if not app_id or not app_key:
        return {
            "source": "Adzuna API",
            "data_type": "live",
            "jobs": [],
            "error": "Adzuna credentials are missing from .env."
        }

    if not roles:
        return {
            "source": "Adzuna API",
            "data_type": "live",
            "jobs": [],
            "error": "At least one job role is required."
        }

    try:
        country = detect_country(location)
    except ValueError as exc:
        return {
            "source": "Adzuna API",
            "data_type": "live",
            "jobs": [],
            "error": str(exc)
        }

    all_jobs = []
    seen_ids = set()

    for role in roles[:5]:
        for page in range(1, 3):
            url = f"{ADZUNA_BASE_URL}/{country}/search/{page}"

            params = {
                "app_id": app_id,
                "app_key": app_key,
                "results_per_page": 20,
                "what": role,
                "where": location,
                "max_days_old": 30,
                "content-type": "application/json"
            }

            try:
                response = requests.get(
                    url, params=params, timeout=20
                )

                if response.status_code in (429, 500, 502, 503, 504):
                    return {
                        "source": "Adzuna API",
                        "data_type": "live",
                        "country": country,
                        "jobs": all_jobs,
                        "error": (
                            f"Adzuna temporarily unavailable "
                            f"(HTTP {response.status_code})."
                        )
                    }

                if response.status_code in (401, 403):
                    return {
                        "source": "Adzuna API",
                        "data_type": "live",
                        "country": country,
                        "jobs": all_jobs,
                        "error": (
                            f"Adzuna authentication/access error "
                            f"(HTTP {response.status_code})."
                        )
                    }

                response.raise_for_status()
                data = response.json()

            except requests.Timeout:
                return {
                    "source": "Adzuna API",
                    "data_type": "live",
                    "country": country,
                    "jobs": all_jobs,
                    "error": "Adzuna request timed out."
                }

            except requests.RequestException as exc:
                return {
                    "source": "Adzuna API",
                    "data_type": "live",
                    "country": country,
                    "jobs": all_jobs,
                    "error": (
                        f"Adzuna request failed: "
                        f"{type(exc).__name__}."
                    )
                }

            except ValueError:
                return {
                    "source": "Adzuna API",
                    "data_type": "live",
                    "country": country,
                    "jobs": all_jobs,
                    "error": "Adzuna returned an invalid JSON response."
                }

            for raw_job in data.get("results", []):
                job = normalize_job(raw_job, country)

                if job["id"] and job["id"] not in seen_ids:
                    seen_ids.add(job["id"])
                    all_jobs.append(job)

    return {
        "source": "Adzuna API",
        "data_type": "live",
        "country": country,
        "currency": COUNTRY_CURRENCY.get(country, "Unknown"),
        "total_jobs": len(all_jobs),
        "jobs": all_jobs
    }
