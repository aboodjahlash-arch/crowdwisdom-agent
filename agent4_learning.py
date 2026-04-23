"""
Agent 4: Closed Learning Loop (Hermes-style)
- يتعلم من نتائج كل run
- يحسن الـ prompts والـ keywords بناءً على النتائج
- يحفظ الـ memory ويستخدمها في الـ run الجاي
"""

import json
import logging
import os
from datetime import datetime
from tools.llm_client import call_llm

logger = logging.getLogger(__name__)

MEMORY_FILE = "outputs/agent_memory.json"


# ─── Memory Management ────────────────────────────────────────────────────────

def load_memory() -> dict:
    """Load agent memory from file."""
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                memory = json.load(f)
            logger.info(f"Loaded memory with {len(memory.get('runs', []))} previous runs")
            return memory
        except Exception as e:
            logger.warning(f"Could not load memory: {e}")
    return {
        "runs": [],
        "best_keywords": [],
        "best_subreddits": [],
        "failed_patterns": [],
        "learned_insights": [],
        "total_runs": 0,
    }


def save_memory(memory: dict):
    """Save agent memory to file."""
    os.makedirs("outputs", exist_ok=True)
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, indent=2, ensure_ascii=False)
    logger.info(f"Memory saved. Total runs: {memory.get('total_runs', 0)}")


# ─── Reflection & Learning ────────────────────────────────────────────────────

def reflect_on_run(run_results: dict, memory: dict) -> dict:
    """Use LLM to reflect on the current run and extract learnings."""

    reddit_results = run_results.get("reddit_results", [])
    research_data = run_results.get("research_data", {})

    # Summarize what happened
    reddit_summary = json.dumps([{
        "subreddit": r.get("subreddit"),
        "relevance_score": r.get("relevance_score"),
        "pain_point": r.get("pain_point"),
    } for r in reddit_results], indent=2)

    prev_insights = memory.get("learned_insights", [])
    prev_insights_text = "\n".join(prev_insights[-5:]) if prev_insights else "None yet"

    prompt = f"""
You are an AI agent reflecting on your marketing research run to improve future runs.

CURRENT RUN RESULTS:
- Reddit posts found with high relevance: {len(reddit_results)}
- Top subreddits: {list(set([r.get('subreddit','') for r in reddit_results]))}
- Pain points found: {[r.get('pain_point','') for r in reddit_results[:3]]}

REDDIT DETAILS:
{reddit_summary}

PREVIOUS LEARNINGS:
{prev_insights_text}

Based on this run, provide actionable learnings in JSON:
{{
  "what_worked": ["things that worked well"],
  "what_failed": ["things that didn't work"],
  "better_keywords": ["improved search keywords for next run"],
  "best_subreddits": ["most relevant subreddits found"],
  "insight": "one key strategic insight learned",
  "next_run_focus": "what to focus on next time"
}}

Return ONLY valid JSON.
"""
    try:
        response = call_llm(prompt, system="You are a self-improving AI agent. Return only valid JSON.")
        response = response.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
        reflection = json.loads(response)
        logger.info("Reflection complete")
        return reflection
    except Exception as e:
        logger.warning(f"Reflection failed: {e}")
        return {
            "what_worked": [],
            "what_failed": [],
            "better_keywords": [],
            "best_subreddits": [],
            "insight": "Need more data",
            "next_run_focus": "Try different keywords",
        }


def update_memory(memory: dict, run_results: dict, reflection: dict) -> dict:
    """Update memory with new run data and learnings."""

    run_record = {
        "timestamp": datetime.now().isoformat(),
        "run_number": memory["total_runs"] + 1,
        "reddit_posts_found": len(run_results.get("reddit_results", [])),
        "reflection": reflection,
    }

    memory["runs"].append(run_record)
    memory["total_runs"] += 1

    # Update best keywords (keep top unique ones)
    new_keywords = reflection.get("better_keywords", [])
    existing = set(memory.get("best_keywords", []))
    for kw in new_keywords:
        existing.add(kw)
    memory["best_keywords"] = list(existing)[:20]  # Keep max 20

    # Update best subreddits
    new_subs = reflection.get("best_subreddits", [])
    existing_subs = set(memory.get("best_subreddits", []))
    for sub in new_subs:
        existing_subs.add(sub)
    memory["best_subreddits"] = list(existing_subs)[:15]

    # Store failed patterns
    failed = reflection.get("what_failed", [])
    memory["failed_patterns"].extend(failed)
    memory["failed_patterns"] = memory["failed_patterns"][-20:]  # Keep last 20

    # Add insight
    insight = reflection.get("insight", "")
    if insight and insight not in memory["learned_insights"]:
        memory["learned_insights"].append(f"Run {memory['total_runs']}: {insight}")
    memory["learned_insights"] = memory["learned_insights"][-10:]  # Keep last 10

    return memory


def get_optimized_config(memory: dict) -> dict:
    """Return optimized keywords based on memory learnings."""
    from config import REDDIT_KEYWORDS

    optimized_keywords = memory.get("best_keywords", [])
    if not optimized_keywords:
        optimized_keywords = REDDIT_KEYWORDS

    best_subreddits = memory.get("best_subreddits", [])

    config = {
        "keywords": optimized_keywords[:6],
        "subreddits": best_subreddits[:5],
        "insights": memory.get("learned_insights", []),
        "total_runs": memory.get("total_runs", 0),
    }

    logger.info(f"Optimized config from {config['total_runs']} previous runs")
    return config


def run_learning_loop(run_results: dict):
    """Main function - run the closed learning loop."""
    logger.info("=== Agent 4: Starting Closed Learning Loop ===")

    # Load memory
    memory = load_memory()

    logger.info(f"Previous runs: {memory['total_runs']}")
    if memory["learned_insights"]:
        logger.info(f"Known insights: {memory['learned_insights'][-1]}")

    # Reflect on current run
    logger.info("Reflecting on current run...")
    reflection = reflect_on_run(run_results, memory)

    logger.info(f"Key insight: {reflection.get('insight', 'N/A')}")
    logger.info(f"Better keywords for next run: {reflection.get('better_keywords', [])}")

    # Update memory
    memory = update_memory(memory, run_results, reflection)

    # Save
    save_memory(memory)

    # Get optimized config for next run
    optimized = get_optimized_config(memory)

    logger.info("=== Agent 4: Learning Loop Complete ===")
    logger.info(f"Next run will use {len(optimized['keywords'])} optimized keywords")

    return {
        "reflection": reflection,
        "optimized_config": optimized,
        "memory_summary": {
            "total_runs": memory["total_runs"],
            "best_keywords": memory["best_keywords"][:5],
            "best_subreddits": memory["best_subreddits"][:5],
            "latest_insight": memory["learned_insights"][-1] if memory["learned_insights"] else "None",
        }
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    # Test with dummy data
    dummy_results = {
        "reddit_results": [
            {"subreddit": "r/investing", "relevance_score": 8, "pain_point": "Hard to find good prediction platforms"},
            {"subreddit": "r/stocks", "relevance_score": 7, "pain_point": "Want event-based trading"},
        ],
        "research_data": {}
    }
    result = run_learning_loop(dummy_results)
    print(json.dumps(result, indent=2, ensure_ascii=False))
