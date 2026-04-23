"""
Agent 1: Competitor Research
- يبحث عن معلومات CrowdWisdomTrading والمنافسين
- يستخدم Apify للسكرابينج + OpenRouter للتحليل
"""

import json
import logging
from tools.apify_scraper import scrape_website, search_google
from tools.llm_client import call_llm
from config import TARGET_URL, TARGET_COMPANY, COMPETITORS

logger = logging.getLogger(__name__)


def research_company(url: str, company_name: str) -> dict:
    """Research a single company by scraping their website."""
    logger.info(f"Researching company: {company_name}")

    # Scrape website
    scraped = scrape_website(url)
    pages = scraped.get("pages", [])
    content = ""
    for page in pages[:3]:
        content += page.get("text", "") + "\n\n"
    content = content[:3000]  # limit tokens

    # Also do a Google search
    search_results = search_google(f"{company_name} prediction markets review features pricing")
    search_snippets = "\n".join([
        f"- {r['title']}: {r['description']}" for r in search_results[:5]
    ])

    # Ask LLM to extract info
    prompt = f"""
You are a market research analyst. Based on the following data about "{company_name}", extract structured information.

WEBSITE CONTENT:
{content}

GOOGLE SEARCH RESULTS:
{search_snippets}

Extract the following in JSON format:
{{
  "company_name": "",
  "website": "",
  "tagline": "",
  "main_features": [],
  "target_audience": "",
  "pricing_model": "",
  "unique_value_proposition": "",
  "weaknesses": [],
  "strengths": []
}}

Return ONLY valid JSON, no extra text.
"""
    try:
        response = call_llm(prompt, system="You are a precise market research analyst. Return only valid JSON.")
        # Clean response
        response = response.strip()
        if response.startswith("```"):
            response = response.split("```")[1]
            if response.startswith("json"):
                response = response[4:]
        data = json.loads(response)
    except Exception as e:
        logger.warning(f"LLM JSON parse failed for {company_name}: {e}")
        data = {
            "company_name": company_name,
            "website": url,
            "tagline": "N/A",
            "main_features": [],
            "target_audience": "N/A",
            "pricing_model": "N/A",
            "unique_value_proposition": "N/A",
            "weaknesses": [],
            "strengths": [],
        }

    data["raw_content_preview"] = content[:500]
    return data


def research_competitor_online(competitor_name: str) -> dict:
    """Research a competitor using Google search only (no direct scrape)."""
    logger.info(f"Researching competitor online: {competitor_name}")

    results = search_google(f"{competitor_name} prediction market features pricing review 2024")
    snippets = "\n".join([
        f"- {r['title']}: {r['description']}" for r in results[:8]
    ])

    prompt = f"""
You are a market research analyst. Based on these Google search results about "{competitor_name}" (a prediction markets platform), extract key information.

SEARCH RESULTS:
{snippets}

Return this JSON:
{{
  "company_name": "{competitor_name}",
  "tagline": "",
  "main_features": [],
  "target_audience": "",
  "pricing_model": "",
  "unique_value_proposition": "",
  "strengths": [],
  "weaknesses": []
}}

Return ONLY valid JSON.
"""
    try:
        response = call_llm(prompt, system="You are a precise market research analyst. Return only valid JSON.")
        response = response.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
        data = json.loads(response)
    except Exception as e:
        logger.warning(f"Failed to parse competitor data for {competitor_name}: {e}")
        data = {"company_name": competitor_name, "error": str(e)}

    return data


def run_competitor_research() -> dict:
    """Main function - runs full competitor research."""
    logger.info("=== Agent 1: Starting Competitor Research ===")

    results = {
        "target": {},
        "competitors": [],
    }

    # Research our target company
    logger.info(f"Step 1: Researching target - {TARGET_COMPANY}")
    results["target"] = research_company(TARGET_URL, TARGET_COMPANY)

    # Research each competitor
    for competitor in COMPETITORS:
        logger.info(f"Step 2: Researching competitor - {competitor}")
        comp_data = research_competitor_online(competitor)
        results["competitors"].append(comp_data)

    logger.info("=== Agent 1: Competitor Research Complete ===")
    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    data = run_competitor_research()
    print(json.dumps(data, indent=2, ensure_ascii=False))
