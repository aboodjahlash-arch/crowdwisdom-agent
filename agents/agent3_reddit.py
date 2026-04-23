"""
Agent 3: Reddit Pain Finder
- يبحث عن المشاكل اللي يحلها CrowdWisdomTrading على Reddit
- يكتب ردود مقترحة (draft) لإنسان يرسلها يدوياً (مش بوت أوتوماتيك)
- ده أكثر فعالية وآمن من spam bots
"""

import json
import logging
import os
from datetime import datetime
from tools.apify_scraper import scrape_reddit
from tools.llm_client import call_llm
from config import REDDIT_KEYWORDS, TARGET_COMPANY

logger = logging.getLogger(__name__)


def find_pain_posts(keywords: list) -> list:
    """Search Reddit for posts expressing pain points."""
    all_posts = []
    seen_urls = set()

    for keyword in keywords:
        logger.info(f"Searching Reddit for: {keyword}")
        posts = scrape_reddit(keyword, max_posts=8)
        for post in posts:
            url = post.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_posts.append(post)

    logger.info(f"Total unique posts found: {len(all_posts)}")
    return all_posts


def score_and_filter_posts(posts: list) -> list:
    """Use LLM to score posts by relevance to CrowdWisdomTrading's value prop."""
    if not posts:
        return []

    posts_text = ""
    for i, post in enumerate(posts):
        posts_text += f"""
POST {i}:
Title: {post.get('title', '')}
Body: {post.get('body', '')[:300]}
Subreddit: r/{post.get('subreddit', '')}
URL: {post.get('url', '')}
Score: {post.get('score', 0)} upvotes
---"""

    prompt = f"""
You are analyzing Reddit posts to find people who have pain points that {TARGET_COMPANY} solves.

{TARGET_COMPANY} is a prediction markets / crowd wisdom trading platform that helps people:
- Trade on future event outcomes
- Use collective intelligence for better predictions  
- Access prediction markets in a user-friendly way
- Make money from their knowledge and forecasting skills

REDDIT POSTS:
{posts_text}

For each post, rate its relevance (0-10) for whether {TARGET_COMPANY} could help this person.
Look for posts where people:
- Struggle with traditional investing/trading
- Want to bet on events/outcomes
- Discuss prediction markets
- Express frustration with existing platforms
- Ask about forecasting or crowd wisdom

Return JSON array:
[
  {{
    "post_index": 0,
    "relevance_score": 8,
    "pain_point": "short description of their pain",
    "how_product_helps": "how CrowdWisdomTrading solves this"
  }}
]

Return ONLY valid JSON array.
"""
    try:
        response = call_llm(prompt, system="Return only valid JSON array. No extra text.")
        response = response.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
        scores = json.loads(response)

        # Filter high relevance posts
        relevant = [s for s in scores if s.get("relevance_score", 0) >= 6]
        relevant.sort(key=lambda x: x["relevance_score"], reverse=True)

        # Attach original post data
        for item in relevant:
            idx = item.get("post_index", 0)
            if idx < len(posts):
                item["post"] = posts[idx]

        logger.info(f"Found {len(relevant)} highly relevant posts")
        return relevant[:8]  # Top 8

    except Exception as e:
        logger.error(f"Scoring failed: {e}")
        # Return all posts if scoring fails
        return [{"post_index": i, "relevance_score": 5, "post": p} for i, p in enumerate(posts[:8])]


def draft_reddit_reply(post: dict, pain_point: str, how_helps: str) -> dict:
    """Draft a genuine, non-spammy reply for a Reddit post."""

    prompt = f"""
You are a real person who uses {TARGET_COMPANY} (a prediction markets platform) and wants to genuinely help someone on Reddit.

REDDIT POST:
Title: {post.get('title', '')}
Body: {post.get('body', '')[:500]}
Subreddit: r/{post.get('subreddit', '')}

CONTEXT:
- Their pain point: {pain_point}
- How CrowdWisdomTrading helps: {how_helps}

Write a genuine Reddit reply that:
1. ✅ Directly addresses their specific problem first
2. ✅ Sounds like a real person, not marketing
3. ✅ Mentions CrowdWisdomTrading naturally (not spammy)
4. ✅ Adds actual value with information/tips
5. ✅ Is conversational and Reddit-appropriate
6. ❌ NOT salesy or promotional
7. ❌ NOT starts with "As someone who..." cliché
8. ❌ NOT keyword stuffing

Keep it 3-5 sentences. Natural Reddit tone.

Return JSON:
{{
  "reply_text": "the actual reply",
  "tone": "helpful/informative/conversational",
  "mention_style": "direct/indirect/organic"
}}
"""
    try:
        response = call_llm(prompt, system="Return only valid JSON. Write natural Reddit replies.")
        response = response.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
        reply_data = json.loads(response)
        return reply_data
    except Exception as e:
        logger.warning(f"Reply draft failed: {e}")
        return {
            "reply_text": f"This sounds like a use case for prediction markets platforms like {TARGET_COMPANY}. They let you trade on event outcomes using crowd intelligence.",
            "tone": "informative",
            "mention_style": "direct"
        }


def run_reddit_agent() -> list:
    """Main function - find pain posts and draft replies."""
    logger.info("=== Agent 3: Starting Reddit Pain Finder ===")

    # Step 1: Find relevant posts
    posts = find_pain_posts(REDDIT_KEYWORDS)

    if not posts:
        logger.warning("No posts found. Check Apify token and Reddit scraper.")
        return []

    # Step 2: Score and filter
    relevant_posts = score_and_filter_posts(posts)

    if not relevant_posts:
        logger.warning("No relevant posts after filtering.")
        return []

    # Step 3: Draft replies for top 5
    results = []
    for item in relevant_posts[:5]:
        post = item.get("post", {})
        pain = item.get("pain_point", "")
        helps = item.get("how_product_helps", "")

        logger.info(f"Drafting reply for: {post.get('title', '')[:60]}...")
        reply = draft_reddit_reply(post, pain, helps)

        result = {
            "post_title": post.get("title", ""),
            "post_url": post.get("url", ""),
            "subreddit": f"r/{post.get('subreddit', '')}",
            "post_score": post.get("score", 0),
            "pain_point": pain,
            "how_product_helps": helps,
            "relevance_score": item.get("relevance_score", 0),
            "drafted_reply": reply.get("reply_text", ""),
            "tone": reply.get("tone", ""),
            "status": "⚠️ DRAFT - Needs human review before posting",
        }
        results.append(result)

    # Save results
    os.makedirs("outputs", exist_ok=True)
    output_path = f"outputs/reddit_drafts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    logger.info(f"Reddit drafts saved to: {output_path}")
    logger.info(f"=== Agent 3: Done. {len(results)} reply drafts created ===")

    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    results = run_reddit_agent()
    for i, r in enumerate(results, 1):
        print(f"\n{'='*60}")
        print(f"#{i} - {r['subreddit']}")
        print(f"Post: {r['post_title']}")
        print(f"URL: {r['post_url']}")
        print(f"Pain: {r['pain_point']}")
        print(f"Reply: {r['drafted_reply']}")
        print(f"Status: {r['status']}")
