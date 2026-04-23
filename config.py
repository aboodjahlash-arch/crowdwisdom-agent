import os
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
APIFY_API_TOKEN = os.getenv("APIFY_API_TOKEN")
TARGET_URL = os.getenv("TARGET_URL", "https://www.crowdwisdomtrading.com/")
TARGET_COMPANY = "CrowdWisdomTrading"

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "meta-llama/llama-3.3-8b-instruct:free"

COMPETITORS = [
    "Kalshi",
    "Polymarket",
    "PredictIt",
    "Metaculus",
    "Manifold Markets",
]

REDDIT_KEYWORDS = [
    "prediction markets trading",
    "crowd wisdom investing",
    "event contracts trading",
    "prediction market platform",
    "forecast trading",
]
