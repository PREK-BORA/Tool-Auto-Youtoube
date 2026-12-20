"""Deterministic 1920x1080 30 FPS multi-scene Stickman + Motion Graphics HTML/SVG stage."""

from __future__ import annotations

import json
from typing import Any

from src.core.security import sanitize_html_text
from src.video.brand_renderer import render_brand_chrome_html, render_brand_head_block
from src.video.scene_engine import ValidatedSceneSpec, serialize_storyboard_for_js
from src.video.subtitle_renderer import sanitize_subtitles
from src.video.timeline import TimelinePlan


def _scene_1_intro_html(spec: ValidatedSceneSpec) -> str:
    pill = sanitize_html_text(spec.pill_en)
    headline = sanitize_html_text(spec.headline_kh)
    subline = sanitize_html_text(spec.subtitle_line_kh)
    return f"""
    <!-- ==================== SCENE 1: INTRODUCTION ==================== -->
    <div id="scene-1" class="scene-layer">
      <svg class="scene-svg" viewBox="0 0 1920 1080" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <pattern id="s1-grid" width="48" height="48" patternUnits="userSpaceOnUse">
            <circle cx="24" cy="24" r="2" fill="#E5E7EB" />
          </pattern>
          <filter id="s1-shadow" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#111827" flood-opacity="0.08" />
          </filter>
        </defs>
        <rect width="1920" height="1080" fill="#FFFFFF" />
        <rect width="1920" height="1080" fill="url(#s1-grid)" opacity="0.55" />

        <!-- Background accents tucked cleanly ABOVE floor line y=860 -->
        <circle id="s1-bg-ring" cx="1440" cy="615" r="228" fill="#EFF6FF" stroke="#BFDBFE" stroke-width="3" stroke-dasharray="14 12" />
        <circle cx="470" cy="545" r="265" fill="#FEFCE8" opacity="0.55" />
        <circle id="s1-dot-1" cx="955" cy="205" r="14" fill="#FACC15" />
        <circle id="s1-dot-2" cx="1765" cy="420" r="10" fill="#2563EB" />
        <rect id="s1-sq" x="120" y="305" width="22" height="22" rx="5" fill="#2563EB" opacity="0.22" />

        <line x1="120" y1="860" x2="1800" y2="860" stroke="#111827" stroke-width="5" stroke-linecap="round" />

        <!-- Stickman at Desk -->
        <g id="s1-char">
          <g stroke="#111827" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" fill="none">
            <path d="M 275 565 L 275 725 Q 275 745 298 745 L 405 745" stroke="#374151" stroke-width="9" />
            <rect x="255" y="555" width="28" height="115" rx="14" fill="#2563EB" stroke="#111827" stroke-width="5" />
            <line x1="340" y1="745" x2="340" y2="842" stroke="#374151" stroke-width="8" />
            <path d="M 285 842 L 395 842" stroke="#374151" stroke-width="8" />
            <circle cx="290" cy="852" r="7" fill="#111827" />
            <circle cx="390" cy="852" r="7" fill="#111827" />
          </g>

          <g stroke="#111827" stroke-linecap="round" stroke-linejoin="round" fill="none">
            <path d="M 355 715 L 455 725 L 478 852" stroke-width="11" />
            <line x1="478" y1="852" x2="508" y2="852" stroke-width="11" />
            <path d="M 345 715 L 435 732 L 450 852" stroke-width="11" />
            <line x1="450" y1="852" x2="482" y2="852" stroke-width="11" />

            <g id="s1-upper">
              <path d="M 350 715 Q 362 630 374 552" stroke-width="12" />
              <path d="M 372 562 L 386 615 L 372 632 L 358 615 Z" fill="#2563EB" stroke="#111827" stroke-width="4" />
              <path id="s1-arm-l" d="M 374 585 L 448 640 L 520 658" stroke-width="10" />
              <circle id="s1-hand-l" cx="520" cy="658" r="8" fill="#111827" stroke="none" />

              <g id="s1-head">
                <circle cx="380" cy="482" r="56" fill="#FFFFFF" stroke="#111827" stroke-width="10" />
                <path d="M 346 435 Q 378 408 415 430" stroke="#2563EB" stroke-width="7" fill="none" />
                <ellipse id="s1-eye-l" cx="394" cy="476" rx="5.5" ry="7" fill="#111827" stroke="none" />
                <ellipse id="s1-eye-r" cx="418" cy="476" rx="5.5" ry="7" fill="#111827" stroke="none" />
                <path d="M 385 458 Q 394 452 403 458" stroke="#111827" stroke-width="4.5" />
                <path d="M 410 456 Q 419 448 428 455" stroke="#111827" stroke-width="4.5" />
                <path id="s1-mouth" d="M 393 506 Q 408 515 422 505" stroke="#111827" stroke-width="5" />
              </g>

              <path id="s1-arm-r" d="M 372 588 L 432 652 L 506 660" stroke-width="11" />
              <circle id="s1-hand-r" cx="506" cy="660" r="9" fill="#111827" stroke="none" />
            </g>
          </g>

          <!-- Desk & Laptop -->
          <rect x="460" y="672" width="380" height="22" rx="8" fill="#FFFFFF" stroke="#111827" stroke-width="7" filter="url(#s1-shadow)" />
          <line x1="495" y1="694" x2="495" y2="858" stroke="#111827" stroke-width="9" stroke-linecap="round" />
          <line x1="805" y1="694" x2="805" y2="858" stroke="#111827" stroke-width="9" stroke-linecap="round" />

          <g>
            <rect x="735" y="624" width="38" height="46" rx="6" fill="#FACC15" stroke="#111827" stroke-width="5" />
            <path d="M 773 634 Q 790 634 790 647 Q 790 660 773 660" fill="none" stroke="#111827" stroke-width="5" />
            <path id="s1-steam-1" d="M 747 616 Q 742 604 750 594" fill="none" stroke="#9CA3AF" stroke-width="3.5" stroke-linecap="round" />
            <path id="s1-steam-2" d="M 761 614 Q 766 602 758 592" fill="none" stroke="#9CA3AF" stroke-width="3.5" stroke-linecap="round" />
          </g>

          <g>
            <path d="M 515 670 L 665 670 L 678 656 L 526 656 Z" fill="#E5E7EB" stroke="#111827" stroke-width="6" stroke-linejoin="round" />
            <path d="M 656 656 L 688 548 L 570 548 L 542 656 Z" fill="#111827" stroke="#111827" stroke-width="6" stroke-linejoin="round" />
            <path d="M 648 646 L 674 558 L 578 558 L 555 646 Z" fill="#2563EB" />
            <line id="s1-code-1" x1="582" y1="578" x2="646" y2="578" stroke="#FACC15" stroke-width="5" stroke-linecap="round" />
            <line id="s1-code-2" x1="576" y1="598" x2="626" y2="598" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" />
            <line id="s1-code-3" x1="570" y1="618" x2="640" y2="618" stroke="#BFDBFE" stroke-width="5" stroke-linecap="round" />
          </g>

          <!-- Yellow Question Thought Bubble -->
          <circle id="s1-tb1" cx="468" cy="408" r="10" fill="#FFFFFF" stroke="#111827" stroke-width="5" />
          <circle id="s1-tb2" cx="502" cy="368" r="16" fill="#FFFFFF" stroke="#111827" stroke-width="5" />
          <g id="s1-tb-main" filter="url(#s1-shadow)">
            <rect x="528" y="218" width="166" height="132" rx="66" fill="#FACC15" stroke="#111827" stroke-width="7" />
            <text x="611" y="310" text-anchor="middle" font-family="Noto Sans, Segoe UI, sans-serif" font-size="82" font-weight="900" fill="#111827">?</text>
          </g>
        </g>

        <!-- Right-side Rotating AI Core -->
        <g id="s1-ai-card" transform="translate(1440, 615)">
          <g id="s1-outer-ring">
            <circle cx="0" cy="0" r="176" fill="none" stroke="#2563EB" stroke-width="5" stroke-dasharray="28 18" stroke-linecap="round" />
            <circle cx="176" cy="0" r="12" fill="#FACC15" stroke="#111827" stroke-width="4" />
            <circle cx="-176" cy="0" r="10" fill="#2563EB" stroke="#111827" stroke-width="4" />
            <circle cx="0" cy="-176" r="11" fill="#FFFFFF" stroke="#2563EB" stroke-width="5" />
          </g>
          <g id="s1-inner-ring">
            <circle cx="0" cy="0" r="128" fill="#FFFFFF" stroke="#111827" stroke-width="6" filter="url(#s1-shadow)" />
            <circle cx="0" cy="0" r="110" fill="none" stroke="#FACC15" stroke-width="4" stroke-dasharray="12 10" />
          </g>
          <line x1="-58" y1="-40" x2="0" y2="0" stroke="#2563EB" stroke-width="4.5" />
          <line x1="58" y1="-40" x2="0" y2="0" stroke="#2563EB" stroke-width="4.5" />
          <line x1="-60" y1="40" x2="0" y2="0" stroke="#2563EB" stroke-width="4.5" />
          <line x1="60" y1="40" x2="0" y2="0" stroke="#2563EB" stroke-width="4.5" />
          <circle id="s1-p1" cx="0" cy="0" r="7" fill="#FACC15" stroke="#111827" stroke-width="2.5" />
          <circle id="s1-p2" cx="0" cy="0" r="7" fill="#FACC15" stroke="#111827" stroke-width="2.5" />
          <circle cx="-58" cy="-40" r="12" fill="#FFFFFF" stroke="#111827" stroke-width="5" />
          <circle cx="58" cy="-40" r="12" fill="#FFFFFF" stroke="#111827" stroke-width="5" />
          <circle cx="-60" cy="40" r="12" fill="#FFFFFF" stroke="#111827" stroke-width="5" />
          <circle cx="60" cy="40" r="12" fill="#FFFFFF" stroke="#111827" stroke-width="5" />
          <g id="s1-chip">
            <rect x="-44" y="-35" width="88" height="70" rx="18" fill="#2563EB" stroke="#111827" stroke-width="6" />
            <text x="0" y="14" text-anchor="middle" font-family="Noto Sans, Segoe UI, sans-serif" font-size="40" font-weight="900" fill="#FFFFFF">AI</text>
          </g>
          <g id="s1-tag-1" transform="translate(-220, -130)">
            <rect x="-76" y="-26" width="152" height="52" rx="26" fill="#FFFFFF" stroke="#111827" stroke-width="4.5" filter="url(#s1-shadow)" />
            <circle cx="-50" cy="0" r="9" fill="#2563EB" />
            <text x="10" y="10" text-anchor="middle" font-family="Noto Sans Khmer, sans-serif" font-size="24" font-weight="700" fill="#111827">រៀនសូត្រ</text>
          </g>
          <g id="s1-tag-2" transform="translate(210, 125)">
            <rect x="-80" y="-26" width="160" height="52" rx="26" fill="#FACC15" stroke="#111827" stroke-width="4.5" filter="url(#s1-shadow)" />
            <text x="0" y="10" text-anchor="middle" font-family="Noto Sans Khmer, sans-serif" font-size="24" font-weight="700" fill="#111827">ឆ្លាតវៃ</text>
          </g>
        </g>

        <path id="s1-curve" d="M 685 570 C 880 485, 1020 685, 1235 620" fill="none" stroke="#2563EB" stroke-width="5" stroke-dasharray="14 14" stroke-linecap="round" />
        <circle id="s1-spark" cx="685" cy="570" r="10" fill="#FACC15" stroke="#111827" stroke-width="3.5" />
      </svg>

      <div id="s1-title-block" style="position:absolute; top:128px; right:105px; width:830px; text-align:left;">
        <div style="display:inline-flex; background:#FACC15; color:#111827; font-family:'Noto Sans',sans-serif; font-size:21px; font-weight:800; padding:8px 22px; border-radius:999px; border:2.5px solid #111827; margin-bottom:14px;">{pill}</div>
        <div style="font-size:74px; font-weight:700; line-height:1.35; color:#111827; margin-bottom:6px;">{headline}</div>
        <div style="font-size:30px; font-weight:400; line-height:1.5; color:#374151;">{subline}</div>
        <div style="margin-top:10px; height:10px; width:460px; overflow:hidden;">
          <div id="s1-underline" style="height:10px; width:100%; background:linear-gradient(90deg,#2563EB 0%,#2563EB 72%,#FACC15 72%,#FACC15 100%); border-radius:999px; transform-origin:left center;"></div>
        </div>
      </div>
    </div>
"""


