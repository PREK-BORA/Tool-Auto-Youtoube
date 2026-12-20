"""BBK Studio brand identity CSS, typography, strict CSP, and overlay chrome."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.core.security import build_stage_csp_meta, sanitize_html_text


def render_brand_head_block(brand: dict[str, Any]) -> str:
    """Return strict CSP meta tag and BBK Studio @font-face / base styling."""
    colors = brand["colors"]
    typo = brand["typography"]
    reg_uri = Path(typo["khmer_font_regular"]).as_uri()
    bold_uri = Path(typo["khmer_font_bold"]).as_uri()
    csp_meta = build_stage_csp_meta()

    return f"""
  {csp_meta}
  <style>
    @font-face {{
      font-family: "Noto Sans Khmer";
      src: local("Noto Sans Khmer Regular"), local("Noto Sans Khmer"),
           url("{reg_uri}") format("truetype");
      font-weight: 400;
      font-style: normal;
    }}
    @font-face {{
      font-family: "Noto Sans Khmer";
      src: local("Noto Sans Khmer Bold"), local("Noto Sans Khmer"),
           url("{bold_uri}") format("truetype");
      font-weight: 700;
      font-style: normal;
    }}

    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 1920px;
      height: 1080px;
      overflow: hidden;
      background: {colors["background"]};
      font-family: "Noto Sans Khmer", "Noto Sans", "Segoe UI", sans-serif;
      -webkit-font-smoothing: antialiased;
    }}

    #stage {{
      position: relative;
      width: 1920px;
      height: 1080px;
      background: {colors["background"]};
      overflow: hidden;
    }}

    #progress-track {{
      position: absolute;
      top: 0;
      left: 0;
      width: 1920px;
      height: 8px;
      background: {colors["accent_blue_soft"]};
      z-index: 50;
    }}
    #progress-fill {{
      height: 8px;
      width: 0%;
      background: linear-gradient(90deg, {colors["accent_blue"]} 0%, {colors["accent_blue"]} 85%, {colors["accent_yellow"]} 100%);
    }}

    #brand-badge {{
      position: absolute;
      top: 40px;
      left: 58px;
      display: flex;
      align-items: center;
      gap: 14px;
      padding: 11px 24px;
      background: {colors["background"]};
      border: 3px solid {colors["ink_primary"]};
      border-radius: 999px;
      box-shadow: 6px 6px 0px {colors["accent_blue"]};
      z-index: 40;
    }}
    .brand-dot {{
      width: 18px;
      height: 18px;
      border-radius: 50%;
      background: {colors["accent_yellow"]};
      border: 3px solid {colors["ink_primary"]};
    }}
    .brand-text {{
      font-family: "Noto Sans", "Segoe UI", sans-serif;
      font-size: 25px;
      font-weight: 800;
      letter-spacing: 0.6px;
      color: {colors["ink_primary"]};
    }}
    #scene-chip {{
      font-family: "Noto Sans Khmer", sans-serif;
      font-size: 20px;
      font-weight: 700;
      color: {colors["accent_blue"]};
      padding-left: 12px;
      border-left: 2px solid {colors["border_subtle"]};
    }}

    .scene-layer {{
      position: absolute;
      inset: 0;
      width: 1920px;
      height: 1080px;
      opacity: 0;
      pointer-events: none;
      will-change: transform, opacity;
    }}

    .scene-svg {{
      position: absolute;
      inset: 0;
      width: 1920px;
      height: 1080px;
      display: block;
    }}

    #subtitle-wrap {{
      position: absolute;
      bottom: 36px;
      left: 0;
      width: 1920px;
      display: flex;
      justify-content: center;
      align-items: center;
      pointer-events: none;
      z-index: 45;
    }}
    #subtitle-box {{
      max-width: 1580px;
      padding: 16px 40px;
      background: {colors["subtitle_bg"]};
      border-radius: 20px;
      border-bottom: 5px solid {colors["accent_yellow"]};
      box-shadow: 0 12px 28px rgba(17, 24, 39, 0.18);
      text-align: center;
      opacity: 0;
    }}
    #subtitle-text {{
      font-family: "Noto Sans Khmer", sans-serif;
      font-size: {int(typo["subtitle_font_size_px"])}px;
      font-weight: 700;
      line-height: 1.55;
      color: {colors["subtitle_text"]};
    }}
  </style>
"""


def render_brand_chrome_html(brand: dict[str, Any]) -> str:
    """Return top progress track and BBK Studio brand pill HTML."""
    channel_upper = sanitize_html_text(str(brand["channel_name"]).upper())
    return f"""
    <div id="progress-track"><div id="progress-fill"></div></div>
    <div id="brand-badge">
      <div class="brand-dot"></div>
      <div class="brand-text">{channel_upper}</div>
      <div id="scene-chip">ឈុត ១/៤</div>
    </div>
"""
