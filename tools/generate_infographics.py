"""
generate_infographics.py — Generate charts (matplotlib) and AI images (Nano Banana 2 / Gemini)

Usage:
    python tools/generate_infographics.py \
        --content .tmp/newsletter_2026-03-13.json \
        --output-dir .tmp/infographics/

Output (all PNG):
    stats_YYYY-MM-DD.png    — Key stats horizontal bar chart
    trend_YYYY-MM-DD.png    — Trend line chart with area fill
    hero_YYYY-MM-DD.png     — AI-generated hero header image
    story_YYYY-MM-DD.png    — AI-generated lead story illustration
    glance_YYYY-MM-DD.png   — AI-generated at-a-glance summary card
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend (no GUI required)
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.ticker import MaxNLocator
from dotenv import load_dotenv

load_dotenv()


# ─── Matplotlib charts ────────────────────────────────────────────────────────

def make_stats_chart(key_stats: list, accent_color: str, primary_color: str, output_path: Path, date_str: str) -> bool:
    """Horizontal bar chart of key statistics."""
    if not key_stats:
        print("  Skipping stats chart: no key_stats data")
        return False

    try:
        labels = [f"{s['label']}\n{s.get('unit', '')}" for s in key_stats]
        values_raw = [str(s.get("value", "0")) for s in key_stats]

        # Try to convert values to float for bar chart; fallback to index if non-numeric
        numeric_values = []
        display_labels = []
        for i, (label, val) in enumerate(zip(labels, values_raw)):
            cleaned = val.replace(",", "").replace("$", "").replace("€", "").replace("%", "").replace("+", "").strip()
            try:
                numeric_values.append(float(cleaned))
            except ValueError:
                numeric_values.append(float(i + 1))
            display_labels.append(label)

        fig, ax = plt.subplots(figsize=(8, max(3, len(key_stats) * 0.9)))
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#F8F9FA")

        bars = ax.barh(display_labels, numeric_values, color=accent_color, height=0.6, edgecolor="none")

        # Value labels on bars
        for bar, stat in zip(bars, key_stats):
            ax.text(
                bar.get_width() + max(numeric_values) * 0.02,
                bar.get_y() + bar.get_height() / 2,
                str(stat.get("value", "")),
                va="center", ha="left",
                fontsize=11, fontweight="bold",
                color=primary_color,
            )

        ax.set_xlabel("", fontsize=10)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_visible(False)
        ax.tick_params(left=False)
        ax.set_xlim(0, max(numeric_values) * 1.3)
        ax.tick_params(axis="y", labelsize=10)
        ax.xaxis.set_visible(False)

        fig.tight_layout(pad=1.5)
        fig.savefig(str(output_path), dpi=192, bbox_inches="tight", facecolor=fig.get_facecolor())
        plt.close(fig)
        print(f"  Saved stats chart: {output_path.name}")
        return True
    except Exception as e:
        print(f"  WARNING: Failed to create stats chart: {e}", file=sys.stderr)
        return False


def make_trend_chart(trend_points: list, trend_title: str, accent_color: str, primary_color: str, output_path: Path) -> bool:
    """Line chart with area fill for trend data."""
    if not trend_points or len(trend_points) < 2:
        print("  Skipping trend chart: insufficient trend data (need at least 2 points)")
        return False

    try:
        labels = [str(p.get("label", i)) for i, p in enumerate(trend_points)]
        values = [float(p.get("value", 0)) for p in trend_points]

        fig, ax = plt.subplots(figsize=(8, 4))
        fig.patch.set_facecolor("#FFFFFF")
        ax.set_facecolor("#F8F9FA")

        x = range(len(labels))
        ax.plot(x, values, color=accent_color, linewidth=2.5, marker="o", markersize=6, zorder=3)
        ax.fill_between(x, values, alpha=0.15, color=accent_color)

        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=9, rotation=20 if len(labels) > 5 else 0)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
        ax.tick_params(axis="y", labelsize=9)

        ax.set_title(trend_title, fontsize=11, fontweight="bold", color=primary_color, pad=10)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#DDDDDD")
        ax.spines["bottom"].set_color("#DDDDDD")
        ax.grid(axis="y", color="#EEEEEE", linewidth=0.8, zorder=0)

        fig.tight_layout(pad=1.5)
        fig.savefig(str(output_path), dpi=192, bbox_inches="tight", facecolor=fig.get_facecolor())
        plt.close(fig)
        print(f"  Saved trend chart: {output_path.name}")
        return True
    except Exception as e:
        print(f"  WARNING: Failed to create trend chart: {e}", file=sys.stderr)
        return False


# ─── Nano Banana 2 (Google Imagen via Gemini API) ─────────────────────────────

def generate_image_nano_banana(prompt: str, output_path: Path, label: str) -> bool:
    """Generate an image using Google Nano Banana 2 (Imagen 3 via google-genai SDK)."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print(f"  WARNING: GEMINI_API_KEY not set — skipping {label} image", file=sys.stderr)
        return False

    try:
        from google import genai
        from google.genai import types as genai_types

        client = genai.Client(api_key=api_key)
        # Use Gemini 3.1 Flash Image (Nano Banana 2) via generateContent
        response = client.models.generate_content(
            model="gemini-3.1-flash-image-preview",
            contents=prompt,
            config=genai_types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
            ),
        )

        # Extract image bytes from response parts
        image_bytes = None
        for part in response.candidates[0].content.parts:
            if part.inline_data and part.inline_data.mime_type.startswith("image/"):
                image_bytes = part.inline_data.data
                break

        if image_bytes:
            output_path.write_bytes(image_bytes)
            print(f"  Saved {label} image: {output_path.name}")
            return True
        else:
            print(f"  WARNING: Nano Banana 2 returned no image for {label}", file=sys.stderr)
            return False

    except ImportError:
        print("  WARNING: google-genai not installed. Run: pip install google-genai", file=sys.stderr)
        return False
    except Exception as e:
        print(f"  WARNING: Nano Banana 2 failed for {label}: {e}", file=sys.stderr)
        return False