def _scene_2_digital_brain_html(spec: ValidatedSceneSpec) -> str:
    pill = sanitize_html_text(spec.pill_en)
    headline = sanitize_html_text(spec.headline_kh)
    subline = sanitize_html_text(spec.subtitle_line_kh)
    return f"""
    <!-- ==================== SCENE 2: DIGITAL BRAIN ==================== -->
    <div id="scene-2" class="scene-layer">
      <svg class="scene-svg" viewBox="0 0 1920 1080" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <pattern id="s2-grid" width="48" height="48" patternUnits="userSpaceOnUse">
            <circle cx="24" cy="24" r="2" fill="#E5E7EB" />
          </pattern>
          <filter id="s2-shadow" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#111827" flood-opacity="0.08" />
          </filter>
        </defs>
        <rect width="1920" height="1080" fill="#FFFFFF" />
        <rect width="1920" height="1080" fill="url(#s2-grid)" opacity="0.55" />

        <!-- Subtle Background Geometry -->
        <circle id="s2-bg-halo" cx="1290" cy="545" r="295" fill="#EFF6FF" stroke="#BFDBFE" stroke-width="3" stroke-dasharray="16 12" />
        <circle cx="420" cy="600" r="220" fill="#FEFCE8" opacity="0.55" />
        <line x1="120" y1="860" x2="1800" y2="860" stroke="#111827" stroke-width="5" stroke-linecap="round" />

        <!-- Standing Stickman Presenter Explaining with Pointer -->
        <g id="s2-stickman" stroke="#111827" stroke-linecap="round" stroke-linejoin="round" fill="none">
          <!-- Legs -->
          <path d="M 415 660 L 372 762 L 365 856" stroke-width="11" />
          <line x1="365" y1="856" x2="335" y2="856" stroke-width="11" />
          <path d="M 425 660 L 468 760 L 480 856" stroke-width="11" />
          <line x1="480" y1="856" x2="514" y2="856" stroke-width="11" />

          <g id="s2-upper">
            <!-- Torso + Blue Tie -->
            <path d="M 420 660 L 420 500" stroke-width="12" />
            <path d="M 420 510 L 434 565 L 420 584 L 406 565 Z" fill="#2563EB" stroke="#111827" stroke-width="4" />

            <!-- Left Arm on hip / expressive -->
            <path id="s2-arm-l" d="M 420 532 L 352 585 L 385 632" stroke-width="10" />
            <circle cx="385" cy="632" r="8" fill="#111827" stroke="none" />

            <!-- Head -->
            <g id="s2-head">
              <circle cx="420" cy="432" r="56" fill="#FFFFFF" stroke="#111827" stroke-width="10" />
              <path d="M 386 385 Q 420 358 456 380" stroke="#2563EB" stroke-width="7" fill="none" />
              <ellipse id="s2-eye-l" cx="433" cy="426" rx="5.5" ry="7" fill="#111827" stroke="none" />
              <ellipse id="s2-eye-r" cx="456" cy="426" rx="5.5" ry="7" fill="#111827" stroke="none" />
              <path d="M 424 409 Q 433 403 442 409" stroke="#111827" stroke-width="4.5" />
              <path d="M 448 409 Q 457 403 466 409" stroke="#111827" stroke-width="4.5" />
              <path id="s2-mouth" d="M 432 456 Q 446 468 460 456" stroke="#111827" stroke-width="5" />
            </g>

            <!-- Right Arm Holding Educational Pointer Stick -->
            <path id="s2-arm-r" d="M 420 532 L 502 558 L 578 518" stroke-width="11" />
            <circle id="s2-hand-r" cx="578" cy="518" r="9" fill="#111827" stroke="none" />
            <line id="s2-pointer" x1="578" y1="518" x2="775" y2="455" stroke="#2563EB" stroke-width="6" />
            <circle id="s2-pointer-tip" cx="775" cy="455" r="8" fill="#FACC15" stroke="#111827" stroke-width="3" />
          </g>
        </g>

        <!-- ==================== ANIMATED DIGITAL BRAIN ==================== -->
        <g id="s2-brain-group" transform="translate(1290, 545)">
          <!-- Outer Tech Radar Ring -->
          <g id="s2-brain-ring">
            <circle cx="0" cy="0" r="245" fill="none" stroke="#2563EB" stroke-width="4" stroke-dasharray="22 18" />
            <circle cx="245" cy="0" r="11" fill="#FACC15" stroke="#111827" stroke-width="4" />
            <circle cx="-245" cy="0" r="11" fill="#2563EB" stroke="#111827" stroke-width="4" />
          </g>

          <!-- Stylized Left & Right Digital Brain Hemispheres -->
          <g id="s2-brain-core" filter="url(#s2-shadow)">
            <!-- Left Hemisphere -->
            <path d="M -12 -148 C -95 -160, -172 -108, -178 -35 C -205 15, -182 95, -124 128 C -88 152, -32 150, -12 126 Z"
                  fill="#FFFFFF" stroke="#111827" stroke-width="8" stroke-linejoin="round" />
            <!-- Right Hemisphere -->
            <path d="M 12 -148 C 95 -160, 172 -108, 178 -35 C 205 15, 182 95, 124 128 C 88 152, 32 150, 12 126 Z"
                  fill="#EFF6FF" stroke="#111827" stroke-width="8" stroke-linejoin="round" />
            <!-- Inner Brain Folds / Circuit Traces -->
            <path d="M -130 -45 C -90 -70, -60 -30, -35 -55" fill="none" stroke="#93C5FD" stroke-width="5" stroke-linecap="round" />
            <path d="M -135 45 C -95 25, -75 75, -35 55" fill="none" stroke="#93C5FD" stroke-width="5" stroke-linecap="round" />
            <path d="M 130 -45 C 90 -70, 60 -30, 35 -55" fill="none" stroke="#2563EB" stroke-width="5" stroke-linecap="round" />
            <path d="M 135 45 C 95 25, 75 75, 35 55" fill="none" stroke="#2563EB" stroke-width="5" stroke-linecap="round" />

            <!-- Neural Synapses Lines -->
            <line x1="-115" y1="-75" x2="-45" y2="-15" stroke="#2563EB" stroke-width="4" />
            <line x1="-125" y1="35" x2="-45" y2="-15" stroke="#2563EB" stroke-width="4" />
            <line x1="-115" y1="-75" x2="-125" y2="35" stroke="#BFDBFE" stroke-width="3.5" />
            <line x1="115" y1="-75" x2="45" y2="-15" stroke="#2563EB" stroke-width="4" />
            <line x1="125" y1="35" x2="45" y2="-15" stroke="#2563EB" stroke-width="4" />
            <line x1="115" y1="-75" x2="125" y2="35" stroke="#BFDBFE" stroke-width="3.5" />
            <line x1="-70" y1="95" x2="70" y2="95" stroke="#2563EB" stroke-width="4" stroke-dasharray="8 6" />
            <line x1="-85" y1="-105" x2="85" y2="-105" stroke="#2563EB" stroke-width="4" stroke-dasharray="8 6" />

            <!-- Animated Traveling Neural Signals -->
            <circle id="s2-sig-1" cx="-115" cy="-75" r="8" fill="#FACC15" stroke="#111827" stroke-width="3" />
            <circle id="s2-sig-2" cx="125" cy="35" r="8" fill="#FACC15" stroke="#111827" stroke-width="3" />
            <circle id="s2-sig-3" cx="-85" cy="-105" r="7" fill="#2563EB" stroke="#111827" stroke-width="2.5" />

            <!-- Neural Nodes -->
            <circle id="s2-n1" cx="-115" cy="-75" r="13" fill="#2563EB" stroke="#111827" stroke-width="4.5" />
            <circle id="s2-n2" cx="-125" cy="35" r="13" fill="#FACC15" stroke="#111827" stroke-width="4.5" />
            <circle id="s2-n3" cx="115" cy="-75" r="13" fill="#FACC15" stroke="#111827" stroke-width="4.5" />
            <circle id="s2-n4" cx="125" cy="35" r="13" fill="#2563EB" stroke="#111827" stroke-width="4.5" />
            <circle cx="-70" cy="95" r="10" fill="#FFFFFF" stroke="#111827" stroke-width="4" />
            <circle cx="70" cy="95" r="10" fill="#FFFFFF" stroke="#111827" stroke-width="4" />

            <!-- Central AI Processor Core -->
            <g id="s2-ai-badge">
              <rect x="-56" y="-44" width="112" height="88" rx="22" fill="#2563EB" stroke="#111827" stroke-width="6" />
              <text x="0" y="16" text-anchor="middle" font-family="Noto Sans, Segoe UI, sans-serif" font-size="46" font-weight="900" fill="#FFFFFF">AI</text>
            </g>
          </g>

          <!-- 3 Animated Capability Pills Around Brain -->
          <g id="s2-pill-1" transform="translate(-310, -145)">
            <rect x="-112" y="-32" width="224" height="64" rx="32" fill="#FFFFFF" stroke="#111827" stroke-width="5" filter="url(#s2-shadow)" />
            <circle cx="-80" cy="0" r="11" fill="#2563EB" />
            <text x="12" y="10" text-anchor="middle" font-family="Noto Sans Khmer, sans-serif" font-size="26" font-weight="700" fill="#111827">រៀនសូត្រ</text>
          </g>
          <g id="s2-pill-2" transform="translate(325, -105)">
            <rect x="-132" y="-32" width="264" height="64" rx="32" fill="#FACC15" stroke="#111827" stroke-width="5" filter="url(#s2-shadow)" />
            <text x="0" y="10" text-anchor="middle" font-family="Noto Sans Khmer, sans-serif" font-size="26" font-weight="700" fill="#111827">វិភាគទិន្នន័យ</text>
          </g>
          <g id="s2-pill-3" transform="translate(310, 140)">
            <rect x="-140" y="-32" width="280" height="64" rx="32" fill="#FFFFFF" stroke="#111827" stroke-width="5" filter="url(#s2-shadow)" />
            <circle cx="-106" cy="0" r="11" fill="#FACC15" stroke="#111827" stroke-width="3" />
            <text x="14" y="10" text-anchor="middle" font-family="Noto Sans Khmer, sans-serif" font-size="26" font-weight="700" fill="#111827">ដោះស្រាយបញ្ហា</text>
          </g>
        </g>
      </svg>

      <!-- Scene 2 Header -->
      <div id="s2-header" style="position:absolute; top:112px; left:105px; width:820px;">
        <div style="display:inline-flex; background:#2563EB; color:#FFFFFF; font-family:'Noto Sans',sans-serif; font-size:21px; font-weight:800; padding:8px 22px; border-radius:999px; border:2.5px solid #111827; margin-bottom:12px;">{pill}</div>
        <div style="font-size:62px; font-weight:700; line-height:1.35; color:#111827;">{headline}</div>
        <div style="font-size:27px; font-weight:400; line-height:1.5; color:#374151; margin-top:4px;">{subline}</div>
      </div>
    </div>
"""


