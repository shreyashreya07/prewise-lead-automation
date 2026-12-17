
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./leads.db"
)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

OPENAI_MODEL = os.getenv(
    "OPENAI_MODEL",
    "gpt-4o-mini"
)

APP_NAME = "Prewise Lead Automation"

MAX_FOLLOWUPS = 2
CONFIDENCE_THRESHOLD = 0.70

LLM_MAX_ATTEMPTS = 2
LLM_TIMEOUT_SECONDS = 20