def build_hero_prompt(topic: str, newsletter_name: str, primary_color: str, accent_color: str) -> str:
    return (
        f"A cinematic, editorial-style wide-format header image for a newsletter called '{newsletter_name}' "
        f"about: {topic}. "
        "Photorealistic or high-quality digital illustration style. "
        "Dramatic lighting, modern and professional aesthetic. "
        "No text, no words, no letters in the image. "
        "Wide aspect ratio, suitable as an email newsletter banner. "
        "High contrast, visually striking, appropriate for a professional publication."
    )


def build_story_prompt(story_headline: str, topic: str) -> str:
    return (
        f"An editorial illustration for a news story headline: '{story_headline}'. "
        f"Context: newsletter about {topic}. "
        "Clean, modern illustration style — think The Atlantic or Wired magazine. "
        "Abstract or conceptual visual metaphor for the story theme. "
        "No text or words in the image. Professional, sophisticated composition."
    )


def build_glance_prompt(glance_bullets: list, topic: str, primary_color: str) -> str:
    bullets_text = " | ".join(glance_bullets[:4])
    return (
        f"A visually striking infographic summary card for a newsletter about {topic}. "
        f"Key facts: {bullets_text}. "
        "Modern data visualization aesthetic — clean geometric shapes, bold typography feel, "
        "professional color palette. Abstract representation of the information. "
        "No actual readable text in the image. Square or near-square format. "
        "Corporate/editorial design style."
    )


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Generate infographics and AI images for newsletter")
    parser.add_argument("--content", required=True, help="Path to newsletter JSON file")
    parser.add_argument("--output-dir", required=True, help="Directory to save images")
    args = parser.parse_args()

    content_path = Path(args.content)
    if not content_path.exists():
        print(f"ERROR: Content file not found: {args.content}", file=sys.stderr)
        sys.exit(1)

    content = json.loads(content_path.read_text(encoding="utf-8"))
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    date_str = datetime.now().strftime("%Y-%m-%d")
    meta = content.get("meta", {})
    theme = meta.get("color_theme", {})
    primary = theme.get("primary", "#1A1A2E")
    accent = theme.get("accent", "#E94560")
    topic = meta.get("topic", "")
    newsletter_name = meta.get("newsletter_name", "Newsletter")
    infographic_data = content.get("infographic_data", {})

    results = {}

    print("Generating matplotlib charts...")

    # Stats chart
    stats_path = output_dir / f"stats_{date_str}.png"
    results["stats"] = make_stats_chart(
        infographic_data.get("key_stats", []),
        accent, primary, stats_path, date_str,
    )

    # Trend chart
    trend_path = output_dir / f"trend_{date_str}.png"
    results["trend"] = make_trend_chart(
        infographic_data.get("trend_points", []),
        infographic_data.get("trend_title", "Trend over time"),
        accent, primary, trend_path,
    )

    print("\nGenerating Nano Banana 2 AI images...")

    # Hero image
    hero_path = output_dir / f"hero_{date_str}.png"
    results["hero"] = generate_image_nano_banana(
        build_hero_prompt(topic, newsletter_name, primary, accent),
        hero_path,
        "hero",
    )

    # Story illustration
    stories = content.get("sections", {}).get("stories", [])
    story_headline = stories[0]["headline"] if stories else topic
    story_path = output_dir / f"story_{date_str}.png"
    results["story"] = generate_image_nano_banana(
        build_story_prompt(story_headline, topic),
        story_path,
        "story",
    )

    # At-a-glance card
    glance_bullets = infographic_data.get("glance_bullets", [])
    glance_path = output_dir / f"glance_{date_str}.png"
    results["glance"] = generate_image_nano_banana(
        build_glance_prompt(glance_bullets, topic, primary),
        glance_path,
        "glance",
    )

    # Summary
    succeeded = sum(1 for v in results.values() if v)
    print(f"\nInfographics complete: {succeeded}/5 generated successfully")
    for name, ok in results.items():
        status = "OK" if ok else "SKIPPED"
        print(f"  [{status}] {name}")


if __name__ == "__main__":
    main()
