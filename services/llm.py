from langchain_groq import ChatGroq

from config import GROQ_API_KEY, GROQ_MODEL


def get_llm():
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is missing in .env")

    if not GROQ_MODEL:
        raise ValueError("GROQ_MODEL is missing in .env")

    return ChatGroq(
        model=GROQ_MODEL,
        temperature=0
    )