"""
Main Orchestrator - CrowdWisdom Marketing Agent
يشغل الـ 4 agents بالترتيب مع logging كامل
"""

import json
import logging
import os
import sys
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich import print as rprint

# Setup logging
os.makedirs("logs", exist_ok=True)
os.makedirs("outputs", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(f"logs/run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger("main")
console = Console()


def check_env():
    """Validate environment variables before running."""
    from config import OPENROUTER_API_KEY, APIFY_API_TOKEN
    errors = []
    if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "your_openrouter_key_here":
        errors.append("❌ OPENROUTER_API_KEY not set in .env")
    if not APIFY_API_TOKEN or APIFY_API_TOKEN == "your_apify_token_here":
        errors.append("❌ APIFY_API_TOKEN not set in .env")
    if errors:
        for e in errors:
            console.print(e, style="bold red")
        console.print("\n[yellow]Create a .env file with your API keys. See .env.example[/yellow]")
        sys.exit(1)
    console.print("✅ API keys validated", style="green")


def run_all_agents():
    """Run all 4 agents in sequence."""

    console.print(Panel.fit(
        "[bold cyan]CrowdWisdom Marketing Agent[/bold cyan]\n"
        "[dim]Prediction Markets Competitive Intelligence System[/dim]",
        border_style="cyan"
    ))

    # Validate env
    check_env()

    # Check for optimized config from previous runs
    from agents.agent4_learning import load_memory, get_optimized_config
    memory = load_memory()
    optimized_config = get_optimized_config(memory)

    if memory["total_runs"] > 0:
        console.print(f"\n[green]📚 Using learnings from {memory['total_runs']} previous runs[/green]")
        if optimized_config["keywords"]:
            # Update config with learned keywords
            import config
            config.REDDIT_KEYWORDS = optimized_config["keywords"]
            console.print(f"[dim]Optimized keywords: {optimized_config['keywords'][:3]}...[/dim]")

    all_results = {}

    # ─── AGENT 1: Competitor Research ─────────────────────────────────────────
    console.print("\n[bold yellow]🔍 Agent 1: Competitor Research[/bold yellow]")
    try:
        from agents.agent1_research import run_competitor_research
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
            task = progress.add_task("Scraping websites and researching competitors...", total=None)
            research_data = run_competitor_research()

        # Save research data
        with open("outputs/research_data.json", "w", encoding="utf-8") as f:
            json.dump(research_data, f, indent=2, ensure_ascii=False)

        all_results["research_data"] = research_data
        console.print(f"[green]✅ Agent 1 Done - Researched {len(research_data.get('competitors', []))} competitors[/green]")

        # Show quick summary table
        table = Table(title="Competitors Found", show_header=True)
        table.add_column("Company", style="cyan")
        table.add_column("Value Prop")
        table.add_column("Pricing")
        for comp in research_data.get("competitors", []):
            table.add_row(
                comp.get("company_name", "N/A"),
                str(comp.get("unique_value_proposition", "N/A"))[:50],
                comp.get("pricing_model", "N/A")[:30],
            )
        console.print(table)

    except Exception as e:
        logger.error(f"Agent 1 failed: {e}", exc_info=True)
        console.print(f"[red]❌ Agent 1 failed: {e}[/red]")
        research_data = {"target": {}, "competitors": []}
        all_results["research_data"] = research_data

    # ─── AGENT 2: Report Generation ───────────────────────────────────────────
    console.print("\n[bold yellow]📊 Agent 2: Generating Competition Report[/bold yellow]")
    try:
        from agents.agent2_report import run_report_generation
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
            task = progress.add_task("Writing competitive analysis report...", total=None)
            report = run_report_generation(all_results["research_data"])

        all_results["report"] = report
        console.print("[green]✅ Agent 2 Done - Report generated[/green]")
        console.print(f"[dim]Report saved to outputs/[/dim]")

    except Exception as e:
        logger.error(f"Agent 2 failed: {e}", exc_info=True)
        console.print(f"[red]❌ Agent 2 failed: {e}[/red]")
        all_results["report"] = ""

    # ─── AGENT 3: Reddit Pain Finder ──────────────────────────────────────────
    console.print("\n[bold yellow]🤖 Agent 3: Reddit Pain Finder[/bold yellow]")
    console.print("[dim]Finding pain points and drafting reply suggestions...[/dim]")
    try:
        from agents.agent3_reddit import run_reddit_agent
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
            task = progress.add_task("Searching Reddit for pain points...", total=None)
            reddit_results = run_reddit_agent()

        all_results["reddit_results"] = reddit_results
        console.print(f"[green]✅ Agent 3 Done - {len(reddit_results)} reply drafts created[/green]")

        # Show Reddit results
        for i, r in enumerate(reddit_results, 1):
            console.print(f"\n[cyan]Reply Draft #{i}[/cyan]")
            console.print(f"  📍 {r.get('subreddit')} | Score: {r.get('post_score', 0)}")
            console.print(f"  📝 Post: {r.get('post_title', '')[:70]}...")
            console.print(f"  💡 Pain: {r.get('pain_point', '')}")
            console.print(f"  ✍️  Reply: {r.get('drafted_reply', '')[:150]}...")
            console.print(f"  🔗 URL: {r.get('post_url', '')}")
            console.print(f"  ⚠️  {r.get('status', '')}", style="yellow")

    except Exception as e:
        logger.error(f"Agent 3 failed: {e}", exc_info=True)
        console.print(f"[red]❌ Agent 3 failed: {e}[/red]")
        all_results["reddit_results"] = []

    # ─── AGENT 4: Learning Loop ────────────────────────────────────────────────
    console.print("\n[bold yellow]🧠 Agent 4: Closed Learning Loop[/bold yellow]")
    try:
        from agents.agent4_learning import run_learning_loop
        learning_results = run_learning_loop(all_results)
        all_results["learning"] = learning_results

        console.print("[green]✅ Agent 4 Done - Memory updated[/green]")
        mem = learning_results.get("memory_summary", {})
        console.print(f"[dim]Total runs: {mem.get('total_runs')}[/dim]")
        console.print(f"[dim]Latest insight: {mem.get('latest_insight', 'N/A')}[/dim]")
        console.print(f"[dim]Next run keywords: {mem.get('best_keywords', [])[:3]}[/dim]")

    except Exception as e:
        logger.error(f"Agent 4 failed: {e}", exc_info=True)
        console.print(f"[red]❌ Agent 4 failed: {e}[/red]")

    # ─── Final Summary ────────────────────────────────────────────────────────
    console.print("\n" + "="*60)
    console.print(Panel.fit(
        f"[bold green]✅ All Agents Complete![/bold green]\n\n"
        f"📁 Outputs saved to: [cyan]./outputs/[/cyan]\n"
        f"📋 Report: [cyan]outputs/competition_report_*.md[/cyan]\n"
        f"💬 Reddit drafts: [cyan]outputs/reddit_drafts_*.json[/cyan]\n"
        f"🧠 Memory: [cyan]outputs/agent_memory.json[/cyan]\n"
        f"📝 Logs: [cyan]./logs/[/cyan]",
        border_style="green"
    ))

    # Save full run output
    output_path = f"outputs/full_run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    save_data = {
        "timestamp": datetime.now().isoformat(),
        "research_summary": {
            "target": all_results.get("research_data", {}).get("target", {}).get("company_name"),
            "competitors_count": len(all_results.get("research_data", {}).get("competitors", [])),
        },
        "reddit_drafts_count": len(all_results.get("reddit_results", [])),
        "learning_summary": all_results.get("learning", {}).get("memory_summary", {}),
    }
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(save_data, f, indent=2, ensure_ascii=False)

    return all_results


if __name__ == "__main__":
    run_all_agents()