def _scene_3_examples_html(spec: ValidatedSceneSpec) -> str:
    pill = sanitize_html_text(spec.pill_en)
    headline = sanitize_html_text(spec.headline_kh)
    subline = sanitize_html_text(spec.subtitle_line_kh)
    return f"""
    <!-- ==================== SCENE 3: REAL-LIFE EXAMPLES ==================== -->
    <div id="scene-3" class="scene-layer">
      <svg class="scene-svg" viewBox="0 0 1920 1080" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <pattern id="s3-grid" width="48" height="48" patternUnits="userSpaceOnUse">
            <circle cx="24" cy="24" r="2" fill="#E5E7EB" />
          </pattern>
          <filter id="s3-shadow" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#111827" flood-opacity="0.09" />
          </filter>
        </defs>
        <rect width="1920" height="1080" fill="#FFFFFF" />
        <rect width="1920" height="1080" fill="url(#s3-grid)" opacity="0.55" />
        <circle cx="330" cy="610" r="215" fill="#EFF6FF" opacity="0.7" />
        <line x1="120" y1="860" x2="1800" y2="860" stroke="#111827" stroke-width="5" stroke-linecap="round" />

        <!-- Smiling Stickman Presenting 4 Real-Life Example Cards -->
        <g id="s3-stickman" stroke="#111827" stroke-linecap="round" stroke-linejoin="round" fill="none">
          <path d="M 315 660 L 280 760 L 274 856" stroke-width="11" />
          <line x1="274" y1="856" x2="246" y2="856" stroke-width="11" />
          <path d="M 325 660 L 365 760 L 376 856" stroke-width="11" />
          <line x1="376" y1="856" x2="408" y2="856" stroke-width="11" />

          <g id="s3-upper">
            <path d="M 320 660 L 320 500" stroke-width="12" />
            <path d="M 320 510 L 334 565 L 320 584 L 306 565 Z" fill="#2563EB" stroke="#111827" stroke-width="4" />
            <path id="s3-arm-l" d="M 320 532 L 265 592 L 288 640" stroke-width="10" />
            <circle cx="288" cy="640" r="8" fill="#111827" stroke="none" />

            <g id="s3-head">
              <circle cx="320" cy="432" r="56" fill="#FFFFFF" stroke="#111827" stroke-width="10" />
              <path d="M 286 385 Q 320 358 356 380" stroke="#2563EB" stroke-width="7" fill="none" />
              <ellipse id="s3-eye-l" cx="333" cy="426" rx="5.5" ry="7" fill="#111827" stroke="none" />
              <ellipse id="s3-eye-r" cx="356" cy="426" rx="5.5" ry="7" fill="#111827" stroke="none" />
              <path id="s3-mouth" d="M 330 454 Q 345 470 362 454" stroke="#111827" stroke-width="5.5" />
            </g>

            <path id="s3-arm-r" d="M 320 532 L 405 552 L 478 505" stroke-width="11" />
            <circle id="s3-hand-r" cx="478" cy="505" r="9" fill="#111827" stroke="none" />
          </g>
        </g>

        <!-- 2x2 Animated Educational Example Cards -->
        <!-- Card 1: Smart Writing -->
        <g id="s3-card-1" transform="translate(860, 415)" filter="url(#s3-shadow)">
          <rect x="-250" y="-115" width="500" height="230" rx="28" fill="#FFFFFF" stroke="#111827" stroke-width="6" />
          <rect x="-250" y="-115" width="500" height="18" rx="9" fill="#2563EB" />
          <!-- Document & Animated Lines Icon -->
          <g transform="translate(-165, 8)">
            <rect x="-46" y="-58" width="92" height="116" rx="14" fill="#EFF6FF" stroke="#111827" stroke-width="5" />
            <line id="s3-wline1" x1="-26" y1="-26" x2="26" y2="-26" stroke="#2563EB" stroke-width="6" stroke-linecap="round" />
            <line id="s3-wline2" x1="-26" y1="0" x2="20" y2="0" stroke="#111827" stroke-width="6" stroke-linecap="round" />
            <line id="s3-wline3" x1="-26" y1="26" x2="26" y2="26" stroke="#2563EB" stroke-width="6" stroke-linecap="round" />
            <circle cx="38" cy="40" r="18" fill="#FACC15" stroke="#111827" stroke-width="4" />
            <text x="38" y="47" text-anchor="middle" font-family="Noto Sans,sans-serif" font-size="22" font-weight="900" fill="#111827">✎</text>
          </g>
          <text x="-80" y="-12" font-family="Noto Sans Khmer, sans-serif" font-size="32" font-weight="700" fill="#111827">សរសេរអត្ថបទ</text>
          <text x="-80" y="34" font-family="Noto Sans Khmer, sans-serif" font-size="23" font-weight="400" fill="#4B5563">ជួយរៀបចំ និងសង្ខេបអត្ថបទ</text>
          <rect x="-80" y="54" width="160" height="32" rx="16" fill="#EFF6FF" />
          <text x="0" y="76" text-anchor="middle" font-family="Noto Sans, sans-serif" font-size="16" font-weight="800" fill="#2563EB">SMART WRITING</text>
        </g>

        <!-- Card 2: Smartphone & Language Translation -->
        <g id="s3-card-2" transform="translate(1430, 415)" filter="url(#s3-shadow)">
          <rect x="-250" y="-115" width="500" height="230" rx="28" fill="#FFFFFF" stroke="#111827" stroke-width="6" />
          <rect x="-250" y="-115" width="500" height="18" rx="9" fill="#FACC15" />
          <!-- Smartphone + EN <-> KH Icon -->
          <g transform="translate(-165, 8)">
            <rect x="-38" y="-60" width="76" height="120" rx="16" fill="#111827" stroke="#111827" stroke-width="4" />
            <rect x="-30" y="-44" width="60" height="84" rx="8" fill="#2563EB" />
            <circle cx="0" cy="49" r="5" fill="#FFFFFF" />
            <g id="s3-trans-badge">
              <rect x="-24" y="-22" width="48" height="40" rx="10" fill="#FACC15" stroke="#111827" stroke-width="3" />
              <text x="0" y="6" text-anchor="middle" font-family="Noto Sans,sans-serif" font-size="18" font-weight="900" fill="#111827">⇄</text>
            </g>
          </g>
          <text x="-85" y="-12" font-family="Noto Sans Khmer, sans-serif" font-size="31" font-weight="700" fill="#111827">ស្មាតហ្វូន &amp; បកប្រែ</text>
          <text x="-85" y="34" font-family="Noto Sans Khmer, sans-serif" font-size="23" font-weight="400" fill="#4B5563">បកប្រែភាសាបានយ៉ាងរហ័ស</text>
          <rect x="-85" y="54" width="180" height="32" rx="16" fill="#FEF9C3" />
          <text x="5" y="76" text-anchor="middle" font-family="Noto Sans, sans-serif" font-size="16" font-weight="800" fill="#111827">SMARTPHONE • EN ⇄ KH</text>
        </g>

        <!-- Card 3: Education & Research -->
        <g id="s3-card-3" transform="translate(860, 690)" filter="url(#s3-shadow)">
          <rect x="-250" y="-115" width="500" height="230" rx="28" fill="#FFFFFF" stroke="#111827" stroke-width="6" />
          <rect x="-250" y="-115" width="500" height="18" rx="9" fill="#FACC15" />
          <!-- Open Book + Glowing Bulb -->
          <g transform="translate(-165, 14)">
            <path d="M -52 34 Q -26 22 0 34 Q 26 22 52 34 L 52 -16 Q 26 -28 0 -16 Q -26 -28 -52 -16 Z"
                  fill="#EFF6FF" stroke="#111827" stroke-width="5" stroke-linejoin="round" />
            <line x1="0" y1="-16" x2="0" y2="34" stroke="#111827" stroke-width="4" />
            <g id="s3-bulb">
              <circle cx="0" cy="-46" r="20" fill="#FACC15" stroke="#111827" stroke-width="4" />
              <line x1="0" y1="-74" x2="0" y2="-82" stroke="#2563EB" stroke-width="4" stroke-linecap="round" />
              <line x1="-26" y1="-64" x2="-33" y2="-70" stroke="#2563EB" stroke-width="4" stroke-linecap="round" />
              <line x1="26" y1="-64" x2="33" y2="-70" stroke="#2563EB" stroke-width="4" stroke-linecap="round" />
            </g>
          </g>
          <text x="-80" y="-12" font-family="Noto Sans Khmer, sans-serif" font-size="31" font-weight="700" fill="#111827">ការសិក្សា និងស្រាវជ្រាវ</text>
          <text x="-80" y="34" font-family="Noto Sans Khmer, sans-serif" font-size="23" font-weight="400" fill="#4B5563">ជួយសិស្សរៀនជំនាញថ្មីៗ</text>
          <rect x="-80" y="54" width="150" height="32" rx="16" fill="#EFF6FF" />
          <text x="-5" y="76" text-anchor="middle" font-family="Noto Sans, sans-serif" font-size="16" font-weight="800" fill="#2563EB">EDUCATION</text>
        </g>

        <!-- Card 4: Healthcare & Smart Technology -->
        <g id="s3-card-4" transform="translate(1430, 690)" filter="url(#s3-shadow)">
          <rect x="-250" y="-115" width="500" height="230" rx="28" fill="#FFFFFF" stroke="#111827" stroke-width="6" />
          <rect x="-250" y="-115" width="500" height="18" rx="9" fill="#2563EB" />
          <!-- Healthcare Plus + Rotating Smart Tech Gear -->
          <g transform="translate(-165, 8)">
            <rect x="-48" y="-48" width="96" height="96" rx="22" fill="#EFF6FF" stroke="#111827" stroke-width="5" />
            <g id="s3-health-pulse">
              <rect x="-11" y="-30" width="22" height="60" rx="6" fill="#2563EB" />
              <rect x="-30" y="-11" width="60" height="22" rx="6" fill="#2563EB" />
            </g>
            <g id="s3-gear" transform="translate(36, -34)">
              <circle cx="0" cy="0" r="18" fill="#FACC15" stroke="#111827" stroke-width="4" stroke-dasharray="7 5" />
              <circle cx="0" cy="0" r="7" fill="#FFFFFF" stroke="#111827" stroke-width="3" />
            </g>
          </g>
          <text x="-85" y="-12" font-family="Noto Sans Khmer, sans-serif" font-size="30" font-weight="700" fill="#111827">សុខាភិបាល &amp; បច្ចេកវិទ្យា</text>
          <text x="-85" y="34" font-family="Noto Sans Khmer, sans-serif" font-size="23" font-weight="400" fill="#4B5563">បច្ចេកវិទ្យាឆ្លាតវៃជួយសង្គម</text>
          <rect x="-85" y="54" width="215" height="32" rx="16" fill="#FEF9C3" />
          <text x="22" y="76" text-anchor="middle" font-family="Noto Sans, sans-serif" font-size="16" font-weight="800" fill="#111827">HEALTHCARE • SMART TECH</text>
        </g>
      </svg>

      <!-- Scene 3 Header -->
      <div id="s3-header" style="position:absolute; top:96px; left:610px; width:1080px;">
        <div style="display:inline-flex; background:#FACC15; color:#111827; font-family:'Noto Sans',sans-serif; font-size:20px; font-weight:800; padding:7px 20px; border-radius:999px; border:2.5px solid #111827; margin-bottom:10px;">{pill}</div>
        <div style="font-size:56px; font-weight:700; line-height:1.3; color:#111827;">{headline}</div>
        <div style="font-size:26px; font-weight:400; color:#374151;">{subline}</div>
      </div>
    </div>
"""


