"""
generate_content.py — Newsletter content generation using Claude

Usage:
    python tools/generate_content.py \
        --research .tmp/research_2026-03-13.json \
        --topic "AI regulation 2025" \
        --newsletter-name "The Signal" \
        --audience "tech-savvy professionals" \
        --persona "Authoritative but conversational. No hype. Data-driven."

Output:
    .tmp/newsletter_YYYY-MM-DD.json
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()

OUTPUT_DIR = Path(".tmp")
MODEL = "claude-sonnet-4-6"


def load_research(research_path: str) -> dict:
    path = Path(research_path)
    if not path.exists():
        print(f"ERROR: Research file not found: {research_path}", file=sys.stderr)
        sys.exit(1)
    return json.loads(path.read_text(encoding="utf-8"))


def get_client() -> anthropic.Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY not found in .env", file=sys.stderr)
        sys.exit(1)
    return anthropic.Anthropic(api_key=api_key)


def call_claude(client: anthropic.Anthropic, system: str, user: str, attempt: int = 1) -> str:
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=8000,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return response.content[0].text
    except anthropic.RateLimitError:
        if attempt == 1:
            print("Rate limited by Anthropic API. Waiting 60 seconds...", file=sys.stderr)
            time.sleep(60)
            return call_claude(client, system, user, attempt=2)
        else:
            print("ERROR: Still rate limited after retry. Stopping.", file=sys.stderr)
            sys.exit(1)
    except anthropic.APIError as e:
        print(f"ERROR: Anthropic API error: {e}", file=sys.stderr)
        sys.exit(1)


def pass1_generate_prose(client: anthropic.Anthropic, research: dict, topic: str, newsletter_name: str, audience: str, persona: str) -> str:
    """Pass 1: Generate full newsletter prose from research."""

    research_text = research["results"][0]["snippet"] if research["results"] else ""
    sources_text = "\n".join(
        f"- {r['source']}: {r['snippet'][:200]}" if r.get("snippet") else f"- {r['url']}"
        for r in research["results"][1:16]
        if r.get("url") or r.get("snippet")
    )

    system = f"""You are writing {newsletter_name}, a newsletter for {audience}.

Your writing style: {persona}

Your newsletter has a consistent structure:
1. Hook / This Week in Brief — a punchy 2-3 sentence opening that captures the essence
2. 3-5 Main Stories — each with a bold headline, 150-250 word body, and a key pullquote
3. Quick Takes — 3-5 short bullets (2-3 sentences each) on secondary developments
4. Why It Matters — a 100-150 word closing section on the bigger picture

Rules:
- Never exceed 2,500 words total
- No filler phrases ("In conclusion", "It's worth noting", "At the end of the day")
- Every claim should be traceable to the research provided
- Write with authority and specificity — use numbers, names, dates
- The tone should feel like a smart colleague briefing you, not a press release"""

    user = f"""Write a complete newsletter issue on this topic: {topic}

Here is the research:

=== MAIN RESEARCH ===
{research_text}

=== ADDITIONAL SOURCES ===
{sources_text}

Write the full newsletter now. Include all four sections: Hook, Main Stories (3-5), Quick Takes, Why It Matters.
For each main story, include a key pullquote that could be highlighted in the design."""

    print("Pass 1: Generating newsletter prose...")
    return call_claude(client, system, user)


def pass2_extract_structure(client: anthropic.Anthropic, prose: str, topic: str, newsletter_name: str, research: dict) -> dict:
    """Pass 2: Extract structured JSON from the prose for rendering and infographics."""

    sources = [
        {"title": r.get("title", ""), "url": r.get("url", ""), "source": r.get("source", ""), "date": r.get("published_date", "")}
        for r in research["results"]
        if r.get("url") and r.get("source") != "Perplexity Sonar"
    ]

    system = """You are a data extraction assistant. Extract structured information from newsletter content.
You MUST respond with valid JSON only — no markdown, no explanation, just the JSON object."""

    user = f"""Extract structured data from this newsletter content. Return ONLY a valid JSON object.

