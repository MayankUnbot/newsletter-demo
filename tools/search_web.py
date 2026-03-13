"""
search_web.py — Research tool using Perplexity Sonar API

Usage:
    python tools/search_web.py --query "AI regulation 2025" --max-results 15

Output:
    .tmp/research_YYYY-MM-DD.json
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

PERPLEXITY_API_URL = "https://api.perplexity.ai/chat/completions"
OUTPUT_DIR = Path(".tmp")


def search_perplexity(query: str, max_results: int) -> dict:
    api_key = os.getenv("PERPLEXITY_API_KEY")
    if not api_key:
        print("ERROR: PERPLEXITY_API_KEY not found in .env", file=sys.stderr)
        sys.exit(1)

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": "sonar-pro",
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a research assistant. Given a topic query, find the most relevant, "
                    "recent, and authoritative information. Focus on facts, data, and developments "
                    f"from the last 6 months. Return exactly {max_results} distinct findings."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Research this topic thoroughly: {query}\n\n"
                    "For each finding, provide: a clear title, the key information as a detailed snippet, "
                    "and note any specific statistics, dates, or quotes. Cover different angles of the topic."
                ),
            },
        ],
        "max_tokens": 4000,
        "return_citations": True,
        "search_recency_filter": "month",
    }

    try:
        response = requests.post(PERPLEXITY_API_URL, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.Timeout:
        print("ERROR: Perplexity API request timed out", file=sys.stderr)
        sys.exit(1)
    except requests.exceptions.HTTPError as e:
        print(f"ERROR: Perplexity API returned {response.status_code}: {response.text}", file=sys.stderr)
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"ERROR: Network error: {e}", file=sys.stderr)
        sys.exit(1)


def parse_response(raw: dict, query: str) -> list[dict]:
    """Extract structured results from Perplexity response."""
    results = []
    citations = raw.get("citations", [])
    content = raw.get("choices", [{}])[0].get("message", {}).get("content", "")

    # Each citation becomes a result entry, enriched with relevant content snippets
    for i, url in enumerate(citations):
        # Extract domain as source name
        try:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc.replace("www.", "")
        except Exception:
            domain = url

        results.append({
            "title": f"Source {i + 1}: {domain}",
            "url": url,
            "source": domain,
            "published_date": None,
            "snippet": "",
        })

    # If we have the synthesized content, add it as the primary result
    if content:
        results.insert(0, {
            "title": f"Research synthesis: {query}",
            "url": "",
            "source": "Perplexity Sonar",
            "published_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "snippet": content,
        })

    return results


def main():
    parser = argparse.ArgumentParser(description="Research a topic using Perplexity Sonar API")
    parser.add_argument("--query", required=True, help="Search query / topic")
    parser.add_argument("--max-results", type=int, default=15, help="Max results to return (default: 15)")
    args = parser.parse_args()

    query = args.query.strip()
    max_results = args.max_results

    print(f"Searching Perplexity for: {query!r}")

    # First attempt
    raw = search_perplexity(query, max_results)

    results = parse_response(raw, query)

    # Warn on low result count
    if len(results) < 3:
        print(
            f"ERROR: Only {len(results)} results returned. "
            "Try a more specific query.",
            file=sys.stderr,
        )
        sys.exit(1)
    elif len(results) < 8:
        print(
            f"WARNING: Only {len(results)} results returned. "
            "Newsletter may be thinner than ideal. Consider a more specific query.",
            file=sys.stderr,
        )

    # Build output
    OUTPUT_DIR.mkdir(exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    output_path = OUTPUT_DIR / f"research_{date_str}.json"

    output = {
        "query": query,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "result_count": len(results),
        "results": results,
        "search_metadata": {
            "api_used": "perplexity-sonar-pro",
            "model": raw.get("model", "sonar-pro"),
        },
    }

    output_path.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Research saved to: {output_path}")
    print(f"Results: {len(results)} items")


if __name__ == "__main__":
    main()