def _scene_4_conclusion_html(spec: ValidatedSceneSpec) -> str:
    pill = sanitize_html_text(spec.pill_en)
    headline = sanitize_html_text(spec.headline_kh)
    subline = sanitize_html_text(spec.subtitle_line_kh)
    return f"""
    <!-- ==================== SCENE 4: CONCLUSION & OUTRO ==================== -->
    <div id="scene-4" class="scene-layer">
      <svg class="scene-svg" viewBox="0 0 1920 1080" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <pattern id="s4-grid" width="48" height="48" patternUnits="userSpaceOnUse">
            <circle cx="24" cy="24" r="2" fill="#E5E7EB" />
          </pattern>
          <filter id="s4-shadow" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#111827" flood-opacity="0.10" />
          </filter>
        </defs>
        <rect width="1920" height="1080" fill="#FFFFFF" />
        <rect width="1920" height="1080" fill="url(#s4-grid)" opacity="0.55" />

        <circle cx="960" cy="540" r="310" fill="#EFF6FF" opacity="0.65" />
        <circle cx="540" cy="590" r="190" fill="#FEFCE8" opacity="0.7" />
        <line x1="120" y1="860" x2="1800" y2="860" stroke="#111827" stroke-width="5" stroke-linecap="round" />

        <!-- Friendly Stickman Waving Warmly Beside Friendly AI Assistant -->
        <g id="s4-team">
          <!-- Stickman -->
          <g stroke="#111827" stroke-linecap="round" stroke-linejoin="round" fill="none">
            <path d="M 595 660 L 560 760 L 552 856" stroke-width="11" />
            <line x1="552" y1="856" x2="522" y2="856" stroke-width="11" />
            <path d="M 605 660 L 645 760 L 656 856" stroke-width="11" />
            <line x1="656" y1="856" x2="690" y2="856" stroke-width="11" />

            <g id="s4-upper">
              <path d="M 600 660 L 600 500" stroke-width="12" />
              <path d="M 600 510 L 614 565 L 600 584 L 586 565 Z" fill="#2563EB" stroke="#111827" stroke-width="4" />

              <!-- Waving Left Arm -->
              <path id="s4-wave-arm" d="M 600 532 L 515 488 L 485 415" stroke-width="11" />
              <circle id="s4-wave-hand" cx="485" cy="415" r="10" fill="#111827" stroke="none" />

              <!-- Right Arm Gesturing Toward AI Companion -->
              <path d="M 600 532 L 675 568 L 738 548" stroke-width="11" />
              <circle cx="738" cy="548" r="9" fill="#111827" stroke="none" />

              <g id="s4-head">
                <circle cx="600" cy="432" r="56" fill="#FFFFFF" stroke="#111827" stroke-width="10" />
                <path d="M 566 385 Q 600 358 636 380" stroke="#2563EB" stroke-width="7" fill="none" />
                <ellipse id="s4-eye-l" cx="585" cy="426" rx="5.5" ry="7" fill="#111827" stroke="none" />
                <ellipse id="s4-eye-r" cx="615" cy="426" rx="5.5" ry="7" fill="#111827" stroke="none" />
                <path id="s4-mouth" d="M 580 452 Q 600 474 620 452" stroke="#111827" stroke-width="6" />
              </g>
            </g>
          </g>

          <!-- Floating Friendly AI Assistant Orb/Bot -->
          <g id="s4-ai-bot" transform="translate(865, 535)" filter="url(#s4-shadow)">
            <ellipse cx="0" cy="145" rx="58" ry="12" fill="#111827" opacity="0.10" />
            <line x1="0" y1="-98" x2="0" y2="-68" stroke="#111827" stroke-width="6" stroke-linecap="round" />
            <circle cx="0" cy="-108" r="14" fill="#FACC15" stroke="#111827" stroke-width="5" />
            <rect x="-78" y="-68" width="156" height="128" rx="42" fill="#2563EB" stroke="#111827" stroke-width="7" />
            <rect x="-56" y="-42" width="112" height="72" rx="22" fill="#111827" />
            <circle id="s4-bot-eye-l" cx="-24" cy="-8" r="10" fill="#FACC15" />
            <circle id="s4-bot-eye-r" cx="24" cy="-8" r="10" fill="#FACC15" />
            <path d="M -16 14 Q 0 26 16 14" stroke="#FFFFFF" stroke-width="4.5" fill="none" stroke-linecap="round" />
            <!-- Friendly AI Badge -->
            <rect x="-46" y="72" width="92" height="36" rx="18" fill="#FACC15" stroke="#111827" stroke-width="4" />
            <text x="0" y="97" text-anchor="middle" font-family="Noto Sans, sans-serif" font-size="22" font-weight="900" fill="#111827">AI</text>
          </g>

          <!-- Plus Symbol Showing Human + AI Teamwork -->
          <g id="s4-plus" transform="translate(736, 465)">
            <circle cx="0" cy="0" r="26" fill="#FACC15" stroke="#111827" stroke-width="4.5" />
            <line x1="-11" y1="0" x2="11" y2="0" stroke="#111827" stroke-width="5" stroke-linecap="round" />
            <line x1="0" y1="-11" x2="0" y2="11" stroke="#111827" stroke-width="5" stroke-linecap="round" />
          </g>
        </g>

        <!-- Summary & Follow Card on Right -->
        <g id="s4-summary-card" transform="translate(1385, 535)" filter="url(#s4-shadow)">
          <rect x="-320" y="-175" width="640" height="350" rx="34" fill="#FFFFFF" stroke="#111827" stroke-width="7" />
          <rect x="-320" y="-175" width="640" height="24" rx="12" fill="#2563EB" />
          <rect x="-150" y="-128" width="300" height="44" rx="22" fill="#FACC15" stroke="#111827" stroke-width="4" />
          <text x="0" y="-98" text-anchor="middle" font-family="Noto Sans, sans-serif" font-size="22" font-weight="900" fill="#111827">BBK STUDIO</text>
          <text x="0" y="-26" text-anchor="middle" font-family="Noto Sans Khmer, sans-serif" font-size="38" font-weight="700" fill="#111827">AI ជាជំនួយការដ៏ឆ្លាតវៃ</text>
          <text x="0" y="28" text-anchor="middle" font-family="Noto Sans Khmer, sans-serif" font-size="34" font-weight="700" fill="#2563EB">សម្រាប់ការសិក្សា និងអនាគត!</text>
          <rect id="s4-cta-pill" x="-220" y="68" width="440" height="66" rx="33" fill="#111827" />
          <text x="0" y="112" text-anchor="middle" font-family="Noto Sans Khmer, sans-serif" font-size="27" font-weight="700" fill="#FACC15">តាមដាន BBK Studio ដើម្បីរៀនបន្ថែម</text>
        </g>
      </svg>

      <!-- Scene 4 Top Header -->
      <div id="s4-header" style="position:absolute; top:105px; left:120px; width:1680px; text-align:center;">
        <div style="display:inline-flex; background:#2563EB; color:#FFFFFF; font-family:'Noto Sans',sans-serif; font-size:21px; font-weight:800; padding:8px 22px; border-radius:999px; border:2.5px solid #111827; margin-bottom:10px;">{pill}</div>
        <div style="font-size:58px; font-weight:700; line-height:1.35; color:#111827;">{headline}</div>
        <div style="font-size:27px; font-weight:400; color:#374151;">{subline}</div>
      </div>

      <!-- Final Clean BBK Studio Outro Overlay (final 2.2s) -->
      <div id="s4-outro-overlay" style="position:absolute; inset:0; background:#FFFFFF; display:flex; flex-direction:column; justify-content:center; align-items:center; opacity:0; z-index:48;">
        <div style="display:flex; align-items:center; gap:22px; padding:22px 54px; background:#FFFFFF; border:6px solid #111827; border-radius:999px; box-shadow:14px 14px 0px #2563EB; margin-bottom:36px;">
          <div style="width:34px; height:34px; border-radius:50%; background:#FACC15; border:5px solid #111827;"></div>
          <div style="font-family:'Noto Sans',sans-serif; font-size:66px; font-weight:900; color:#111827; letter-spacing:2px;">BBK STUDIO</div>
        </div>
        <div style="font-size:44px; font-weight:700; color:#2563EB; margin-bottom:14px;">ចំណេះដឹងបច្ចេកវិទ្យា និង AI ជាភាសាខ្មែរ</div>
        <div style="font-size:30px; font-weight:400; color:#374151;">អរគុណសម្រាប់ការទស្សនា • ជួបគ្នានៅវីដេអូបន្ទាប់!</div>
      </div>
    </div>
"""