Newsletter topic: {topic}
Newsletter name: {newsletter_name}

NEWSLETTER CONTENT:
{prose}

Return this exact JSON structure (fill in all fields):
{{
  "subject_lines": [
    "Subject line option 1 (intriguing, under 50 chars)",
    "Subject line option 2 (data-driven angle)",
    "Subject line option 3 (conversational/question format)"
  ],
  "preview_text": "One sentence shown in email preview pane (under 90 chars)",
  "color_theme": {{
    "primary": "#hexcode (dark, rich color matching topic — tech=navy, health=forest green, finance=dark gold, general=slate)",
    "accent": "#hexcode (vibrant contrast color for highlights and buttons)",
    "background": "#hexcode (near-white or very light tint)",
    "text": "#hexcode (dark gray for body text, not pure black)"
  }},
  "table_of_contents": [
    {{"id": "hook", "label": "This Week in Brief"}},
    {{"id": "story-1", "label": "EXACT story 1 headline from content"}},
    {{"id": "story-2", "label": "EXACT story 2 headline from content"}},
    {{"id": "story-3", "label": "EXACT story 3 headline from content"}},
    {{"id": "quick-takes", "label": "Quick Takes"}},
    {{"id": "why-it-matters", "label": "Why It Matters"}}
  ],
  "sections": {{
    "hook": {{
      "headline": "This Week in Brief",
      "body": "EXACT hook text from content"
    }},
    "stories": [
      {{
        "id": "story-1",
        "headline": "EXACT story 1 headline",
        "body": "EXACT story 1 body text",
        "key_quote": "EXACT pullquote from story 1",
        "source_urls": []
      }},
      {{
        "id": "story-2",
        "headline": "EXACT story 2 headline",
        "body": "EXACT story 2 body text",
        "key_quote": "EXACT pullquote from story 2",
        "source_urls": []
      }},
      {{
        "id": "story-3",
        "headline": "EXACT story 3 headline",
        "body": "EXACT story 3 body text",
        "key_quote": "EXACT pullquote from story 3",
        "source_urls": []
      }}
    ],
    "quick_takes": [
      {{"headline": "Quick take headline", "body": "Quick take body", "source_url": ""}},
      {{"headline": "Quick take headline", "body": "Quick take body", "source_url": ""}},
      {{"headline": "Quick take headline", "body": "Quick take body", "source_url": ""}}
    ],
    "why_it_matters": {{
      "headline": "Why It Matters",
      "body": "EXACT why-it-matters text from content"
    }}
  }},
  "infographic_data": {{
    "key_stats": [
      {{"label": "Stat label", "value": "number or short value", "unit": "optional unit"}},
      {{"label": "Stat label", "value": "number or short value", "unit": "optional unit"}},
      {{"label": "Stat label", "value": "number or short value", "unit": "optional unit"}},
      {{"label": "Stat label", "value": "number or short value", "unit": "optional unit"}}
    ],
    "trend_points": [
      {{"label": "period label", "value": numeric_value}},
      {{"label": "period label", "value": numeric_value}},
      {{"label": "period label", "value": numeric_value}},
      {{"label": "period label", "value": numeric_value}},
      {{"label": "period label", "value": numeric_value}}
    ],
    "trend_title": "What the trend chart measures (with units)",
    "glance_bullets": [
      "Concise bullet point 1 with a fact or stat",
      "Concise bullet point 2 with a fact or stat",
      "Concise bullet point 3 with a fact or stat",
      "Concise bullet point 4 with a fact or stat"
    ]
  }},
  "suggestions_for_user": [
    "Non-obvious editorial improvement suggestion 1",
    "Non-obvious editorial improvement suggestion 2",
    "Non-obvious editorial improvement suggestion 3",
    "Non-obvious editorial improvement suggestion 4"
  ]
}}

