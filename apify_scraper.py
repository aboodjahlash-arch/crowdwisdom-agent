import logging
from apify_client import ApifyClient
from config import APIFY_API_TOKEN

logger = logging.getLogger(__name__)


def get_client() -> ApifyClient:
    if not APIFY_API_TOKEN:
        raise ValueError("APIFY_API_TOKEN is missing from .env")
    return ApifyClient(APIFY_API_TOKEN)


def scrape_website(url: str) -> dict:
    """Scrape a website using Apify's Website Content Crawler."""
    logger.info(f"Scraping website: {url}")
    client = get_client()

    run_input = {
        "startUrls": [{"url": url}],
        "maxCrawlPages": 5,
        "crawlerType": "cheerio",
        "maxCrawlDepth": 1,
    }

    try:
        run = client.actor("apify/website-content-crawler").call(run_input=run_input)
        items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
        logger.info(f"Scraped {len(items)} pages from {url}")
        return {"url": url, "pages": items}
    except Exception as e:
        logger.error(f"Scraping failed for {url}: {e}")
        return {"url": url, "pages": [], "error": str(e)}


def search_google(query: str, max_results: int = 10) -> list:
    """Search Google using Apify's Google Search Scraper."""
    logger.info(f"Google search: {query}")
    client = get_client()

    run_input = {
        "queries": query,
        "maxPagesPerQuery": 1,
        "resultsPerPage": max_results,
        "languageCode": "en",
    }

    try:
        run = client.actor("apify/google-search-scraper").call(run_input=run_input)
        items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
        results = []
        for item in items:
            for r in item.get("organicResults", []):
                results.append({
                    "title": r.get("title"),
                    "url": r.get("url"),
                    "description": r.get("description"),
                })
        logger.info(f"Found {len(results)} search results")
        return results
    except Exception as e:
        logger.error(f"Google search failed: {e}")
        return []


def scrape_reddit(keyword: str, max_posts: int = 10) -> list:
    """Search Reddit posts using Apify's Reddit Scraper."""
    logger.info(f"Reddit search: {keyword}")
    client = get_client()

    run_input = {
        "searches": [keyword],
        "type": "posts",
        "maxItems": max_posts,
        "sort": "relevance",
    }

    try:
        run = client.actor("trudax/reddit-scraper-lite").call(run_input=run_input)
        items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
        posts = []
        for item in items:
            posts.append({
                "title": item.get("title", ""),
                "body": item.get("body", ""),
                "url": item.get("url", ""),
                "subreddit": item.get("subreddit", ""),
                "score": item.get("score", 0),
                "num_comments": item.get("numComments", 0),
                "author": item.get("author", ""),
            })
        logger.info(f"Found {len(posts)} Reddit posts")
        return posts
    except Exception as e:
        logger.error(f"Reddit scraping failed: {e}")
        return []