def render_multiscene_stage_html(
    plan: TimelinePlan,
    specs: tuple[ValidatedSceneSpec, ...],
    brand: dict[str, Any],
) -> str:
    """Assemble the complete, CSP-hardened, deterministic 4-scene HTML5/SVG stage."""
    head_block = render_brand_head_block(brand)
    chrome_html = render_brand_chrome_html(brand)
    subtitles_js = json.dumps(sanitize_subtitles(plan.subtitles), ensure_ascii=False)
    scenes_js = json.dumps(serialize_storyboard_for_js(specs), ensure_ascii=False)

    scene_blocks: list[str] = []
    for sp in specs:
        if sp.scene_type == "intro":
            scene_blocks.append(_scene_1_intro_html(sp))
        elif sp.scene_type == "digital_brain":
            scene_blocks.append(_scene_2_digital_brain_html(sp))
        elif sp.scene_type == "examples":
            scene_blocks.append(_scene_3_examples_html(sp))
        elif sp.scene_type == "conclusion":
            scene_blocks.append(_scene_4_conclusion_html(sp))

    return f"""<!DOCTYPE html>
<html lang="km">
<head>
  <meta charset="UTF-8" />
  <title>BBK Studio - Multi-Scene Stickman Stage</title>
  {head_block}
</head>
<body>
  <div id="stage">
    {chrome_html}
    {"".join(scene_blocks)}
    <div id="subtitle-wrap">
      <div id="subtitle-box">
        <div id="subtitle-text"></div>
      </div>
    </div>
  </div>

  <script>
    const TOTAL_DURATION = {plan.total_duration_sec:.3f};
    const SCENES = {scenes_js};
    const SUBTITLES = {subtitles_js};

    function clamp(v, lo, hi) {{ return Math.max(lo, Math.min(hi, v)); }}
    function lerp(a, b, t) {{ return a + (b - a) * t; }}
    function easeOutCubic(x) {{ x = clamp(x, 0, 1); return 1 - Math.pow(1 - x, 3); }}
    function easeInOutSine(x) {{ x = clamp(x, 0, 1); return -(Math.cos(Math.PI * x) - 1) / 2; }}
    function easeOutBack(x) {{
      x = clamp(x, 0, 1);
      const c1 = 1.70158, c3 = c1 + 1;
      return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
    }}
    function cubicBezier(t, p0, p1, p2, p3) {{
      const u = 1 - t;
      return {{
        x: u*u*u*p0.x + 3*u*u*t*p1.x + 3*u*t*t*p2.x + t*t*t*p3.x,
        y: u*u*u*p0.y + 3*u*u*t*p1.y + 3*u*t*t*p2.y + t*t*t*p3.y
      }};
    }}
    function blinkRy(t, centers) {{
      let b = 0;
      for (const c of centers) {{
        if (Math.abs(t - c) < 0.09) {{
          b = Math.max(b, Math.cos(((t - c) / 0.09) * (Math.PI / 2)));
        }}
      }}
      return Math.max(1.0, 7.0 * (1 - b));
    }}

    function animateScene1(lt) {{
      const titleP = easeOutCubic((lt - 0.15) / 0.65);
      const tb = document.getElementById("s1-title-block");
      tb.style.opacity = titleP.toFixed(3);
      tb.style.transform = `translateX(${{lerp(55, 0, titleP).toFixed(1)}}px)`;
      document.getElementById("s1-underline").style.transform = `scaleX(${{easeOutCubic((lt - 0.5) / 0.8).toFixed(3)}})`;

      document.getElementById("s1-bg-ring").setAttribute("transform", `rotate(${{(lt * 14).toFixed(2)}} 1440 615)`);
      document.getElementById("s1-sq").setAttribute("transform", `rotate(${{(lt * 40).toFixed(2)}} 131 316)`);
      document.getElementById("s1-dot-1").setAttribute("cy", (205 + Math.sin(lt * 2.6) * 9).toFixed(1));
      document.getElementById("s1-dot-2").setAttribute("cy", (420 + Math.cos(lt * 2.1) * 11).toFixed(1));

      const charIn = easeOutCubic(lt / 0.5);
      document.getElementById("s1-char").setAttribute("transform", `translate(${{lerp(-50, 0, charIn).toFixed(1)}}, 0)`);
      document.getElementById("s1-upper").setAttribute("transform", `translate(0, ${{(Math.sin(lt * 3.1) * 3).toFixed(2)}})`);

      const think = easeInOutSine((lt - 2.4) / 0.6) - easeInOutSine((lt - 6.6) / 0.6);
      document.getElementById("s1-head").setAttribute("transform", `rotate(${{(Math.sin(lt * 2.0) * 2.5 - think * 9.5).toFixed(2)}} 380 538)`);
      const ry = blinkRy(lt, [1.5, 4.4, 7.8]);
      document.getElementById("s1-eye-l").setAttribute("ry", ry.toFixed(2));
      document.getElementById("s1-eye-r").setAttribute("ry", ry.toFixed(2));
      document.getElementById("s1-mouth").setAttribute("d", `M 393 505 Q 408 ${{(508 + Math.abs(Math.sin(lt * 11)) * 7).toFixed(1)}} 422 504`);

      const typeL = Math.sin(lt * 15) * 5;
      document.getElementById("s1-arm-l").setAttribute("d", `M 374 585 L 448 ${{(636 + typeL * 0.4).toFixed(1)}} L 520 ${{(655 + typeL).toFixed(1)}}`);
      document.getElementById("s1-hand-l").setAttribute("cy", (655 + typeL).toFixed(1));

      let rEx, rEy, rHx, rHy;
      if (lt < 2.4) {{
        const tr = Math.cos(lt * 15) * 6;
        rEx = 434; rEy = 648 + tr * 0.4; rHx = 506; rHy = 656 + tr;
      }} else if (lt < 6.4) {{
        const p = easeInOutSine((lt - 2.4) / 0.6);
        rEx = lerp(434, 442, p); rEy = lerp(648, 610, p);
        rHx = lerp(506, 412, p); rHy = lerp(656, 534, p) + Math.sin(lt * 3.5) * 2.5 * p;
      }} else {{
        const p = easeOutBack((lt - 6.4) / 0.7);
        rEx = lerp(442, 468, p); rEy = lerp(610, 588, p);
        rHx = lerp(412, 548, p); rHy = lerp(534, 546, p) + Math.sin(lt * 4.5) * 4;
      }}
      document.getElementById("s1-arm-r").setAttribute("d", `M 372 588 L ${{rEx.toFixed(1)}} ${{rEy.toFixed(1)}} L ${{rHx.toFixed(1)}} ${{rHy.toFixed(1)}}`);
      document.getElementById("s1-hand-r").setAttribute("cx", rHx.toFixed(1));
      document.getElementById("s1-hand-r").setAttribute("cy", rHy.toFixed(1));

      document.getElementById("s1-code-1").setAttribute("x2", (595 + ((lt * 42) % 50)).toFixed(1));
      document.getElementById("s1-code-2").setAttribute("x2", (590 + (((lt + 0.4) * 36) % 44)).toFixed(1));
      document.getElementById("s1-code-3").setAttribute("x2", (588 + (((lt + 0.8) * 40) % 50)).toFixed(1));

      const d1 = easeOutBack((lt - 1.4) / 0.35), d2 = easeOutBack((lt - 1.65) / 0.35), tbm = easeOutBack((lt - 1.9) / 0.5);
      document.getElementById("s1-tb1").setAttribute("opacity", clamp((lt - 1.4) / 0.2, 0, 1).toFixed(2));
      document.getElementById("s1-tb1").setAttribute("transform", `translate(468,408) scale(${{Math.max(0.01, d1).toFixed(3)}}) translate(-468,-408)`);
      document.getElementById("s1-tb2").setAttribute("opacity", clamp((lt - 1.65) / 0.2, 0, 1).toFixed(2));
      document.getElementById("s1-tb2").setAttribute("transform", `translate(502,368) scale(${{Math.max(0.01, d2).toFixed(3)}}) translate(-502,-368)`);
      document.getElementById("s1-tb-main").setAttribute("opacity", clamp((lt - 1.9) / 0.22, 0, 1).toFixed(2));
      document.getElementById("s1-tb-main").setAttribute("transform", `translate(611,${{(284 + Math.sin(lt * 3.2) * 7).toFixed(1)}}) scale(${{Math.max(0.01, tbm).toFixed(3)}}) translate(-611,-284)`);

      const aiS = easeOutBack((lt - 0.9) / 0.75);
      document.getElementById("s1-ai-card").setAttribute("opacity", clamp((lt - 0.9) / 0.35, 0, 1).toFixed(2));
      document.getElementById("s1-ai-card").setAttribute("transform", `translate(1440,${{(615 + Math.sin(lt * 2.2) * 7).toFixed(1)}}) scale(${{Math.max(0.01, aiS).toFixed(3)}})`);
      document.getElementById("s1-outer-ring").setAttribute("transform", `rotate(${{(lt * 30).toFixed(2)}})`);
      document.getElementById("s1-inner-ring").setAttribute("transform", `rotate(${{(-lt * 20).toFixed(2)}})`);
      document.getElementById("s1-chip").setAttribute("transform", `scale(${{(1 + Math.sin(lt * 4.2) * 0.045).toFixed(3)}})`);

      const p1 = (lt * 0.9) % 1, p2 = (lt * 0.9 + 0.5) % 1;
      document.getElementById("s1-p1").setAttribute("cx", lerp(-58, 0, p1).toFixed(1));
      document.getElementById("s1-p1").setAttribute("cy", lerp(-40, 0, p1).toFixed(1));
      document.getElementById("s1-p2").setAttribute("cx", lerp(60, 0, p2).toFixed(1));
      document.getElementById("s1-p2").setAttribute("cy", lerp(40, 0, p2).toFixed(1));

      const tg1 = easeOutBack((lt - 3.2) / 0.55), tg2 = easeOutBack((lt - 4.4) / 0.55);
      document.getElementById("s1-tag-1").setAttribute("opacity", clamp((lt - 3.2) / 0.25, 0, 1).toFixed(2));
      document.getElementById("s1-tag-1").setAttribute("transform", `translate(-220,${{(-130 + Math.sin(lt * 2.8) * 6).toFixed(1)}}) scale(${{Math.max(0.01, tg1).toFixed(3)}})`);
      document.getElementById("s1-tag-2").setAttribute("opacity", clamp((lt - 4.4) / 0.25, 0, 1).toFixed(2));
      document.getElementById("s1-tag-2").setAttribute("transform", `translate(210,${{(125 + Math.cos(lt * 2.8) * 6).toFixed(1)}}) scale(${{Math.max(0.01, tg2).toFixed(3)}})`);

      const cp = easeOutCubic((lt - 1.3) / 0.7);
      document.getElementById("s1-curve").setAttribute("opacity", (cp * 0.75).toFixed(2));
      document.getElementById("s1-curve").setAttribute("stroke-dashoffset", (-lt * 70).toFixed(1));
      const sp = cubicBezier((lt * 0.55) % 1, {{x:685,y:570}}, {{x:880,y:485}}, {{x:1020,y:685}}, {{x:1235,y:620}});
      document.getElementById("s1-spark").setAttribute("opacity", cp.toFixed(2));
      document.getElementById("s1-spark").setAttribute("cx", sp.x.toFixed(1));
      document.getElementById("s1-spark").setAttribute("cy", sp.y.toFixed(1));
    }}

    function animateScene2(lt) {{
      const hp = easeOutCubic(lt / 0.6);
      const hdr = document.getElementById("s2-header");
      hdr.style.opacity = hp.toFixed(3);
      hdr.style.transform = `translateY(${{lerp(-28, 0, hp).toFixed(1)}}px)`;

      document.getElementById("s2-bg-halo").setAttribute("transform", `rotate(${{(lt * 10).toFixed(2)}} 1290 545)`);
      document.getElementById("s2-upper").setAttribute("transform", `translate(0, ${{(Math.sin(lt * 2.9) * 3.2).toFixed(2)}})`);
      document.getElementById("s2-head").setAttribute("transform", `rotate(${{(Math.sin(lt * 2.1) * 3.5).toFixed(2)}} 420 488)`);
      const ry = blinkRy(lt, [1.8, 5.2, 8.6]);
      document.getElementById("s2-eye-l").setAttribute("ry", ry.toFixed(2));
      document.getElementById("s2-eye-r").setAttribute("ry", ry.toFixed(2));
      document.getElementById("s2-mouth").setAttribute("d", `M 432 455 Q 446 ${{(459 + Math.abs(Math.sin(lt * 11.5)) * 9).toFixed(1)}} 460 455`);

      // Stickman gently sweeps pointer toward digital brain
      const sweep = Math.sin(lt * 2.2) * 22;
      const hx = 578 + Math.cos(lt * 2.2) * 6;
      const hy = 518 + sweep * 0.45;
      const tipX = 775 + Math.cos(lt * 2.2) * 14;
      const tipY = 455 + sweep;
      document.getElementById("s2-arm-r").setAttribute("d", `M 420 532 L 502 ${{(556 + sweep * 0.2).toFixed(1)}} L ${{hx.toFixed(1)}} ${{hy.toFixed(1)}}`);
      document.getElementById("s2-hand-r").setAttribute("cx", hx.toFixed(1));
      document.getElementById("s2-hand-r").setAttribute("cy", hy.toFixed(1));
      document.getElementById("s2-pointer").setAttribute("x1", hx.toFixed(1));
      document.getElementById("s2-pointer").setAttribute("y1", hy.toFixed(1));
      document.getElementById("s2-pointer").setAttribute("x2", tipX.toFixed(1));
      document.getElementById("s2-pointer").setAttribute("y2", tipY.toFixed(1));
      document.getElementById("s2-pointer-tip").setAttribute("cx", tipX.toFixed(1));
      document.getElementById("s2-pointer-tip").setAttribute("cy", tipY.toFixed(1));

      // Digital Brain float & neural signal animations
      const bScale = easeOutBack((lt - 0.15) / 0.7);
      document.getElementById("s2-brain-group").setAttribute(
        "transform",
        `translate(1290, ${{(545 + Math.sin(lt * 2.0) * 7).toFixed(1)}}) scale(${{Math.max(0.01, bScale).toFixed(3)}})`
      );
      document.getElementById("s2-brain-ring").setAttribute("transform", `rotate(${{(lt * 24).toFixed(2)}})`);
      document.getElementById("s2-ai-badge").setAttribute("transform", `scale(${{(1 + Math.sin(lt * 4.5) * 0.055).toFixed(3)}})`);

      const sig1 = (lt * 0.85) % 1;
      document.getElementById("s2-sig-1").setAttribute("cx", lerp(-115, -45, sig1).toFixed(1));
      document.getElementById("s2-sig-1").setAttribute("cy", lerp(-75, -15, sig1).toFixed(1));
      const sig2 = (lt * 0.85 + 0.45) % 1;
      document.getElementById("s2-sig-2").setAttribute("cx", lerp(125, 45, sig2).toFixed(1));
      document.getElementById("s2-sig-2").setAttribute("cy", lerp(35, -15, sig2).toFixed(1));
      const sig3 = (lt * 0.7) % 1;
      document.getElementById("s2-sig-3").setAttribute("cx", lerp(-85, 85, sig3).toFixed(1));

      // Capability pills pop in sequentially matching narration
      const pills = [
        ["s2-pill-1", -310, -145, 2.2],
        ["s2-pill-2",  325, -105, 4.2],
        ["s2-pill-3",  310,  140, 6.2]
      ];
      for (const [id, px, py, delay] of pills) {{
        const ps = easeOutBack((lt - delay) / 0.55);
        const el = document.getElementById(id);
        el.setAttribute("opacity", clamp((lt - delay) / 0.25, 0, 1).toFixed(2));
        el.setAttribute("transform", `translate(${{px}}, ${{(py + Math.sin(lt * 2.7 + delay) * 6).toFixed(1)}}) scale(${{Math.max(0.01, ps).toFixed(3)}})`);
      }}
    }}

    function animateScene3(lt) {{
      const hp = easeOutCubic(lt / 0.55);
      const hdr = document.getElementById("s3-header");
      hdr.style.opacity = hp.toFixed(3);
      hdr.style.transform = `translateY(${{lerp(-24, 0, hp).toFixed(1)}}px)`;

      document.getElementById("s3-upper").setAttribute("transform", `translate(0, ${{(Math.sin(lt * 3.0) * 3.2).toFixed(2)}})`);
      document.getElementById("s3-head").setAttribute("transform", `rotate(${{(Math.sin(lt * 2.2) * 3.2).toFixed(2)}} 320 488)`);
      const ry = blinkRy(lt, [1.6, 5.1, 8.7]);
      document.getElementById("s3-eye-l").setAttribute("ry", ry.toFixed(2));
      document.getElementById("s3-eye-r").setAttribute("ry", ry.toFixed(2));
      document.getElementById("s3-mouth").setAttribute("d", `M 330 454 Q 345 ${{(460 + Math.abs(Math.sin(lt * 11)) * 9).toFixed(1)}} 362 454`);

      const gest = Math.sin(lt * 2.8) * 14;
      document.getElementById("s3-arm-r").setAttribute("d", `M 320 532 L 405 ${{(552 + gest * 0.4).toFixed(1)}} L 478 ${{(505 + gest).toFixed(1)}}`);
      document.getElementById("s3-hand-r").setAttribute("cy", (505 + gest).toFixed(1));

      // Staggered spring entrance of the 4 Real-Life Example cards
      const cards = [
        ["s3-card-1",  860, 415, 0.5],
        ["s3-card-2", 1430, 415, 2.4],
        ["s3-card-3",  860, 690, 4.6],
        ["s3-card-4", 1430, 690, 6.4]
      ];
      for (const [id, cx, cy, delay] of cards) {{
        const cs = easeOutBack((lt - delay) / 0.6);
        const el = document.getElementById(id);
        el.setAttribute("opacity", clamp((lt - delay) / 0.25, 0, 1).toFixed(2));
        el.setAttribute("transform", `translate(${{cx}}, ${{(cy + Math.sin(lt * 2.4 + delay) * 4.5).toFixed(1)}}) scale(${{Math.max(0.01, cs).toFixed(3)}})`);
      }}

      // Micro-animations inside each card icon!
      document.getElementById("s3-wline1").setAttribute("x2", (-14 + ((lt * 32) % 40)).toFixed(1));
      document.getElementById("s3-wline2").setAttribute("x2", (-14 + (((lt + 0.4) * 28) % 34)).toFixed(1));
      document.getElementById("s3-wline3").setAttribute("x2", (-14 + (((lt + 0.8) * 30) % 40)).toFixed(1));
      document.getElementById("s3-trans-badge").setAttribute("transform", `scale(${{(1 + Math.sin(lt * 4.2) * 0.08).toFixed(3)}})`);
      document.getElementById("s3-bulb").setAttribute("transform", `translate(0, ${{(Math.sin(lt * 3.5) * 4).toFixed(1)}})`);
      document.getElementById("s3-health-pulse").setAttribute("transform", `scale(${{(1 + Math.sin(lt * 5.0) * 0.08).toFixed(3)}})`);
      document.getElementById("s3-gear").setAttribute("transform", `translate(36, -34) rotate(${{(lt * 48).toFixed(1)}})`);
    }}

    function animateScene4(lt, dur) {{
      const hp = easeOutCubic(lt / 0.55);
      const hdr = document.getElementById("s4-header");
      hdr.style.opacity = hp.toFixed(3);
      hdr.style.transform = `translateY(${{lerp(-24, 0, hp).toFixed(1)}}px)`;

      document.getElementById("s4-upper").setAttribute("transform", `translate(0, ${{(Math.sin(lt * 3.0) * 3.2).toFixed(2)}})`);
      document.getElementById("s4-head").setAttribute("transform", `rotate(${{(Math.sin(lt * 2.4) * 3.5).toFixed(2)}} 600 488)`);
      const ry = blinkRy(lt, [1.5, 4.9, 8.2]);
      document.getElementById("s4-eye-l").setAttribute("ry", ry.toFixed(2));
      document.getElementById("s4-eye-r").setAttribute("ry", ry.toFixed(2));
      document.getElementById("s4-mouth").setAttribute("d", `M 580 452 Q 600 ${{(462 + Math.abs(Math.sin(lt * 10.5)) * 10).toFixed(1)}} 620 452`);

      // Warm friendly waving hand
      const waveX = 485 + Math.sin(lt * 7.5) * 20;
      const waveY = 415 + Math.cos(lt * 7.5) * 8;
      document.getElementById("s4-wave-arm").setAttribute("d", `M 600 532 L 515 488 L ${{waveX.toFixed(1)}} ${{waveY.toFixed(1)}}`);
      document.getElementById("s4-wave-hand").setAttribute("cx", waveX.toFixed(1));
      document.getElementById("s4-wave-hand").setAttribute("cy", waveY.toFixed(1));

      // Floating friendly AI Bot & Teamwork Plus
      document.getElementById("s4-ai-bot").setAttribute("transform", `translate(865, ${{(535 + Math.sin(lt * 3.2) * 11).toFixed(1)}})`);
      document.getElementById("s4-plus").setAttribute("transform", `translate(736, 465) scale(${{(1 + Math.sin(lt * 4.0) * 0.09).toFixed(3)}})`);

      const scP = easeOutBack((lt - 0.5) / 0.65);
      document.getElementById("s4-summary-card").setAttribute("opacity", clamp((lt - 0.5) / 0.25, 0, 1).toFixed(2));
      document.getElementById("s4-summary-card").setAttribute("transform", `translate(1385, 535) scale(${{Math.max(0.01, scP).toFixed(3)}})`);

      // Smooth BBK Studio outro overlay during final 2.1 seconds
      const outroStart = Math.max(0, dur - 2.1);
      const outroP = easeOutCubic((lt - outroStart) / 0.65);
      document.getElementById("s4-outro-overlay").style.opacity = outroP.toFixed(3);
    }}

    window.renderFrame = function(t) {{
      const progress = clamp(t / TOTAL_DURATION, 0, 1);
      document.getElementById("progress-fill").style.width = `${{(progress * 100).toFixed(3)}}%`;

      // Update active scene layers with smooth transitions
      let currentBadge = SCENES[0].badge;
      for (let i = 0; i < SCENES.length; i++) {{
        const sc = SCENES[i];
        const el = document.getElementById(`scene-${{sc.id}}`);
        const tr = sc.transitionDuration || 0.5;
        const inWindow = (t >= sc.start - 0.001) && (t <= sc.end + tr);

        if (t >= sc.start && t <= sc.end) {{
          currentBadge = sc.badge;
        }}

        if (!inWindow) {{
          el.style.opacity = "0";
          el.style.zIndex = "1";
          continue;
        }}

        const lt = Math.max(0, t - sc.start);
        const dur = sc.end - sc.start;
        let opacity = 1.0;
        let tx = 0.0;
        let scale = 1.0;

        if (i > 0 && lt < tr) {{
          const p = easeInOutSine(lt / tr);
          opacity = p;
          if (sc.transition === "slide_left") tx = lerp(90, 0, p);
          if (sc.transition === "zoom_crossfade") scale = lerp(0.95, 1.0, p);
        }}
        if (i < SCENES.length - 1 && t > sc.end) {{
          const pOut = clamp((t - sc.end) / tr, 0, 1);
          opacity = 1.0 - easeInOutSine(pOut);
        }}

        el.style.opacity = opacity.toFixed(3);
        el.style.zIndex = (t >= sc.start && t <= sc.end) ? "10" : "5";
        el.style.transform = `translateX(${{tx.toFixed(1)}}px) scale(${{scale.toFixed(4)}})`;

        if (sc.type === "intro") animateScene1(lt);
        else if (sc.type === "digital_brain") animateScene2(lt);
        else if (sc.type === "examples") animateScene3(lt);
        else if (sc.type === "conclusion") animateScene4(lt, dur);
      }}

      document.getElementById("scene-chip").textContent = currentBadge;

      // Synchronized Khmer Subtitles (hidden cleanly during final outro card)
      const subBox = document.getElementById("subtitle-box");
      const subText = document.getElementById("subtitle-text");
      const activeSub = SUBTITLES.find((s) => t >= s.start && t <= s.end);
      if (activeSub) {{
        const subIn = easeOutCubic((t - activeSub.start) / 0.16);
        subText.textContent = activeSub.text;
        subBox.style.opacity = subIn.toFixed(3);
        subBox.style.transform = `translateY(${{lerp(10, 0, subIn).toFixed(1)}}px)`;
      }} else {{
        subBox.style.opacity = "0";
      }}
    }};

    window.renderFrame(0);
  </script>
</body>
</html>
"""