IMPORTANT for infographic_data:
- key_stats: Extract 3-5 specific numbers/statistics from the content (market sizes, percentages, counts, dates)
- trend_points: If there's any time-series data (quarterly figures, year-over-year growth, adoption rates), extract it. If not, create plausible illustrative trend points based on the narrative (label them with periods like "2021", "2022", etc.)
- glance_bullets: 4 punchy single-line facts that capture the essence of the newsletter

For suggestions_for_user: Think like a newsletter growth strategist. Suggest things the newsletter creator hasn't done yet — recurring sections, engagement mechanics, structural improvements, audience expansion ideas."""

    print("Pass 2: Extracting structured data...")
    raw = call_claude(client, system, user)

    # Try to parse JSON, retry once if malformed
    try:
        return json.loads(raw.strip())
    except json.JSONDecodeError:
        # Try to extract JSON from response if wrapped in markdown
        import re
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        print("ERROR: Could not parse structured JSON from Claude response on first attempt. Retrying...", file=sys.stderr)

        # Retry with stricter prompt
        retry_user = f"The previous response was not valid JSON. Return ONLY the raw JSON object with no markdown fences, no explanations. Just the JSON.\n\n{user}"
        raw2 = call_claude(client, system, retry_user)
        try:
            return json.loads(raw2.strip())
        except json.JSONDecodeError:
            print(f"ERROR: Failed to get valid JSON after retry.\nRaw output:\n{raw2}", file=sys.stderr)
            sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Generate newsletter content using Claude")
    parser.add_argument("--research", required=True, help="Path to research JSON file")
    parser.add_argument("--topic", required=True, help="Newsletter topic")
    parser.add_argument("--newsletter-name", required=True, help="Newsletter name/brand")
    parser.add_argument("--audience", default="general professional audience", help="Target audience")
    parser.add_argument("--persona", default="Clear, direct, and insightful. No jargon.", help="Writing voice/tone")
    args = parser.parse_args()

    research = load_research(args.research)
    client = get_client()

    # Pass 1: Generate prose
    prose = pass1_generate_prose(
        client, research, args.topic, args.newsletter_name, args.audience, args.persona
    )

    # Pass 2: Extract structure
    structured = pass2_extract_structure(client, prose, args.topic, args.newsletter_name, research)

    # Count words and calculate read time
    word_count = len(prose.split())
    read_time = max(1, round(word_count / 238))

    # Build final output
    sources = [
        {"title": r.get("title", ""), "url": r.get("url", ""), "source": r.get("source", ""), "date": r.get("published_date", "")}
        for r in research["results"]
        if r.get("url") and r.get("source") != "Perplexity Sonar"
    ]

    output = {
        "meta": {
            "topic": args.topic,
            "newsletter_name": args.newsletter_name,
            "audience": args.audience,
            "persona": args.persona,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "estimated_read_time_minutes": read_time,
            "word_count": word_count,
            "color_theme": structured.get("color_theme", {
                "primary": "#1A1A2E",
                "accent": "#E94560",
                "background": "#F8F9FA",
                "text": "#2D3436",
            }),
        },
        "subject_lines": structured.get("subject_lines", []),
        "preview_text": structured.get("preview_text", ""),
        "table_of_contents": structured.get("table_of_contents", []),
        "sections": structured.get("sections", {}),
        "infographic_data": structured.get("infographic_data", {}),
        "sources": sources,
        "suggestions_for_user": structured.get("suggestions_for_user", []),
        "_prose": prose,  # Store raw prose for debugging
    }

    OUTPUT_DIR.mkdir(exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    output_path = OUTPUT_DIR / f"newsletter_{date_str}.json"

    output_path.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nNewsletter content saved to: {output_path}")
    print(f"Word count: {word_count} (~{read_time} min read)")
    print("\nSubject line options:")
    for i, s in enumerate(output["subject_lines"], 1):
        print(f"  {i}. {s}")
    print(f"\nPreview text: {output['preview_text']}")

    if word_count < 600:
        print("\nWARNING: Newsletter is shorter than ideal (<600 words). Consider a more specific topic.", file=sys.stderr)


if __name__ == "__main__":
    main()
