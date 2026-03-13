"""
render_html.py — Render a self-contained HTML newsletter from content JSON + infographics

Usage:
    python tools/render_html.py \
        --content .tmp/newsletter_2026-03-13.json \
        --infographics-dir .tmp/infographics/ \
        --output .tmp/newsletter_2026-03-13.html

Output:
    Fully self-contained HTML file with all images base64-encoded.
    Subject line options written as HTML comment at top.
    "Suggestions" section rendered with amber background — remove before sending.
"""

import argparse
import base64
import json
import sys
from datetime import datetime
from pathlib import Path

from jinja2 import Environment, BaseLoader
from dotenv import load_dotenv

load_dotenv()


def load_image_as_data_uri(path: Path) -> str | None:
    """Read an image file and return a base64 data URI, or None if missing."""
    if not path.exists():
        return None
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    suffix = path.suffix.lower().lstrip(".")
    mime = "jpeg" if suffix == "jpg" else suffix
    return f"data:image/{mime};base64,{data}"


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="X-UA-Compatible" content="IE=edge">
  <title>{{ newsletter_name }} — {{ date }}</title>
  <!--
  ╔══════════════════════════════════════════════════════════════╗
  ║  SUBJECT LINE OPTIONS (choose one before sending):          ║
  {% for s in subject_lines %}║  {{ loop.index }}. {{ s|truncate(58, True, '')|ljust(58) }} ║
  {% endfor %}║                                                              ║
  ║  PREVIEW TEXT:                                               ║
  ║  {{ preview_text|truncate(58, True, '')|ljust(58) }} ║
  ╚══════════════════════════════════════════════════════════════╝
  -->
  <style>
    /* Reset */
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body { background-color: {{ bg }}; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }

    /* Responsive */
    @media only screen and (max-width: 600px) {
      .email-wrapper { padding: 0 !important; }
      .email-body { padding: 20px 16px !important; }
      .two-col td { display: block !important; width: 100% !important; padding: 0 0 16px 0 !important; }
      .story-img { display: none !important; }
      .hero-img img { height: 160px !important; }
      h1.hook-headline { font-size: 22px !important; }
    }

    /* Dark mode */
    @media (prefers-color-scheme: dark) {
      body { background-color: #111827 !important; }
      .email-container { background-color: #1F2937 !important; }
      .email-body p, .email-body li { color: #D1D5DB !important; }
      .email-body h2, .email-body h3 { color: #F9FAFB !important; }
      .toc-link { color: #93C5FD !important; }
      .source-item { color: #9CA3AF !important; }
      .quick-take-card { background-color: #374151 !important; }
      .suggestions-box { background-color: #451A03 !important; border-color: #92400E !important; }
    }
  </style>
</head>
<body style="margin:0;padding:0;background-color:{{ bg }};">

  <!-- Preheader (hidden, shows in email client preview) -->
  <div style="display:none;max-height:0;overflow:hidden;mso-hide:all;font-size:1px;color:{{ bg }};">
    {{ preview_text }} &nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;
  </div>

  <!-- Outer wrapper -->
  <table class="email-wrapper" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:{{ bg }};padding:24px 16px;">
    <tr>
      <td align="center">

        <!-- Email container -->
        <table class="email-container" width="600" cellpadding="0" cellspacing="0" border="0"
               style="max-width:600px;width:100%;background-color:#FFFFFF;border-radius:8px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,0.08);">

          <!-- Accent bar -->
          <tr>
            <td style="background-color:{{ accent }};height:4px;font-size:0;">&nbsp;</td>
          </tr>

          <!-- Header -->
          <tr>
            <td style="background-color:{{ primary }};padding:28px 40px 24px;">
              <table width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <td>
                    <p style="color:{{ accent }};font-size:11px;font-weight:700;letter-spacing:2px;text-transform:uppercase;margin:0 0 6px;">{{ date }}</p>
                    <h1 style="color:#FFFFFF;font-size:28px;font-weight:800;margin:0;letter-spacing:-0.5px;">{{ newsletter_name }}</h1>
                    <p style="color:rgba(255,255,255,0.6);font-size:13px;margin:6px 0 0;">{{ topic }}</p>
                  </td>
                  <td align="right" style="vertical-align:bottom;">
                    <span style="background-color:rgba(255,255,255,0.15);color:#FFFFFF;font-size:11px;padding:4px 10px;border-radius:20px;white-space:nowrap;">
                      ⏱ {{ read_time }} min read
                    </span>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          {% if hero_img %}
          <!-- Hero image -->
          <tr>
            <td class="hero-img" style="padding:0;">
              <img src="{{ hero_img }}" alt="{{ topic }}" width="600"
                   style="display:block;width:100%;max-width:600px;height:220px;object-fit:cover;">
            </td>
          </tr>
          {% endif %}

          <!-- Body -->
          <tr>
            <td class="email-body" style="padding:32px 40px;">

              <!-- Table of Contents -->
              {% if toc %}
              <table width="100%" cellpadding="0" cellspacing="0" border="0"
                     style="background-color:#F8F9FA;border-left:3px solid {{ accent }};border-radius:0 4px 4px 0;margin-bottom:32px;">
                <tr>
                  <td style="padding:16px 20px;">
                    <p style="font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:#888;margin:0 0 10px;">In This Issue</p>
                    {% for item in toc %}
                    <p style="margin:0 0 4px;">
                      <a href="#{{ item.id }}" class="toc-link"
                         style="color:{{ primary }};text-decoration:none;font-size:13px;font-weight:500;">
                        {{ loop.index }}. {{ item.label }}
                      </a>
                    </p>
                    {% endfor %}
                  </td>
                </tr>
              </table>
              {% endif %}

              <!-- Hook section -->
              {% if hook %}
              <div id="hook" style="margin-bottom:36px;">
                <h2 style="font-size:13px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:{{ accent }};margin:0 0 12px;">
                  {{ hook.headline }}
                </h2>
                <p style="font-size:17px;line-height:1.65;color:{{ text }};font-weight:400;">
                  {{ hook.body }}
                </p>
              </div>
              <hr style="border:none;border-top:1px solid #EEEEEE;margin:0 0 36px;">
              {% endif %}

              <!-- Stories -->
              {% for story in stories %}
              <div id="{{ story.id }}" style="margin-bottom:40px;">
                <h2 style="font-size:20px;font-weight:700;color:{{ primary }};line-height:1.3;margin:0 0 14px;">
                  {{ story.headline }}
                </h2>

                {% if loop.first and story_img %}
                <!-- Story illustration (first story only) -->
                <div class="story-img" style="margin-bottom:16px;">
                  <img src="{{ story_img }}" alt="{{ story.headline }}" width="520"
                       style="display:block;width:100%;max-width:520px;height:240px;object-fit:cover;border-radius:6px;">
                </div>
                {% endif %}

                <p style="font-size:15px;line-height:1.7;color:{{ text }};margin:0 0 16px;">
                  {{ story.body }}
                </p>

                {% if story.key_quote %}
                <!-- Pull quote -->
                <table width="100%" cellpadding="0" cellspacing="0" border="0"
                       style="border-left:4px solid {{ accent }};background-color:#F8F9FA;margin:0 0 16px;border-radius:0 4px 4px 0;">
                  <tr>
                    <td style="padding:14px 20px;">
                      <p style="font-size:16px;font-style:italic;color:{{ primary }};margin:0;line-height:1.5;font-weight:500;">
                        "{{ story.key_quote }}"
                      </p>
                    </td>
                  </tr>
                </table>
                {% endif %}

                {% if loop.first and stats_img %}
                <!-- Stats chart after first story -->
                <img src="{{ stats_img }}" alt="Key Statistics" width="520"
                     style="display:block;width:100%;max-width:520px;margin:8px 0 0;border-radius:6px;">
                {% endif %}

                {% if loop.index == 2 and trend_img %}
                <!-- Trend chart after second story -->
                <img src="{{ trend_img }}" alt="Trend Chart" width="520"
                     style="display:block;width:100%;max-width:520px;margin:8px 0 0;border-radius:6px;">
                {% endif %}
              </div>

              {% if not loop.last %}
              <hr style="border:none;border-top:1px solid #EEEEEE;margin:0 0 40px;">
              {% endif %}
              {% endfor %}

              <!-- Quick Takes -->
              {% if quick_takes %}
              <hr style="border:none;border-top:1px solid #EEEEEE;margin:0 0 32px;">
              <div id="quick-takes" style="margin-bottom:36px;">
                <h2 style="font-size:13px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:{{ accent }};margin:0 0 20px;">
                  Quick Takes
                </h2>
                <table class="two-col" width="100%" cellpadding="0" cellspacing="0" border="0">
                  <tr>
                    {% for qt in quick_takes %}
                    {% if loop.index is odd %}<tr>{% endif %}
                    <td width="50%" style="padding:0 {% if loop.index is odd %}8px 16px 0{% else %}0 16px 8px{% endif %}; vertical-align:top;">
                      <table width="100%" cellpadding="0" cellspacing="0" border="0"
                             class="quick-take-card"
                             style="background-color:#F8F9FA;border-radius:6px;height:100%;">
                        <tr>
                          <td style="padding:16px;">
                            <p style="font-size:13px;font-weight:700;color:{{ primary }};margin:0 0 6px;line-height:1.3;">
                              {{ qt.headline }}
                            </p>
                            <p style="font-size:13px;color:#555;line-height:1.55;margin:0;">
                              {{ qt.body }}
                            </p>
                          </td>
                        </tr>
                      </table>
                    </td>
                    {% if loop.index is even or loop.last %}</tr>{% endif %}
                    {% endfor %}
                  </tr>
                </table>
              </div>
              {% endif %}

              <!-- Why It Matters -->
              {% if why_it_matters %}
              <hr style="border:none;border-top:1px solid #EEEEEE;margin:0 0 32px;">
              <div id="why-it-matters" style="margin-bottom:36px;">
                <h2 style="font-size:13px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:{{ accent }};margin:0 0 12px;">
                  {{ why_it_matters.headline }}
                </h2>
                <p style="font-size:15px;line-height:1.7;color:{{ text }};">
                  {{ why_it_matters.body }}
                </p>
              </div>
              {% endif %}

              <!-- At a Glance (glance image) -->
              {% if glance_img %}
              <hr style="border:none;border-top:1px solid #EEEEEE;margin:0 0 32px;">
              <div style="margin-bottom:36px;">
                <h2 style="font-size:13px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:{{ accent }};margin:0 0 16px;">
                  At a Glance
                </h2>
                <img src="{{ glance_img }}" alt="At a Glance" width="520"
                     style="display:block;width:100%;max-width:520px;border-radius:8px;">
              </div>
              {% endif %}

              <!-- Suggestions (REMOVE BEFORE SENDING) -->
              {% if suggestions %}
              <hr style="border:none;border-top:1px solid #EEEEEE;margin:0 0 32px;">
              <table width="100%" cellpadding="0" cellspacing="0" border="0"
                     class="suggestions-box"
                     style="background-color:#FFFBEB;border:1px solid #FCD34D;border-radius:8px;margin-bottom:36px;">
                <tr>
                  <td style="padding:20px 24px;">
                    <p style="font-size:11px;font-weight:700;letter-spacing:1px;text-transform:uppercase;color:#92400E;margin:0 0 4px;">
                      ✏️ Editorial Suggestions — Remove before sending
                    </p>
                    <p style="font-size:12px;color:#92400E;margin:0 0 14px;">
                      A few ideas to make this newsletter even better:
                    </p>
                    {% for s in suggestions %}
                    <p style="font-size:13px;color:#78350F;margin:0 0 8px;line-height:1.5;">
                      {{ loop.index }}. {{ s }}
                    </p>
                    {% endfor %}
                  </td>
                </tr>
              </table>
              {% endif %}

            </td>
          </tr>

          <!-- Sources footer -->
          {% if sources %}
          <tr>
            <td style="background-color:#F8F9FA;padding:20px 40px;border-top:1px solid #EEEEEE;">
              <p style="font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:#999;margin:0 0 10px;">
                Sources
              </p>
              {% for src in sources %}
              {% if src.url %}
              <p class="source-item" style="font-size:11px;color:#888;margin:0 0 4px;line-height:1.4;">
                <a href="{{ src.url }}" style="color:#888;text-decoration:underline;">
                  {{ src.source or src.url }}{% if src.title %} — {{ src.title[:60] }}{% if src.title|length > 60 %}...{% endif %}{% endif %}
                </a>
              </p>
              {% endif %}
              {% endfor %}
            </td>
          </tr>
          {% endif %}

          <!-- Footer -->
          <tr>
            <td style="background-color:{{ primary }};padding:20px 40px;">
              <table width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <td>
                    <p style="color:rgba(255,255,255,0.5);font-size:11px;margin:0;">
                      {{ newsletter_name }} &bull; {{ date }}
                    </p>
                  </td>
                  <td align="right">
                    <a href="mailto:?subject={{ newsletter_name|urlencode }}&amp;body=Check%20out%20this%20newsletter%20issue"
                       style="color:{{ accent }};font-size:11px;text-decoration:none;font-weight:600;">
                      Share →
                    </a>
                    &nbsp;&nbsp;
                    <a href="#" style="color:rgba(255,255,255,0.4);font-size:11px;text-decoration:none;">
                      Unsubscribe
                    </a>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Bottom accent bar -->
          <tr>
            <td style="background-color:{{ accent }};height:4px;font-size:0;">&nbsp;</td>
          </tr>

        </table>
      </td>
    </tr>
  </table>

</body>
</html>"""


def main():
    parser = argparse.ArgumentParser(description="Render newsletter HTML from content JSON")
    parser.add_argument("--content", required=True, help="Path to newsletter JSON file")
    parser.add_argument("--infographics-dir", required=True, help="Directory containing infographic PNGs")
    parser.add_argument("--output", required=True, help="Output HTML file path")
    args = parser.parse_args()

    content_path = Path(args.content)
    if not content_path.exists():
        print(f"ERROR: Content file not found: {args.content}", file=sys.stderr)
        sys.exit(1)

    content = json.loads(content_path.read_text(encoding="utf-8"))
    infographics_dir = Path(args.infographics_dir)
    output_path = Path(args.output)

    meta = content.get("meta", {})
    theme = meta.get("color_theme", {})
    date_str = datetime.now().strftime("%B %d, %Y")

    # Determine date suffix for infographic filenames
    # Try to find any stats_*.png in the infographics dir
    date_tag = datetime.now().strftime("%Y-%m-%d")
    img_suffixes = list(infographics_dir.glob("stats_*.png"))
    if img_suffixes:
        date_tag = img_suffixes[0].stem.replace("stats_", "")

    # Load images as base64 data URIs
    def img(name: str) -> str | None:
        p = infographics_dir / f"{name}_{date_tag}.png"
        uri = load_image_as_data_uri(p)
        if uri is None:
            print(f"  Note: {p.name} not found — section will be omitted")
        return uri

    stats_img  = img("stats")
    trend_img  = img("trend")
    hero_img   = img("hero")
    story_img  = img("story")
    glance_img = img("glance")

    # Prepare template data
    sections = content.get("sections", {})
    hook = sections.get("hook")
    stories = sections.get("stories", [])
    quick_takes = sections.get("quick_takes", [])
    why_it_matters = sections.get("why_it_matters")

    # Ensure even number of quick takes for 2-col layout
    if len(quick_takes) % 2 != 0:
        quick_takes = quick_takes  # Jinja handles odd counts gracefully

    env = Environment(loader=BaseLoader())
    env.filters["urlencode"] = lambda s: s.replace(" ", "%20").replace("&", "%26")
    env.filters["ljust"] = lambda s, w: s.ljust(w)
    template = env.from_string(TEMPLATE)

    html = template.render(
        newsletter_name=meta.get("newsletter_name", "Newsletter"),
        date=date_str,
        topic=meta.get("topic", ""),
        read_time=meta.get("estimated_read_time_minutes", 5),
        primary=theme.get("primary", "#1A1A2E"),
        accent=theme.get("accent", "#E94560"),
        bg=theme.get("background", "#F0F0F0"),
        text=theme.get("text", "#2D3436"),
        subject_lines=content.get("subject_lines", []),
        preview_text=content.get("preview_text", ""),
        toc=content.get("table_of_contents", []),
        hook=hook,
        stories=stories,
        quick_takes=quick_takes,
        why_it_matters=why_it_matters,
        suggestions=content.get("suggestions_for_user", []),
        sources=[s for s in content.get("sources", []) if s.get("url")],
        stats_img=stats_img,
        trend_img=trend_img,
        hero_img=hero_img,
        story_img=story_img,
        glance_img=glance_img,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")

    size_kb = output_path.stat().st_size // 1024
    print(f"Newsletter rendered: {output_path}")
    print(f"File size: {size_kb} KB")
    print(f"\nOpen in browser to preview:")
    print(f"  {output_path.resolve()}")


if __name__ == "__main__":
    main()
