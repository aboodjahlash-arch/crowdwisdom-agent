# CrowdWisdom Marketing Agent 🤖

A multi-agent system for competitive intelligence and Reddit marketing research for [CrowdWisdomTrading](https://www.crowdwisdomtrading.com/).

## Architecture

```
crowdwisdom-agent/
├── agents/
│   ├── agent1_research.py    # Competitor research via Apify scraping
│   ├── agent2_report.py      # Competition report generation
│   ├── agent3_reddit.py      # Reddit pain finder + reply drafter
│   └── agent4_learning.py    # Closed learning loop / memory
├── tools/
│   ├── apify_scraper.py      # Apify web scraping & Reddit search
│   └── llm_client.py         # OpenRouter LLM calls
├── outputs/                  # Generated reports, drafts, memory
├── logs/                     # Run logs
├── main.py                   # Orchestrator - runs all 4 agents
├── config.py                 # Config & constants
├── requirements.txt
└── .env                      # Your API keys (create from .env.example)
```

## Agents

### Agent 1: Competitor Research
- Scrapes CrowdWisdomTrading website using Apify
- Searches Google for competitor info (Kalshi, Polymarket, PredictIt, etc.)
- Uses LLM to extract structured competitive data

### Agent 2: Competition Report
- Takes Agent 1 results as input
- Generates full markdown report with:
  - Executive summary
  - Feature comparison table
  - SWOT analysis
  - Strategic recommendations

### Agent 3: Reddit Pain Finder
- Searches Reddit for posts expressing pain points the product solves
- Scores posts by relevance using LLM
- **Drafts** 3-5 genuine, non-spammy reply suggestions for human review
- ⚠️ Replies are **drafts only** — a human posts them manually to avoid spam detection

### Agent 4: Closed Learning Loop
- Reflects on each run using LLM
- Extracts: what worked, what failed, better keywords, best subreddits
- Saves memory to `outputs/agent_memory.json`
- Next run automatically uses optimized keywords from previous runs

## Setup

### 1. Clone and install
```bash
git clone <your-repo-url>
cd crowdwisdom-agent
pip install -r requirements.txt
```

### 2. Configure API keys
```bash
cp .env.example .env
```

Edit `.env`:
```
OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxx
APIFY_API_TOKEN=apify_api_xxxxxxxxxx
```

**Get your keys:**
- OpenRouter: https://openrouter.ai/keys (free models available)
- Apify: https://console.apify.com/account/integrations (free tier available)

### 3. Run
```bash
python main.py
```

## Output Files

| File | Description |
|------|-------------|
| `outputs/research_data.json` | Raw competitor research data |
| `outputs/competition_report_*.md` | Full competition analysis report |
| `outputs/reddit_drafts_*.json` | Reddit reply drafts (for human review) |
| `outputs/agent_memory.json` | Agent learning memory (persists across runs) |
| `outputs/full_run_*.json` | Summary of each complete run |
| `logs/run_*.log` | Detailed run logs |

## Reddit Reply Policy

Agent 3 produces **draft replies only**. A human reviews and manually posts them. This approach:
- ✅ Complies with Reddit's Terms of Service
- ✅ Avoids spam detection (no bot patterns)
- ✅ Allows quality control before posting
- ✅ More effective — human-posted replies get better reception

## LLM Model

Using `meta-llama/llama-3.3-8b-instruct:free` via OpenRouter (free tier).
Change in `config.py` if you want a different model.

## Run Multiple Times

The learning loop improves with each run:
- Run 1: Uses default keywords
- Run 2+: Uses optimized keywords learned from previous runs
- Memory accumulates insights about which subreddits/angles work best

## Tech Stack

- **Language:** Python 3.9+
- **LLM:** OpenRouter (Llama 3.3 8B free)
- **Scraping:** Apify (Website Crawler + Google Search + Reddit Scraper)
- **Rich:** Terminal UI with tables and progress indicators
- **python-dotenv:** Environment management
