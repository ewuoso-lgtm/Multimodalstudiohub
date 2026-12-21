"""
Multimodal Studio Hub
Run with:  pip install -r requirements.txt  then  streamlit run <this file>

Accounts (sign up, log in, roles, onboarding tutorial) come from auth.py, which must sit in the same folder.

File layout (top to bottom):
  1. Page configuration
  2. Theme and CSS
  3. Placeholder data
  4. Reusable UI components
  5. Page functions (one per sidebar section)
  6. Router and sidebar (main), which calls auth.require_login() before any page is shown
"""

import base64
import html
import json
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import URLError
import io
import re
import time
import zipfile
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

import streamlit as st
import pydeck as pdk
from streamlit_js_eval import get_geolocation
import streamlit.components.v1 as components

import auth  # accounts: sign up, log in, roles, and the onboarding tutorial (auth.py, same folder)
import projects  # collaborative project spaces and share links (projects.py, same folder)

# ---------------------------------------------------------------------------
# 1. PAGE CONFIGURATION
# Must be the first Streamlit call in the script.
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Multimodal Studio Hub",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# 2. THEME AND CSS
# Palette: ink navy (#16213E), cool paper (#F5F7FA), rule gray (#D9E0E7).
# Each modality has its own color; cards use it as a left border so the
# medium of a resource is readable at a glance.
# ---------------------------------------------------------------------------
MODALITY_COLORS = {
    "Written": "#4B3A7A",
    "Visual": "#16807A",
    "Audio": "#B8453A",
    "Video": "#8A3B5E",
    "Interactive": "#3F7D4E",
}

CSS = """
<style>
@keyframes msh-tutor-buddy-glow {
  0%, 100% { box-shadow: 0 0 8px 2px rgba(255, 107, 91, .45); }
  50% { box-shadow: 0 0 18px 6px rgba(255, 107, 91, .75); }
}
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

/* Design tokens: brand palette, 4px-based spacing scale, corner radius */
:root {
  --plum: #2D1E4F; --plum-soft: #4B3A7A; --coral: #FF6B5B; --coral-hover: #FF8274;
  --teal: #1FA39A; --lavender: #F6F3FC; --ink: #1E1533; --muted: #5A5170; --line: #E3DCF3;
  --s2: 8px; --s3: 12px; --s4: 16px; --s5: 24px; --s6: 32px; --s7: 48px; --radius: 14px;
}

/* Page, text, and headings */
.stApp { background: #FFFFFF; color: var(--ink); }
[data-testid="stHeader"] { background: transparent; }
.block-container, [data-testid="stMainBlockContainer"] { max-width: 1120px; padding: var(--s6) var(--s5) var(--s7); }
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"], [data-testid="stCaptionContainer"] { font-family: 'Plus Jakarta Sans', system-ui, sans-serif; }
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li { color: var(--ink); line-height: 1.6; }
[data-testid="stCaptionContainer"] { color: var(--muted); }
h1, h2, h3, h4, h5 { font-family: 'Fraunces', Georgia, serif !important; color: var(--plum); letter-spacing: -0.01em; }
.stApp h1 { font-size: clamp(1.9rem, 1.4rem + 2vw, 2.6rem) !important; font-weight: 700; }
.stApp h2 { font-size: clamp(1.4rem, 1.2rem + 1vw, 1.8rem) !important; margin-top: var(--s5); }
.stApp h3.res-title { font-size: 1.25rem !important; padding: 0 !important; margin: 0 0 var(--s2); }
.lead { color: var(--muted) !important; font-size: 1.05rem; max-width: 70ch; margin-bottom: var(--s5); }

/* Sidebar: lavender, logo, and navigation links */
[data-testid="stSidebar"] { background: var(--lavender); border-right: 1px solid var(--line); }
[data-testid="stSidebar"] .logo-row { display: flex; align-items: center; gap: var(--s3); margin: var(--s2) 0 var(--s5); }
[data-testid="stSidebar"] .logo-image { width: 58px; height: 58px; flex: none; object-fit: cover; border-radius: 12px; border: 1px solid var(--line); }
[data-testid="stSidebar"] .brand { font-family: 'Fraunces', Georgia, serif; font-size: 1.2rem; font-weight: 700; color: var(--plum); line-height: 1.15; }
[data-testid="stSidebar"] .tagline { font-size: .85rem; color: var(--muted); margin-top: 2px; }
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] { gap: 4px; }
[data-testid="stSidebar"] [data-testid="stRadio"] label { width: 100%; padding: 10px 14px; border-radius: 10px; cursor: pointer; }
[data-testid="stSidebar"] [data-testid="stRadio"] label p { font-weight: 600; color: var(--plum); }
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background: #EBE5F8; }
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) { background: var(--plum); }
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p { color: #FFFFFF; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color: var(--muted); }

/* Signed-out login and signup hero */
.auth-hero, .st-key-auth_hero {
  background: linear-gradient(90deg, rgba(22,33,62,.96) 0%, rgba(22,33,62,.84) 42%, rgba(22,33,62,.18) 100%), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/welcome-msh-hero.jpg") center / cover no-repeat;
  min-height: 300px; border-radius: 20px; padding: clamp(24px, 5vw, 56px);
  margin-bottom: var(--s4); border: 1px solid rgba(255,255,255,.24);
  display: flex; flex-direction: column; justify-content: center;
}
.auth-hero .auth-caption { color: #F0ECF8 !important; font-size: .92rem; margin-top: var(--s3); }
.auth-hero p, .st-key-auth_hero p { color: #FFFFFF !important; text-shadow: 0 1px 2px rgba(0,0,0,.28); }
.st-key-auth_hero h1 {
  font-size: clamp(1.8rem, 1.2rem + 2.6vw, 3rem);
  line-height: 1.12; color: #FFFFFF; max-width: 20ch; margin: 0 0 var(--s3);
}
@media (max-width: 640px) {
  .auth-hero, .st-key-auth_hero {
    background-image: linear-gradient(rgba(22,33,62,.86), rgba(22,33,62,.80)), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/welcome-msh-hero.jpg");
    background-position: center; min-height: 250px; padding: 24px;
  }
}

/* Signed-in greeting with weather and Central Time details */
.greeting-bar {
  display: flex; align-items: center; justify-content: space-between; gap: 12px 24px;
  flex-wrap: wrap; margin: 0 0 var(--s4); padding: 14px 18px;
  border-radius: 12px; border: 1px solid #B5E4DF;
  background: #E8F7F5; color: #1E1533; line-height: 1.4;
}
.greeting-title { font-size: 1.08rem; color: #1E1533; }
.greeting-details { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 18px; color: #2D1E4F; font-size: .92rem; }
@media (max-width: 760px) {
  .greeting-bar { align-items: flex-start; flex-direction: column; }
  .greeting-details { gap: 4px 12px; }
}

/* Shared copyright footer */
.site-footer {
  margin-top: clamp(24px, 5vh, 48px);
  padding: 18px 12px;
  border-top: 1px solid rgba(45,30,79,.14);
  color: #665f70;
  font-size: .88rem;
  line-height: 1.5;
  text-align: center;
}
.stApp:has(.welcome-splash) .site-footer {
  border-top-color: rgba(255,255,255,.24);
  color: rgba(255,255,255,.9);
}

/* Hero banner (Home) */
.hero { background: radial-gradient(circle at 88% 16%, rgba(255,107,91,.55), transparent 38%), radial-gradient(circle at 100% 100%, rgba(31,163,154,.45), transparent 34%), var(--plum); border-radius: 20px; padding: clamp(24px, 5vw, 56px); margin-bottom: var(--s4); }
.hero.hero-home, .st-key-home-hero { background: linear-gradient(90deg, rgba(22,33,62,.94) 0%, rgba(22,33,62,.82) 44%, rgba(22,33,62,.16) 100%), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/home-hero.jpg") center / cover no-repeat; min-height: 350px; border: 1px solid rgba(255,255,255,.24); }
.st-key-home-hero { border-radius: 20px; padding: clamp(24px, 5vw, 56px); margin-bottom: var(--s4); display: flex; flex-direction: column; justify-content: center; }
.st-key-home-hero h1 { font-size: clamp(1.8rem, 1.2rem + 2.6vw, 3rem); line-height: 1.12; color: #FFFFFF; max-width: 20ch; margin: 0 0 var(--s3); }
.st-key-home-hero p { color: #E6DFF5; font-size: 1.05rem; max-width: 56ch; margin: 0; }
@media (max-width: 640px) {
  .hero.hero-home, .st-key-home-hero { background-image: linear-gradient(rgba(22,33,62,.82), rgba(22,33,62,.74)), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/home-hero.jpg"); background-position: center; min-height: 0; }
  .st-key-home-hero { border-radius: 16px; padding: 24px; }
}

/* Reveal the welcome hero after a real two-second client-side delay. */
@keyframes welcome-hero-reveal {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}
.stApp:has(.welcome-splash) .welcome-splash {
  animation: welcome-hero-reveal .35s ease both;
}
@media (prefers-reduced-motion: reduce) {
  .stApp:has(.welcome-splash) .welcome-splash { animation: none; }
}

/* Swivel the welcome video into place when Streamlit renders it. */
@keyframes video-swivel-land {
  0% {
    opacity: 0;
    transform: perspective(1100px) rotateY(-540deg) rotateX(14deg) translateY(-36px) scale(.78);
  }
  72% {
    opacity: 1;
    transform: perspective(1100px) rotateY(12deg) rotateX(-2deg) translateY(4px) scale(1.02);
  }
  100% {
    opacity: 1;
    transform: perspective(1100px) rotateY(0) rotateX(0) translateY(0) scale(1);
  }
}
.stApp:has(.welcome-splash) [data-testid="stVideo"] {
  transform-origin: center;
  animation: video-swivel-land 1.8s cubic-bezier(.2, .8, .2, 1) both;
}
@media (prefers-reduced-motion: reduce) {
  .stApp:has(.welcome-splash) [data-testid="stVideo"] { animation: none; }
}

/* Welcome splash: keep the About image behind the title, video, and Begin Here button. */
.stApp:has(.welcome-splash) [data-testid="stAppViewContainer"] {
  background: linear-gradient(90deg, rgba(10,16,31,.405) 0%, rgba(10,16,31,.288) 30%, rgba(10,16,31,.063) 100%), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/about-page-hero.jpg") center / cover no-repeat fixed;
}
.stApp:has(.welcome-splash) [data-testid="stMain"],
.stApp:has(.welcome-splash) [data-testid="stHeader"] { background: transparent; }
.stApp:has(.welcome-splash) [data-testid="stMainBlockContainer"] { min-height: 100vh; background: transparent; }
@media (max-width: 640px) {
  .stApp:has(.welcome-splash) [data-testid="stAppViewContainer"] {
    background-image: linear-gradient(rgba(10,16,31,.351), rgba(10,16,31,.351)), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/about-page-hero.jpg");
    background-position: center;
    background-attachment: scroll;
  }
}
.hero.search-resources-hero, .st-key-search-resources-hero { background: linear-gradient(90deg, rgba(22,33,62,.94) 0%, rgba(22,33,62,.82) 44%, rgba(22,33,62,.16) 100%), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/search-resources-hero.jpg") center / cover no-repeat; min-height: 300px; border: 1px solid rgba(255,255,255,.24); }
@media (max-width: 640px) {
  .hero.search-resources-hero, .st-key-search-resources-hero { background-image: linear-gradient(rgba(22,33,62,.82), rgba(22,33,62,.74)), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/search-resources-hero.jpg"); background-position: center; min-height: 0; }
}
.hero.browse-exemplars-hero, .st-key-browse-exemplars-hero { background: linear-gradient(90deg, rgba(22,33,62,.94) 0%, rgba(22,33,62,.82) 44%, rgba(22,33,62,.16) 100%), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/browse-exemplars-hero.jpg") center / cover no-repeat; min-height: 300px; border: 1px solid rgba(255,255,255,.24); }
@media (max-width: 640px) {
  .hero.browse-exemplars-hero, .st-key-browse-exemplars-hero { background-image: linear-gradient(rgba(22,33,62,.82), rgba(22,33,62,.74)), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/browse-exemplars-hero.jpg"); background-position: center; min-height: 0; }
}
.hero.lesson-plans-hero, .st-key-lesson-plans-hero { background: linear-gradient(90deg, rgba(22,33,62,.94) 0%, rgba(22,33,62,.82) 44%, rgba(22,33,62,.16) 100%), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/lesson-plans-hero.jpg") center / cover no-repeat; min-height: 300px; border: 1px solid rgba(255,255,255,.24); }
@media (max-width: 640px) {
  .hero.lesson-plans-hero, .st-key-lesson-plans-hero { background-image: linear-gradient(rgba(22,33,62,.82), rgba(22,33,62,.74)), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/lesson-plans-hero.jpg"); background-position: center; min-height: 0; }
}
.hero.rubrics-hero, .st-key-rubrics-hero { background: linear-gradient(90deg, rgba(22,33,62,.94) 0%, rgba(22,33,62,.82) 44%, rgba(22,33,62,.16) 100%), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/rubrics-hero.jpg") center / cover no-repeat; min-height: 300px; border: 1px solid rgba(255,255,255,.24); }
@media (max-width: 640px) {
  .hero.rubrics-hero, .st-key-rubrics-hero { background-image: linear-gradient(rgba(22,33,62,.82), rgba(22,33,62,.74)), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/rubrics-hero.jpg"); background-position: center; min-height: 0; }
}
.hero.project-space-hero, .st-key-project-space-hero {
  background: linear-gradient(90deg, rgba(22,33,62,.94) 0%, rgba(22,33,62,.82) 44%, rgba(22,33,62,.16) 100%), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/project-space-hero.jpg?v=4fc5044") center / cover no-repeat;
  min-height: 300px; border: 1px solid rgba(255,255,255,.24);
}
@media (max-width: 640px) {
  .hero.project-space-hero, .st-key-project-space-hero {
    background-image: linear-gradient(rgba(22,33,62,.82), rgba(22,33,62,.74)), url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/project-space-hero.jpg?v=4fc5044");
    background-position: center; min-height: 0;
  }
}
.stApp h1.hero-title { font-size: clamp(1.8rem, 1.2rem + 2.6vw, 3rem) !important; line-height: 1.12; color: #FFFFFF !important; max-width: 20ch; margin: 0 0 var(--s3); padding: 0; }
.hero p { color: #E6DFF5 !important; font-size: 1.05rem; max-width: 56ch; margin: 0; }
.st-key-search-resources-hero, .st-key-browse-exemplars-hero,
.st-key-lesson-plans-hero, .st-key-rubrics-hero, .st-key-project-space-hero {
  border-radius: 20px; padding: clamp(24px, 5vw, 56px); margin-bottom: var(--s4);
  display: flex; flex-direction: column; justify-content: center;
}
.st-key-project-space-hero h1 {
  font-size: clamp(1.8rem, 1.2rem + 2.6vw, 3rem) !important; line-height: 1.12;
  color: #FFFFFF !important; max-width: 20ch; margin: 0 0 var(--s3); padding: 0;
}
.st-key-project-space-hero p {
  color: #E6DFF5 !important; font-size: 1.05rem; max-width: 56ch; margin: 0;
}
.st-key-search-resources-hero h1, .st-key-browse-exemplars-hero h1,
.st-key-lesson-plans-hero h1, .st-key-rubrics-hero h1 {
  font-size: clamp(1.8rem, 1.2rem + 2.6vw, 3rem); line-height: 1.12;
  color: #fff; max-width: 20ch; margin: 0 0 var(--s3);
}
.st-key-search-resources-hero p, .st-key-browse-exemplars-hero p,
.st-key-lesson-plans-hero p, .st-key-rubrics-hero p {
  color: #E6DFF5; font-size: 1.05rem; max-width: 56ch; margin: 0;
}
.chips { display: flex; flex-wrap: wrap; gap: var(--s3); margin-top: var(--s5); }
.chip { background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.3); border-radius: 12px; padding: var(--s2) var(--s4); color: #FFFFFF; font-size: .95rem; }
.chip b { font-family: 'Fraunces', Georgia, serif; font-size: 1.5rem; margin-right: var(--s2); }

/* Cards and panels (keyed containers) */
[class*="st-key-card_"] { background: var(--lavender) !important; border: 1px solid var(--line) !important; border-radius: var(--radius) !important; padding: var(--s5) !important; gap: var(--s3) !important; box-shadow: 0 1px 2px rgba(45,30,79,.06), 0 6px 18px rgba(45,30,79,.05); transition: box-shadow .15s ease; }
[class*="st-key-card_"]:hover { box-shadow: 0 2px 4px rgba(45,30,79,.08), 0 10px 24px rgba(45,30,79,.1); }
[class*="st-key-panel_"] { background: var(--lavender) !important; border: 1px solid var(--line) !important; border-radius: var(--radius) !important; padding: var(--s5) !important; }
@media (prefers-reduced-motion: reduce) { [class*="st-key-card_"] { transition: none; } }

/* Badges, pills, thumbnails */
.badge { display: inline-block; color: #FFFFFF; border-radius: 999px; padding: 3px 12px; font-size: .85rem; font-weight: 600; }
.badge.success { background: var(--teal); color: var(--plum); }
.badge.recommendation-label {
  background: var(--lavender); color: var(--plum);
  font-family: 'Fraunces', Georgia, serif; font-size: 1.45rem;
  font-weight: 700; line-height: 1.2; padding: 6px 14px 6px 0;
}
.pill { display: inline-block; background: #FFFFFF; border: 1px solid var(--line); color: var(--plum); border-radius: 999px; padding: 2px 12px; font-size: .85rem; margin: 0 var(--s2) var(--s2) 0; }
.thumb { aspect-ratio: 16 / 9; border-radius: 10px; display: flex; flex-direction: column; align-items: center; justify-content: center; color: #FFFFFF; text-align: center; }
.thumb b { font-family: 'Fraunces', Georgia, serif; font-size: 1.5rem; }
.thumb span { font-size: .85rem; }

/* Buttons: coral for primary actions, plum outline for secondary */
[data-testid="stBaseButton-primary"] { background: var(--coral) !important; border: 2px solid var(--coral) !important; border-radius: 999px !important; font-weight: 700; }
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primary"] p { color: var(--plum) !important; }
[data-testid="stBaseButton-primary"]:hover { background: var(--coral-hover) !important; border-color: var(--coral-hover) !important; }
[data-testid="stBaseButton-secondary"], [data-testid^="stBaseLinkButton"] { background: #FFFFFF !important; border: 2px solid var(--plum) !important; border-radius: 999px !important; font-weight: 600; }
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondary"] p, [data-testid^="stBaseLinkButton"], [data-testid^="stBaseLinkButton"] p { color: var(--plum) !important; }
[data-testid="stBaseButton-secondary"]:hover, [data-testid^="stBaseLinkButton"]:hover { background: var(--plum) !important; }
[data-testid="stBaseButton-secondary"]:hover p, [data-testid^="stBaseLinkButton"]:hover p { color: #FFFFFF !important; }

/* Inputs, labels, expanders */
[data-testid="stWidgetLabel"] p { font-weight: 600; color: var(--plum); }
[data-baseweb="input"], [data-baseweb="select"] > div { background: #FFFFFF; border-radius: 10px; border-color: #CFC5E8; }
[data-testid="stExpander"] { background: #FFFFFF; border: 1px solid var(--line); border-radius: 10px; }
[data-testid="stExpander"] summary { font-weight: 600; color: var(--plum); }

/* Notices: coral for alerts and empty states, teal for success */
.notice { border-radius: 12px; padding: var(--s4) var(--s5); margin: var(--s3) 0; background: #FFF1EF; border: 1px solid #FFC9C2; border-left: 6px solid var(--coral); color: var(--ink); line-height: 1.55; }
.notice.success { background: #E8F7F5; border-color: #B5E4DF; border-left-color: var(--teal); }

/* Show a hand cursor on interactive controls; keep the default cursor over ordinary text */
.stApp button, .stApp a, .stApp [role="button"], .stApp input[type="checkbox"],
.stApp input[type="radio"], .stApp select, .stApp summary { cursor: pointer !important; }

/* Sidebar brand card and vertical page navigation */
[data-testid="stSidebar"] .st-key-sidebar_brand {
    background: #EBE5F8;
    border: 1px solid #D8CDEE;
    border-left: 4px solid var(--coral);
    border-radius: 14px;
    padding: 12px;
    margin: 4px 0 20px;
    box-shadow: 0 4px 12px rgba(45,30,79,.08);
}
[data-testid="stSidebar"] .st-key-sidebar_brand img {
    border-radius: 10px;
    border: 1px solid rgba(45,30,79,.14);
}
[data-testid="stSidebar"] .sidebar-section-heading {
    font-family: 'Fraunces', Georgia, serif;
    font-size: 1.05rem;
    font-weight: 700;
    color: var(--plum);
    margin: 12px 0 6px;
}
@keyframes browse-hub-coral-glow {
    0%, 100% { text-shadow: 0 0 0 rgba(255, 107, 91, 0); }
    50% { text-shadow: 0 0 7px rgba(255, 107, 91, .65); }
}
[data-testid="stSidebar"] .browse-hub-heading {
    font-size: 1.26rem;
    animation: browse-hub-coral-glow 1.8s ease-in-out infinite;
}
@media (prefers-reduced-motion: reduce) {
    [data-testid="stSidebar"] .browse-hub-heading {
        animation: none;
        text-shadow: 0 0 4px rgba(255, 107, 91, .4);
    }
}
/* Horizontal fallback navigation above page content */
.st-key-top_nav_panel [data-testid="stExpander"] summary,
.st-key-top_nav_panel [data-testid="stExpander"] summary [data-testid="stMarkdownContainer"] p {
    font-family: 'Fraunces', Georgia, serif;
    font-weight: 800 !important;
    color: var(--plum);
}
.st-key-top_nav [role="radiogroup"] {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
}
.st-key-top_nav [role="radiogroup"] label {
    width: auto;
    min-height: 2.7rem;
    padding: 7px 12px;
    border: 1px solid #D8CDEE;
    border-radius: 999px;
    background: #FFFFFF;
    cursor: pointer;
}
.st-key-top_nav [role="radiogroup"] label p {
    color: var(--plum);
    font-size: .95rem !important;
    line-height: 1.2;
    font-weight: 650 !important;
    white-space: nowrap;
}
.st-key-top_nav [role="radiogroup"] label:has(input:checked) {
    background: var(--plum);
    border-color: var(--plum);
}
.st-key-top_nav [role="radiogroup"] label:has(input:checked) p {
    color: #FFFFFF !important;
}
@media (max-width: 640px) {
    .st-key-top_nav [role="radiogroup"] { gap: 4px; }
    .st-key-top_nav [role="radiogroup"] label { padding: 6px 9px; }
    .st-key-top_nav [role="radiogroup"] label p { font-size: .85rem !important; }
}

[data-testid="stSidebar"] .st-key-nav [role="radiogroup"] {
    display: flex;
    flex-direction: column;
    gap: 3px;
    border: 0;
}
[data-testid="stSidebar"] .st-key-nav [role="radiogroup"] label {
    border: 0;
    border-left: 4px solid transparent;
    border-radius: 9px;
    padding: 8px 10px;
}
[data-testid="stSidebar"] .st-key-nav [role="radiogroup"] label p {
    font-size: 1.2rem !important;
    line-height: 1.15;
    font-weight: 650 !important;
}
[data-testid="stSidebar"] .st-key-nav [role="radiogroup"] label {
    padding: 8px 10px;
}
[data-testid="stSidebar"] .st-key-nav [role="radiogroup"] label:has(input:checked) {
    background: var(--plum) !important;
    border-left-color: var(--coral) !important;
}
[data-testid="stSidebar"] .st-key-nav [role="radiogroup"] label:has(input:checked) p {
    color: #FFFFFF !important;
    font-weight: 700 !important;
}
[data-testid="stSidebar"] .st-key-account_profile_card {
    background: #FFFFFF;
    border: 1px solid var(--line);
    border-left: 4px solid var(--teal);
    border-radius: 12px;
    padding: 12px;
    box-shadow: 0 4px 12px rgba(45,30,79,.06);
}

/* Visible keyboard focus */
.stApp button:focus-visible, .stApp input:focus-visible, .stApp a:focus-visible, .stApp [role="combobox"]:focus-visible, .stApp summary:focus-visible, .stApp label:has(input:focus-visible) { outline: 3px solid var(--plum) !important; outline-offset: 3px; }

/* Rubric table */
.table-wrap { overflow-x: auto; border: 1px solid var(--line); border-radius: 12px; }
table.rubric { border-collapse: collapse; width: 100%; font-size: .92rem; min-width: 640px; }
table.rubric th { background: var(--plum); color: #FFFFFF; text-align: left; padding: var(--s3) var(--s4); font-weight: 600; }
table.rubric td { border-top: 1px solid var(--line); padding: var(--s3) var(--s4); vertical-align: top; color: var(--ink); background: #FFFFFF; }
table.rubric th.crit { background: var(--lavender); color: var(--plum); border-top: 1px solid var(--line); }

/* Small screens: tighter page padding and smaller hero details */
@media (max-width: 640px) {
  .block-container, [data-testid="stMainBlockContainer"] { padding: var(--s4) var(--s4) var(--s6); }
  .hero { border-radius: 16px; }
  .st-key-search-resources-hero, .st-key-browse-exemplars-hero,
  .st-key-lesson-plans-hero, .st-key-rubrics-hero { border-radius: 16px; padding: 24px; }
  .chip b { font-size: 1.25rem; }
}
@keyframes begin-here-pulse {
  0%, 100% { filter: brightness(1); box-shadow: 0 0 0 0 rgba(255,107,91,0); }
  50% { filter: brightness(1.14); box-shadow: 0 0 0 7px rgba(255,107,91,.24); }
}
.st-key-welcome_begin [data-testid="stBaseButton-primary"] {
  animation: begin-here-pulse 1.5s ease-in-out infinite;
}
@media (prefers-reduced-motion: reduce) {
  .st-key-welcome_begin [data-testid="stBaseButton-primary"] { animation: none; }
}

</style>
"""

# ---------------------------------------------------------------------------
# 3. PLACEHOLDER DATA
# Plain Python structures. Replace with CSV, a database, or an API later.
# ---------------------------------------------------------------------------
COURSES = ["Composition I", "Intro to Communication", "Public Speaking"]

RESOURCES = [
    {"title": "Podcast planning template", "featured": True, "genre": "Podcast", "modality": "Audio", "format": "Template", "course": "Public Speaking",
     "description": "A one-page planner for episode purpose, segment order, scripting, and sound cues.",
     "tags": ["planning", "scripting", "audio"],
     "includes": ["Episode purpose statement", "Segment-by-segment script table", "Sound cue log"],
     "classroom_use": "Hand out before recording so students plan structure before opening audio software."},
    {"title": "Recording clean audio on a phone", "genre": "Podcast", "modality": "Audio", "format": "Guide", "course": "Intro to Communication",
     "description": "Practical steps for quiet spaces, microphone distance, and basic editing with free software.",
     "tags": ["recording", "equipment", "editing"],
     "includes": ["Room and mic checklist", "Three-step edit workflow", "Export settings"],
     "classroom_use": "Use in a 20-minute lab session so every group records a test clip."},
    {"title": "Infographic design checklist", "genre": "Infographic", "modality": "Visual", "format": "Checklist", "course": "Intro to Communication",
     "description": "Covers visual hierarchy, color contrast, data labeling, and source notes.",
     "tags": ["design", "hierarchy", "contrast"],
     "includes": ["Twelve-point self-check", "Contrast and type-size reminders"],
     "classroom_use": "Students check their own draft, then swap with a peer for a second review."},
    {"title": "Choosing charts for a claim", "genre": "Infographic", "modality": "Visual", "format": "Guide", "course": "Composition I",
     "description": "Matches common claims (trend, comparison, share of a whole) to chart types and shows what to avoid.",
     "tags": ["data", "charts", "evidence"],
     "includes": ["Claim-to-chart table", "Three before-and-after examples"],
     "classroom_use": "Pair with a short dataset and ask students to defend one chart choice in writing."},
    {"title": "Storyboarding a two-minute video essay", "featured": True, "genre": "Video essay", "modality": "Video", "format": "Guide", "course": "Composition I",
     "description": "Walks through shot lists, voiceover timing, and revision checkpoints.",
     "tags": ["storyboard", "video", "revision"],
     "includes": ["Storyboard grid", "Shot list template", "Two revision checkpoints"],
     "classroom_use": "Assign the storyboard as a graded draft before any footage is collected."},
    {"title": "Voiceover and pacing practice", "genre": "Video essay", "modality": "Video", "format": "Activity", "course": "Public Speaking",
     "description": "Short drills for pacing, emphasis, and pauses when reading a script aloud over images.",
     "tags": ["voiceover", "timing", "delivery"],
     "includes": ["Three practice passages", "Self-evaluation prompts"],
     "classroom_use": "Run in pairs during class; students record once and revise once."},
    {"title": "Building a photo essay sequence", "genre": "Photo essay", "modality": "Visual", "format": "Guide", "course": "Composition I",
     "description": "Shows how to order images and write captions so each frame adds to one central claim.",
     "tags": ["sequencing", "captions", "images"],
     "includes": ["Sequencing exercise", "Caption-writing prompts"],
     "classroom_use": "Have students rearrange a shuffled set of images and explain the new order."},
    {"title": "Interactive timeline starter", "genre": "Interactive timeline", "modality": "Interactive", "format": "Tool", "course": "Intro to Communication",
     "description": "A no-code timeline students can adapt to tell a research story with images and short text.",
     "tags": ["timeline", "web", "storytelling"],
     "includes": ["Starter template", "Setup instructions"],
     "classroom_use": "Good for a final project where students trace how an issue changed over time."},
    {"title": "Writing alt text and captions", "featured": True, "genre": "Cross-genre", "modality": "Visual", "format": "Guide", "course": "All courses",
     "description": "A short practice set for describing images and video so projects are accessible.",
     "tags": ["accessibility", "alt text", "captions"],
     "includes": ["Alt text do and don't list", "Five practice images"],
     "classroom_use": "Require alt text and captions as a line item on every multimodal rubric."},
    {"title": "Citing images, audio, and AI tools", "genre": "Cross-genre", "modality": "Written", "format": "Reference", "course": "All courses",
     "description": "Sample citations and disclosure statements for multimodal work.",
     "tags": ["citation", "AI policy", "attribution"],
     "includes": ["Citation patterns for images, audio, and video", "Sample AI disclosure statement"],
     "classroom_use": "Attach to the assignment sheet so expectations are clear before work begins."},
]

READING_RECOMMENDATIONS = [
    {
        "title": "Books and Articles",
        "description": "Recommended books and selected articles about multimodal teaching and learning.",
        "tags": ["books", "articles", "research"],
        "documents": [
            {"title": "Books", "pdf": "assets/recommendations/books.pdf"},
            {"title": "Articles", "pdf": "assets/recommendations/articles.pdf"},
        ],
    },
    {
        "title": "Videos",
        "description": "Recommended videos for exploring multimodal ideas and practices.",
        "tags": ["videos", "media"],
        "documents": [
            {"title": "Videos", "pdf": "assets/recommendations/videos.pdf"},
        ],
    },
]

# Genres for the filter menu are built from the data, so new genres appear automatically
GENRES = sorted({r["genre"] for r in RESOURCES})

# Keywords shown as one-click suggestions (each returns at least one result)
SUGGESTED_KEYWORDS = ["podcast", "storyboard", "accessibility", "data", "citation", "timeline"]

# How many past searches to remember per browser session
MAX_HISTORY = 5

# Exemplar genres and their colors (white text on each color meets contrast guidelines)
EXEMPLAR_GENRE_COLORS = {
    "Comics": "#B45309",
    "Digital Story": "#6B4E9B",
    "Infographic": "#16807A",
    "Podcast": "#B8453A",
    "Poster": "#3F7D4E",
    "Video Essay": "#8A3B5E",
    "Website": "#4B3A7A",
    "Newsletter": "#556B83",
}
EXEMPLAR_GENRES = list(EXEMPLAR_GENRE_COLORS)
SORT_OPTIONS = ["Genre (A to Z)", "Genre (Z to A)", "Title (A to Z)"]

# Each exemplar: title, genre, modality (feeds the Home strip), course, description,
# objectives, and a link (placeholder URLs; replace with real project links)
EXEMPLARS = [
    {"title": "Neighborhood Food Pantry Guide", "genre": "Website", "modality": "Interactive", "course": "Composition I",
     "description": "A three-page site that helps first-year students find campus and community food resources.",
     "objectives": ["Organize information with clear navigation", "Write concise web copy for a specific audience", "Apply basic accessibility practices such as alt text"],
     "url": "https://example.com/exemplars/food-pantry-guide"},
    {"title": "Study Abroad Stories Portfolio", "genre": "Website", "modality": "Interactive", "course": "Intro to Communication",
     "description": "A portfolio site that combines reflective writing, photographs, and a simple map.",
     "objectives": ["Design a cohesive visual identity", "Connect text and images to support a reflection", "Credit sources and image permissions"],
     "url": "https://example.com/exemplars/study-abroad-portfolio"},
    {"title": "Sleep and Study: A Three-Part Podcast", "genre": "Podcast", "modality": "Audio", "course": "Intro to Communication",
     "description": "Interviews and narration explaining how sleep affects exam performance.",
     "objectives": ["Structure an argument across several episodes", "Use music and pauses to guide listeners", "Cite expert sources aloud"],
     "url": "https://example.com/exemplars/sleep-and-study"},
    {"title": "Voices of the Library: Interview Episode", "genre": "Podcast", "modality": "Audio", "course": "Public Speaking",
     "description": "A ten-minute interview episode with an introduction, two guests, and a closing summary.",
     "objectives": ["Plan open-ended interview questions", "Control pacing and pauses when speaking", "Edit audio for clarity"],
     "url": "https://example.com/exemplars/voices-of-the-library"},
    {"title": "My First Day Teaching: A Digital Story", "genre": "Digital Story", "modality": "Video", "course": "Composition I",
     "description": "A three-minute narrated story told with personal photographs and a music bed.",
     "objectives": ["Shape a narrative arc with a clear turning point", "Pair voice and images so each adds meaning", "Reflect on purpose and audience"],
     "url": "https://example.com/exemplars/first-day-teaching"},
    {"title": "Why Libraries Still Matter", "genre": "Video Essay", "modality": "Video", "course": "Composition I",
     "description": "A two-minute essay combining archival images, voiceover, and on-screen text.",
     "objectives": ["State a claim in the opening thirty seconds", "Synchronize voiceover with visual evidence", "Show sources on screen"],
     "url": "https://example.com/exemplars/why-libraries-matter"},
    {"title": "Transit Funding at a Glance", "genre": "Infographic", "modality": "Visual", "course": "Intro to Communication",
     "description": "A one-page infographic that pairs three annotated charts with a short call to action.",
     "objectives": ["Choose chart types that fit each claim", "Build a visual hierarchy that guides the eye", "Label data and sources clearly"],
     "url": "https://example.com/exemplars/transit-funding"},
    {"title": "Citing Sources: A Four-Page Comic", "genre": "Comics", "modality": "Visual", "course": "Composition I",
     "description": "A comic that explains paraphrase, quotation, and citation to new college students.",
     "objectives": ["Translate an abstract concept into sequential images", "Balance text and image within each panel", "Revise for clarity using peer feedback"],
     "url": "https://example.com/exemplars/citing-sources-comic"},
    {"title": "Campus Recycling Research Poster", "genre": "Poster", "modality": "Visual", "course": "Public Speaking",
     "description": "A conference-style poster that summarizes a small observation study of campus recycling bins.",
     "objectives": ["Summarize research in a clear visual hierarchy", "Choose type and color that read from a distance", "Present findings in a two-minute talk"],
     "url": "https://example.com/exemplars/recycling-poster"},
]

# Lesson plans. duration_min is a number so the Estimated time filter can group plans into ranges;
# timeline entries are (minutes, activity) and should add up to duration_min.
# Lesson plans. duration_min is a number so the Estimated time filter can group plans into ranges;
# timeline entries are (minutes, activity) and should add up to duration_min.
COURSE_LEVELS = ["100-level", "200-level", "300-level and above"]
TIME_BUCKETS = {
    "Up to 30 minutes": (0, 30),
    "31 to 60 minutes": (31, 60),
    "More than 60 minutes": (61, 10_000),
}

LESSON_PLANS = [
    {"id": "podcast-essay-to-audio", "title": "From Essay to Podcast: Translating an Argument", "genre": "Podcast",
     "level": "100-level", "duration_min": 75,
     "description": "Students compare print and audio versions of one claim, then script a 60-second segment.",
     "objectives": ["Identify what changes when an argument moves from page to audio", "Draft a 60-second script from an essay paragraph"],
     "materials": ["Sample audio clip", "Script template", "Peer feedback form"],
     "prep": "Choose a short audio argument and print the matching transcript.",
     "timeline": [(10, "Warm-up: listen to a short audio argument"), (20, "Compare print and audio versions of one claim"),
                  (30, "Script a 60-second segment in pairs"), (15, "Read aloud and give peer feedback")],
     "assessment": "Collect the scripts and check that each keeps the claim while adapting the delivery for listeners."},
    {"id": "infographic-audience-workshop", "title": "Designing for Audience: Infographic Workshop", "genre": "Infographic",
     "level": "100-level", "duration_min": 50,
     "description": "A hands-on workshop on visual hierarchy, using a design checklist to revise a first draft.",
     "objectives": ["Choose a visual hierarchy for a specific audience", "Revise a draft using a design checklist"],
     "materials": ["Infographic design checklist", "Sticky notes", "Shared slide template"],
     "prep": "Print two contrasting infographics and load the slide template.",
     "timeline": [(10, "Review two contrasting infographics"), (25, "Sketch and build a draft"), (15, "Gallery walk with the checklist")],
     "assessment": "Ask each student to name one change they made and the checklist item that prompted it."},
    {"id": "video-essay-storyboard", "title": "Storyboarding a Video Essay", "genre": "Video Essay",
     "level": "200-level", "duration_min": 90,
     "description": "Students move from a claim to a shot list and storyboard before collecting any footage.",
     "objectives": ["State a claim and plan evidence across images, voiceover, and text", "Use a revision checkpoint to improve a storyboard"],
     "materials": ["Storyboard grid", "Shot list template", "Model video essay"],
     "prep": "Pick a model essay under three minutes and cue it to the opening.",
     "timeline": [(15, "Review a model essay and name its moves"), (30, "Write the claim and a shot list"),
                  (30, "Storyboard in groups"), (15, "Peer review at the revision checkpoint")],
     "assessment": "Grade the storyboard as a draft: claim, evidence plan, and source notes."},
    {"id": "website-portfolio-build", "title": "Building a Simple Portfolio Website", "genre": "Website",
     "level": "200-level", "duration_min": 120,
     "description": "A studio session that takes students from a site map to a first working page.",
     "objectives": ["Plan navigation that serves a defined audience", "Build and test one accessible page"],
     "materials": ["Website builder accounts", "Site map template", "Accessibility checklist"],
     "prep": "Confirm every student can log in to the website builder before class.",
     "timeline": [(20, "Tour two model sites and list navigation choices"), (40, "Sketch the site map and page layouts"),
                  (40, "Build a first page in the website builder"), (20, "Test with a classmate using only a keyboard")],
     "assessment": "Review the first page against the accessibility checklist."},
    {"id": "comics-explain-a-concept", "title": "Explaining a Concept in Comic Form", "genre": "Comics",
     "level": "100-level", "duration_min": 45,
     "description": "Students thumbnail a four-panel comic that explains one idea from the course.",
     "objectives": ["Translate an abstract concept into sequential images", "Balance text and image within each panel"],
     "materials": ["Four-panel thumbnail sheet", "Model explanatory comic"],
     "prep": "Prepare a short list of course concepts that students can choose from.",
     "timeline": [(10, "Read a one-page explanatory comic"), (25, "Thumbnail a four-panel explanation"), (10, "Swap and give feedback")],
     "assessment": "Check whether a classmate can restate the concept after reading the thumbnails."},
    {"id": "digital-story-turning-point", "title": "Finding the Turning Point in a Digital Story", "genre": "Digital Story",
     "level": "100-level", "duration_min": 25,
     "description": "A short mini-lesson that helps students find the moment their story turns.",
     "objectives": ["Identify the turning point in a personal narrative", "Choose three images that support it"],
     "materials": ["One-minute sample story", "Freewriting prompt"],
     "prep": "Queue the sample story and share the freewriting prompt.",
     "timeline": [(5, "Listen to a one-minute story"), (10, "Freewrite the turning point"), (10, "Pair share and choose three images")],
     "assessment": "Collect the freewrite and the three-image list as an exit ticket."},
    {"id": "ai-disclosure-multimodal", "title": "Responsible AI Use in Multimodal Projects", "genre": "Cross-genre",
     "level": "200-level", "duration_min": 50,
     "description": "Students apply the course AI policy to sample projects and write a disclosure statement.",
     "objectives": ["Explain the course AI policy in their own words", "Write a disclosure statement for a project"],
     "materials": ["Course AI policy", "Scenario cards"],
     "prep": "Print the course AI policy and prepare four scenario cards.",
     "timeline": [(10, "Discuss scenarios: allowed, allowed with disclosure, not allowed"), (25, "Annotate a sample project"), (15, "Draft a disclosure statement")],
     "assessment": "Read the disclosure statements for accuracy and specificity."},
    {"id": "poster-research-studio", "title": "Research Poster Studio", "genre": "Poster",
     "level": "300-level and above", "duration_min": 60,
     "description": "Students plan a conference-style poster and rehearse a two-minute talk.",
     "objectives": ["Summarize research in a clear visual hierarchy", "Present findings in a two-minute talk"],
     "materials": ["Poster layout template", "Two sample posters", "Timer"],
     "prep": "Bring two printed posters, one strong and one cluttered, for comparison.",
     "timeline": [(10, "Study two posters for hierarchy"), (30, "Draft a layout with headline, figure, and takeaway"), (20, "Two-minute practice talks in pairs")],
     "assessment": "Use a short checklist during the practice talks: claim, evidence, and timing."},
]
LESSON_GENRES = [
    "Website",
    "Infographic",
    "Comics",
    "Podcast",
    "Cross-genre",
    "Video Essay",
    "Poster",
    "Digital Story",
    "Newsletter",
]
LESSON_CATEGORY_DESCRIPTIONS = {
    "Website": "Plan lessons that help students organize ideas and build useful, accessible websites.",
    "Infographic": "Plan lessons for shaping information and data into clear visual explanations.",
    "Comics": "Plan lessons for translating concepts and stories into sequential visual narratives.",
    "Podcast": "Plan lessons for creating audio stories, interviews, and arguments.",
    "Cross-genre": "Plan lessons that apply across multimodal formats, including responsible use of tools and sources.",
    "Video Essay": "Plan lessons for developing arguments through narration, images, and video.",
    "Poster": "Plan lessons for communicating research and ideas through visual presentation.",
    "Digital Story": "Plan lessons for combining personal narratives with images, sound, and video.",
    "Newsletter": "Plan lessons for writing and designing newsletters for a specific audience.",
}

# Performance levels: each level earns a share of a criterion's maximum points.
# Criterion maximums are multiples of 5 so every cell works out to a whole number.
PERFORMANCE_LEVELS = [("Exemplary", 1.0), ("Proficient", 0.8), ("Developing", 0.6), ("Beginning", 0.4)]


def level_points(max_points, share):
    """Points earned at one level of one criterion, e.g. 25 x 0.8 = 20."""
    return round(max_points * share)


def crit(name, max_points, *descriptors):
    """Build one criterion: a name, its maximum points, and one descriptor per performance level."""
    assert len(descriptors) == len(PERFORMANCE_LEVELS)
    return {"name": name, "max_points": max_points, "descriptors": list(descriptors)}


# Each rubric totals 100 points. Keep text plain ASCII so the PDF fonts render it.
RUBRICS = [
    {"id": "website-rubric", "title": "Website Rubric", "genre": "Website",
     "description": "Assesses a small multi-page website for audience focus, navigation, design, and accessibility.",
     "criteria": [
         crit("Purpose and audience", 25, "Purpose is clear and every page serves the intended audience.", "Purpose is clear; most pages serve the audience.",
              "Purpose is present but the audience is unclear.", "Purpose and audience are not evident."),
         crit("Organization and navigation", 25, "Navigation is intuitive and every page is easy to reach.", "Navigation is clear with minor inconsistencies.",
              "Navigation is confusing in places.", "Pages are hard to find or connect."),
         crit("Visual design and accessibility", 30, "Consistent design; alt text, contrast, and headings meet standards.", "Mostly consistent design; most accessibility needs are met.",
              "Design is uneven; few accessibility needs are met.", "Design is cluttered; accessibility is not addressed."),
         crit("Writing and sources", 20, "Concise web copy; all sources and images are credited.", "Clear copy; most sources are credited.",
              "Copy is wordy or uneven; some credits are missing.", "Copy is unclear; sources are not credited."),
     ]},
    {"id": "podcast-rubric", "title": "Podcast Rubric", "genre": "Podcast",
     "description": "Assesses a short audio episode for purpose, structure, sound quality, and attribution.",
     "criteria": [
         crit("Purpose and audience", 25, "Purpose is clear and shapes every segment.", "Purpose is clear in most segments.",
              "Purpose appears but shifts.", "Purpose is unclear."),
         crit("Script and structure", 25, "Opening, development, and close are polished and well paced.", "Structure is clear with minor lapses.",
              "Structure is uneven or rushed.", "Structure is hard to follow."),
         crit("Audio quality and sound design", 30, "Clean recording; music and effects add meaning.", "Clean recording; some purposeful sound choices.",
              "Noticeable noise or uneven volume.", "Audio interferes with understanding."),
         crit("Sources and attribution", 20, "All sources, music, and tools are credited.", "Most sources are credited.",
              "Some credits are missing.", "Sources are not credited."),
     ]},
    {"id": "digital-story-rubric", "title": "Digital Story Rubric", "genre": "Digital Story",
     "description": "Assesses a short narrated story for narrative arc, delivery, media choices, and reflection.",
     "criteria": [
         crit("Narrative arc", 30, "A clear turning point; the story builds and resolves.", "A clear arc with a modest turning point.",
              "Events are listed with little shaping.", "No clear narrative structure."),
         crit("Voice and delivery", 20, "Natural, expressive narration at a steady pace.", "Clear narration with minor pacing issues.",
              "Narration is flat or rushed in places.", "Narration is hard to understand."),
         crit("Image and sound choices", 30, "Images and sound deepen meaning and match the narration.", "Images and sound mostly support the narration.",
              "Images and sound are loosely connected.", "Images and sound distract or are missing."),
         crit("Reflection and revision", 20, "Thoughtful reflection explains choices and revisions.", "Reflection explains most choices.",
              "Reflection is brief or general.", "No reflection is provided."),
     ]},
    {"id": "video-essay-rubric", "title": "Video Essay Rubric", "genre": "Video Essay",
     "description": "Assesses a short video essay for its claim, use of evidence, pacing, and attribution.",
     "criteria": [
         crit("Claim and argument", 30, "A focused claim is developed across the whole essay.", "A clear claim with mostly consistent support.",
              "The claim is present but loosely supported.", "No clear claim."),
         crit("Visual and audio evidence", 30, "Images, voiceover, and text work together as evidence.", "Most visuals and audio support the claim.",
              "Visuals and audio are loosely tied to the claim.", "Visuals and audio do not support the claim."),
         crit("Pacing and editing", 20, "Cuts and timing keep the viewer oriented.", "Pacing is steady with minor rough cuts.",
              "Pacing is uneven.", "Editing makes the essay hard to follow."),
         crit("Sources and attribution", 20, "All sources and media are credited on screen or in notes.", "Most sources are credited.",
              "Some credits are missing.", "Sources are not credited."),
     ]},
    {"id": "infographic-rubric", "title": "Infographic Rubric", "genre": "Infographic",
     "description": "Assesses a single-page visual argument for its claim, hierarchy, accessibility, and sources.",
     "criteria": [
         crit("Claim and evidence", 30, "The claim is clear; evidence is accurate and relevant.", "The claim is clear; most evidence is relevant.",
              "The claim or evidence is vague.", "No clear claim."),
         crit("Visual hierarchy", 25, "The eye path is deliberate and easy to follow.", "Hierarchy is mostly clear.",
              "Hierarchy is inconsistent.", "The layout is cluttered."),
         crit("Accessibility and legibility", 25, "High contrast, readable type, and alt text.", "Most accessibility needs are met.",
              "Some accessibility needs are met.", "Accessibility is not addressed."),
         crit("Sources and attribution", 20, "All sources are credited on the page.", "Most sources are credited.",
              "Some credits are missing.", "Sources are not credited."),
     ]},
    {"id": "comics-rubric", "title": "Comics Rubric", "genre": "Comics",
     "description": "Assesses a comic for storytelling, panel flow, text-image integration, and craft.",
     "criteria": [
         crit("Story and purpose", 25, "A compelling story or argument is clear throughout.", "The main story or argument is clear with minor gaps.",
              "The story or argument is uneven or underdeveloped.", "No clear story or argument is presented."),
         crit("Panel flow and composition", 25, "Panel order, framing, and pacing guide the reader smoothly.", "Panel order and pacing are mostly clear.",
              "Some transitions or panels are confusing.", "Panel order or page flow is difficult to follow."),
         crit("Text and image integration", 30, "Words and images work together to build meaning and tone.", "Words and images mostly support each other.",
              "Text and images are loosely connected or repetitive.", "Text or images are missing or distract from meaning."),
         crit("Craft, access, and credits", 20, "Artwork and lettering are polished; content is accessible and sources are credited.", "Work is readable; most access needs and credits are addressed.",
              "Craft is uneven; access details or credits are missing.", "Work is difficult to read; access and credits are not addressed."),
     ]},
    {"id": "zine-rubric", "title": "Zine Rubric", "genre": "Zine",
     "description": "Assesses a zine for purpose, voice, organization, visual design, and responsible production.",
     "criteria": [
         crit("Purpose and audience", 20, "Purpose and audience are specific and shape the whole zine.", "Purpose and audience are clear in most sections.",
              "Purpose or audience is broad or inconsistent.", "Purpose and audience are not apparent."),
         crit("Content, voice, and perspective", 30, "Content is thoughtful, original, and expressed in a distinctive voice.", "Content is relevant and voice is mostly consistent.",
              "Content or voice is uneven or general.", "Content is incomplete or lacks a clear point of view."),
         crit("Organization and readability", 25, "Sections, sequence, and typography make the zine easy to navigate.", "Organization and typography are mostly clear.",
              "Some sections or text are hard to follow.", "The zine is difficult to navigate or read."),
         crit("Visual craft, access, and credits", 25, "Visual choices reinforce meaning; access needs and sources are handled carefully.", "Visual choices support the content; most access needs and credits are addressed.",
              "Visual choices are inconsistent; some access details or credits are missing.", "Visual design distracts; access and credits are not addressed."),
     ]},
    {"id": "poster-rubric", "title": "Poster Rubric", "genre": "Poster",
     "description": "Assesses a poster for message, evidence, visual hierarchy, accessibility, and attribution.",
     "criteria": [
         crit("Message and audience", 25, "A focused message is immediately clear to the intended audience.", "The message and audience are clear with minor ambiguity.",
              "The message is broad or takes effort to identify.", "No clear message or audience is evident."),
         crit("Evidence and information", 25, "Information is accurate, relevant, and supports the central message.", "Information is mostly accurate and supports the message.",
              "Some information is unclear, weakly supported, or inaccurate.", "Information is missing or substantially inaccurate."),
         crit("Visual hierarchy and readability", 30, "Layout, contrast, and type guide attention; text is readable at viewing distance.", "Layout and text are mostly clear and readable.",
              "Hierarchy is uneven or some text is difficult to read.", "Clutter or poor legibility obscures the message."),
         crit("Accessibility and attribution", 20, "Color, language, and image choices are accessible; all sources are credited.", "Most access needs and sources are addressed.",
              "Some access needs or source credits are missing.", "Accessibility is not considered and sources are not credited."),
     ]},
    {"id": "newsletter-rubric", "title": "Newsletter Rubric", "genre": "Newsletter",
     "description": "Assesses a newsletter for audience focus, useful content, organization, design, accessibility, and credits.",
     "criteria": [
         crit("Purpose and audience", 20, "Purpose is clear and content is tailored to the intended readers.", "Purpose and audience are clear in most sections.",
              "Purpose or audience is inconsistent.", "Purpose and audience are unclear."),
         crit("Content and accuracy", 30, "Articles are useful, accurate, and engaging, with clear headlines and details.", "Content is relevant and mostly accurate.",
              "Some content is vague, incomplete, or unevenly checked.", "Content is confusing, incomplete, or substantially inaccurate."),
         crit("Organization and readability", 25, "Sections are easy to scan; headings, length, and links support readers.", "Most sections are organized and readable.",
              "Some sections are hard to scan or follow.", "Organization and writing make the newsletter difficult to use."),
         crit("Visual design, access, and credits", 25, "Design is consistent and accessible; images and sources are credited.", "Design is mostly consistent; most access needs and credits are addressed.",
              "Design is uneven; some access details or credits are missing.", "Design interferes with reading; accessibility and credits are absent."),
     ]}
]
RUBRIC_GENRES = sorted(r["genre"] for r in RUBRICS)
RUBRIC_CATEGORIES = [
    ("Website", "Website Rubric"),
    ("Podcast", "Podcast Rubric"),
    ("Digital Story", "Digital Story Rubric"),
    ("Video Essay", "Video Essay Rubric"),
    ("Infographic", "Infographic Rubric"),
    ("Comics", "Comic Rubric"),
    ("Zine", "Zine Rubric"),
    ("Poster", "Poster Rubric"),
    ("Newsletter", "Newsletter Rubric"),
]

# ---------------------------------------------------------------------------
# 4. REUSABLE UI COMPONENTS
# Small helpers so every page draws cards the same way.
# ---------------------------------------------------------------------------
def esc(text):
    """Escape text before placing it inside HTML."""
    return html.escape(str(text))


def slug(text):
    """Lowercase, hyphenated version of a title; used to build unique container keys."""
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")


def card(key):
    """Bordered container styled as a card (the key becomes a CSS class: st-key-card_<key>)."""
    return st.container(border=True, key=f"card_{key}")


def panel(key):
    """Bordered container styled as a filter panel (CSS class: st-key-panel_<key>)."""
    return st.container(border=True, key=f"panel_{key}")


def notice(text, kind="alert", role="status"):
    """Friendly message box. kind="alert" is coral (empty states, warnings); kind="success" is teal."""
    st.markdown(f'<div class="notice {kind}" role="{role}">{esc(text)}</div>', unsafe_allow_html=True)


def card_grid(items, render_fn, columns=2):
    """Lay items out in a grid, filling columns left to right."""
    cols = st.columns(columns)
    for i, item in enumerate(items):
        with cols[i % columns]:
            render_fn(item)


def render_exemplar(e):
    """Bordered card: thumbnail placeholder, genre badge, title, description, objectives, link button."""
    color = EXEMPLAR_GENRE_COLORS[e["genre"]]
    with card(f'ex-{slug(e["title"])}'):
        thumbnails = {
            "Comics": Path("assets/comics-thumbnail.jpg"),
            "Digital Story": Path("assets/digital-story-thumbnail.jpg"),
            "Infographic": Path("assets/infographic-thumbnail.jpg"),
            "Website": Path("assets/website-thumbnail.jpg"),
            "Podcast": Path("assets/podcast-thumbnail.jpg"),
            "Poster": Path("assets/poster-thumbnail.jpg"),
            "Video Essay": Path("assets/video-essay-thumbnail.jpg"),
            "Newsletter": Path("assets/newsletter-thumbnail.jpg"),
        }
        thumbnail = thumbnails.get(e["genre"])
        if thumbnail and thumbnail.is_file():
            st.image(str(thumbnail), caption=e["title"], use_container_width=True)
        else:
            # Keep the styled placeholder for genres without a supplied thumbnail.
            st.markdown(
                f'<div class="thumb" role="img" aria-label="Placeholder thumbnail for {esc(e["title"])}" style="background:{color}">'
                f'<b>{esc(e["genre"])}</b><span>Thumbnail placeholder</span></div>',
                unsafe_allow_html=True,
            )
        st.markdown(f'<span class="badge" style="background:{color}">{esc(e["genre"])}</span>', unsafe_allow_html=True)
        st.markdown(f'<h3 class="res-title">{esc(e["title"])}</h3>', unsafe_allow_html=True)
        st.caption(e["course"])
        st.write(e["description"])
        st.markdown("**Learning objectives**")
        for obj in e["objectives"]:
            st.markdown(f"- {obj}")
        # The title in the label keeps each link distinct for screen reader users
        st.link_button(f'View {e["title"]}', e["url"], help="Opens the project in a new tab")
        render_related_resources("exemplar", e["genre"], e["title"])


def search_resources(resources, query, genre):
    """
    Keyword search with a genre filter.
    1. Lowercase the query and split it into terms.
    2. Keep only resources in the chosen genre ("All genres" keeps everything).
    3. Keep resources where EVERY term appears in the title, genre, description, or tags.
    4. Rank by where terms match: title = 3 points, tags = 2, genre/description = 1.
    """
    terms = query.lower().split()
    scored = []
    for r in resources:
        if genre != "All genres" and r["genre"] != genre:
            continue
        title = r["title"].lower()
        tags = " ".join(r["tags"]).lower()
        body = f'{r["genre"]} {r["description"]}'.lower()
        searchable = f"{title} {tags} {body}"
        if not all(t in searchable for t in terms):
            continue
        score = sum(3 * (t in title) + 2 * (t in tags) + (t in body) for t in terms)
        scored.append((score, r))
    scored.sort(key=lambda pair: (-pair[0], pair[1]["title"]))  # best score first, then A to Z
    return [r for _, r in scored]


def open_recommendations(category):
    """Open the recommendations view inside Search Resources."""
    st.session_state["recommendation_category"] = category
    st.session_state["recommendations_view"] = True


def close_recommendations():
    """Return from recommendations to the Search Resources list."""
    st.session_state["recommendations_view"] = False


def open_featured_resource(title):
    """Open one featured resource in a nested Search Resources view."""
    st.session_state["featured_resource_title"] = title
    st.session_state["featured_resource_view"] = True


def close_featured_resource():
    """Return from a featured resource to the Search Resources list."""
    st.session_state["featured_resource_view"] = False


def render_recommendation_card(item):
    """Show a recommendation card that opens its dedicated resources page."""
    with card(f'recommendation-{slug(item["title"])}'):
        st.markdown(
            '<span class="badge recommendation-label">Recommendation</span>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<h3 class="res-title">{esc(item["title"])}</h3>',
            unsafe_allow_html=True,
        )
        st.write(item["description"])
        st.markdown(
            "".join(f'<span class="pill">{esc(tag)}</span>' for tag in item["tags"]),
            unsafe_allow_html=True,
        )

        with st.expander("View details"):
            st.write(item["description"])

        st.button(
            f'Explore {item["title"]}',
            key=f'recommendation_open_{slug(item["title"])}',
            type="primary",
            on_click=open_recommendations,
            args=(item["title"],),
        )


def page_recommendations():
    """Show the book, article, and video recommendation sections."""
    page_header(
        "Reading and Other Recommendations",
        "Explore recommended books, articles, and videos.",
    )
    selected_category = st.session_state.get(
        "recommendation_category",
        "Books and Articles",
    )
    books_tab, videos_tab = st.tabs(
        ["Books and Articles", "Videos"],
        default=selected_category,
    )

    for tab, category in (
        (books_tab, "Books and Articles"),
        (videos_tab, "Videos"),
    ):
        with tab:
            item = next(
                recommendation
                for recommendation in READING_RECOMMENDATIONS
                if recommendation["title"] == category
            )
            st.markdown(f"### {item['title']}")
            st.write(item["description"])
            st.info(
                f"{item['title']} resources will be added here.",
                icon="📌",
            )

    st.button(
        "Back to Search Resources",
        key="recommendations_back_to_search",
        on_click=close_recommendations,
    )


def render_resource_card(r, featured_landing=False, related_dialog=False):
    """Bordered card for a resource, with optional nested view for selected featured items."""
    color = MODALITY_COLORS.get(r["modality"], "#16807A")
    with card(f'res-{slug(r["title"])}'):
        featured = ' <span class="badge success">Featured</span>' if r.get("featured") else ""
        st.markdown(f'<span class="badge" style="background:{color}">{esc(r["genre"])}</span>{featured}', unsafe_allow_html=True)
        st.markdown(f'<h3 class="res-title">{esc(r["title"])}</h3>', unsafe_allow_html=True)
        st.write(r["description"])
        st.markdown("".join(f'<span class="pill">{esc(t)}</span>' for t in r["tags"]), unsafe_allow_html=True)
        nested_featured_titles = {
            "Podcast planning template",
            "Writing alt text and captions",
            "Storyboarding a two-minute video essay",
        }
        if featured_landing and r["title"] in nested_featured_titles:
            st.button(
                "Explore this resource",
                key=f'featured_resource_open_{slug(r["title"])}',
                type="primary",
                on_click=open_featured_resource,
                args=(r["title"],),
            )
        else:
            with st.expander("View details"):
                st.markdown(f'**Format:** {r["format"]}  \n**Course:** {r["course"]}  \n**Modality:** {r["modality"]}')
                st.markdown("**What's included**")
                for item in r["includes"]:
                    st.markdown(f"- {item}")
                st.markdown("**Classroom use**")
                st.write(r["classroom_use"])
        render_related_resources("resource", r["genre"], r["title"], dialog=related_dialog)


def page_featured_resource():
    """Show the details for one selected featured resource."""
    title = st.session_state.get("featured_resource_title")
    resource = next(
        (item for item in RESOURCES if item["title"] == title),
        None,
    )
    if resource is None:
        st.session_state["featured_resource_view"] = False
        return

    page_header(
        resource["title"],
        resource["description"],
        hero_class="search-resources-hero",
    )
    st.markdown(
        f'**Format:** {esc(resource["format"])}  '
        f'&nbsp;&nbsp; **Course:** {esc(resource["course"])}  '
        f'&nbsp;&nbsp; **Modality:** {esc(resource["modality"])}',
        unsafe_allow_html=True,
    )
    st.markdown("### What's included")
    for item in resource["includes"]:
        st.markdown(f"- {item}")
    st.markdown("### Classroom use")
    st.write(resource["classroom_use"])
    st.button(
        "Back to Search Resources",
        key="featured_resource_back_to_search",
        on_click=close_featured_resource,
    )


def page_header(title, blurb, hero_class=None):
    """Render a standard page heading, or a photo hero when a class is supplied."""
    if hero_class:
        with st.container(key=hero_class):
            st.markdown(f"# {esc(title)}")
            st.markdown(esc(blurb))
    else:
        st.title(title)
        st.markdown(f'<p class="lead">{esc(blurb)}</p>', unsafe_allow_html=True)


def go_to(page):
    """Button callback: switch the active page and close nested category views."""
    st.session_state["nav"] = page
    if page != "Browse Exemplars":
        st.session_state["exemplar_category_view"] = False
    if page != "Lesson Plans":
        st.session_state["lesson_category_view"] = False
    if page != "Search Resources":
        st.session_state["recommendations_view"] = False
        st.session_state["featured_resource_view"] = False
    if page != "Rubrics":
        st.session_state["rubric_category_view"] = False


def open_related_page(page, genre=None, query=None):
    """Navigate to a page and apply its relevant filter before it renders."""
    st.session_state["nav"] = page
    if page == "Search Resources":
        st.session_state["search_query"] = query or genre or ""
        st.session_state["search_genre"] = "All genres"
    elif page == "Browse Exemplars":
        if genre in EXEMPLAR_GENRES:
            st.session_state["exemplar_category"] = genre
            st.session_state["exemplar_category_view"] = True
        else:
            st.session_state["exemplar_category_view"] = False
    elif page == "Lesson Plans":
        if genre in LESSON_GENRES:
            st.session_state["lesson_category"] = genre
            st.session_state["lesson_category_view"] = True
        else:
            st.session_state["lesson_category_view"] = False
    elif page == "Rubrics":
        if genre in RUBRIC_GENRES:
            st.session_state["rubric_category"] = genre
            st.session_state["rubric_category_view"] = True
        else:
            st.session_state["rubric_category_view"] = False


def get_related_resources(source_kind, genre, source_title):
    """Return short, filtered links to other materials in the same genre."""
    related = []
    for resource in RESOURCES:
        if resource["genre"] == genre and not (source_kind == "resource" and resource["title"] == source_title):
            related.append(("Search Resources", resource["title"], resource["title"]))
    for exemplar in EXEMPLARS:
        if exemplar["genre"] == genre and not (source_kind == "exemplar" and exemplar["title"] == source_title):
            related.append(("Browse Exemplars", exemplar["title"], genre))
    for plan in LESSON_PLANS:
        if plan["genre"] == genre and not (source_kind == "lesson" and plan["title"] == source_title):
            related.append(("Lesson Plans", plan["title"], genre))
    for rubric in RUBRICS:
        if rubric["genre"] == genre and not (source_kind == "rubric" and rubric["title"] == source_title):
            related.append(("Rubrics", rubric["title"], genre))
    return related[:6]


@st.dialog("Related resources")
def show_related_resources_dialog(source_kind, genre, source_title):
    related = get_related_resources(source_kind, genre, source_title)
    st.caption(f"More materials in {genre}")
    for page, title, value in related:
        st.button(
            f"{page}: {title}",
            key=f"related-dialog-{slug(source_title)}-{slug(page)}-{slug(title)}",
            on_click=open_related_page,
            args=(page, genre, value if page == "Search Resources" else None),
            use_container_width=True,
        )
    if st.button("Close", use_container_width=True, key=f"close-related-{slug(source_title)}"):
        st.rerun()


def render_related_resources(source_kind, genre, source_title, dialog=False):
    """Show short, filtered links to other materials in the same genre."""
    related = get_related_resources(source_kind, genre, source_title)
    if not related:
        return

    if dialog:
        st.button(
            "Related resources",
            key=f"related-open-{slug(source_title)}",
            on_click=show_related_resources_dialog,
            args=(source_kind, genre, source_title),
        )
        return

    with st.expander("Related resources"):
        st.caption(f"More materials in {genre}")
        for page, title, value in related:
            st.button(
                f"{page}: {title}",
                key=f"related-{slug(source_title)}-{slug(page)}-{slug(title)}",
                on_click=open_related_page,
                args=(page, genre, value if page == "Search Resources" else None),
                use_container_width=True,
            )


# ---------------------------------------------------------------------------
# 5. PAGE FUNCTIONS
# ---------------------------------------------------------------------------
@st.dialog("Introducing the Multimodal Studio Hub")
def show_intro_video_dialog():
    intro_video = Path("assets/welcome-intro.mp4")
    if intro_video.is_file():
        st.video(str(intro_video))
    else:
        st.video("https://www.youtube.com/watch?v=j28H9btX5vs")
    if st.button("Close", use_container_width=True, key="close_intro_video_dialog"):
        st.rerun()


@st.dialog("Join the Multimodal Studio Hub Exchange", width="large")
def show_exchange_dialog():
    st.markdown(
        "Sign up for the quarterly newsletter featuring research, teaching inspiration, "
        "curated resources, and opportunities to connect with a community of practice."
    )
    st.html(
        '<iframe src="https://docs.google.com/forms/d/e/1FAIpQLSe2L7FkTtUcSJmzJMy9GFdRzc9KYKTWzVLjJDvmwQ-dsLry3A/viewform?embedded=true" '
        'width="100%" height="620" frameborder="0" marginheight="0" marginwidth="0" '
        'title="Multimodal Studio Hub Exchange signup form">Loading…</iframe>'
    )
    with st.container(horizontal=True, horizontal_alignment="center", gap="small"):
        st.link_button(
            "Open the signup form in a new tab",
            "https://docs.google.com/forms/d/e/1FAIpQLSe2L7FkTtUcSJmzJMy9GFdRzc9KYKTWzVLjJDvmwQ-dsLry3A/viewform?usp=publish-editor",
            width="content",
        )
        if st.button("Close", width="content", key="close_exchange_dialog"):
            st.rerun()


@st.dialog("Explore the modes")
def show_multimodal_modes_dialog():
    st.markdown("Learn how different modes can help shape a multimodal project.")
    with st.container(border=True):
        st.markdown("**Text**")
        st.write("Written language helps organize ideas and communicate through words and structure.")
    with st.container(border=True):
        st.markdown("**Video**")
        st.write("Combines moving images, sound, and possibly text to convey ideas or tell a story.")
    with st.container(border=True):
        st.markdown("**Interactive media**")
        st.write("Lets the audience explore, navigate, or participate in the project.")
    with st.container(border=True):
        st.markdown("**Sound**")
        st.write("Uses voice, music, and other audio to communicate through listening.")

    got_it_col, close_col = st.columns(2)
    if got_it_col.button("Got it", type="primary", use_container_width=True, key="modes_got_it"):
        st.rerun()
    if close_col.button("Close", use_container_width=True, key="modes_close"):
        st.rerun()


def page_home():
    # Who is signed in decides the greeting, the hero buttons, and the order of the start-here cards
    user = auth.current_user()
    instructor = auth.is_instructor(user)
    first = esc(user["display_name"].split()[0]) if user else ""
    greeting = f"Welcome, {first}. " if first else ""
    blurb = ("Plan lessons, grade with shared rubrics, and find resources and exemplars for multimodal projects in your courses."
             if instructor else "Find resources, study exemplars, and use rubrics to plan your next multimodal project.")

    # Hero banner with count chips (counts come from the data, so they stay accurate)
    counts = [(len(RESOURCES), "resources"), (len(EXEMPLARS), "exemplars"), (len(LESSON_PLANS), "lesson plans"), (len(RUBRICS), "rubrics")]
    chips = "".join(f'<div class="chip"><b>{n}</b>{label}</div>' for n, label in counts)
    with st.container(key="home-hero"):
        st.markdown("# Teach and learn through writing, image, sound, and video.")
        st.markdown(f"{greeting}{blurb}")
        st.markdown(f'<div class="chips">{chips}</div>', unsafe_allow_html=True)

    st.markdown("""
    <style>
    @keyframes why-hub-button-glow {
      0%, 100% {
        box-shadow: 0 0 8px 2px rgba(255, 107, 91, .45);
      }
      50% {
        box-shadow: 0 0 18px 6px rgba(255, 107, 91, .75);
      }
    }

    .st-key-toggle_why_multimodal_hub button {
      min-height: 3.25rem;
      width: auto;
      padding: 0.65rem 1.4rem;
      border-radius: 999px !important;
      font-size: 1.25rem;
      font-weight: 700;
      animation: msh-tutor-buddy-glow 1.8s ease-in-out infinite;
    }

    @media (prefers-reduced-motion: reduce) {
      .st-key-toggle_why_multimodal_hub button {
        animation: none;
      }
    }
    </style>
    """, unsafe_allow_html=True)

    _, why_button_col, _ = st.columns([1, 2, 1])
    with why_button_col:
        _, centered_why_button_col, _ = st.columns([1, 2, 1])
        with centered_why_button_col:
            why_button_clicked = st.button(
                "Read: Why Multimodal Studio Hub?",
                key="toggle_why_multimodal_hub",
                type="secondary",
                use_container_width=False,
            )
    if why_button_clicked:
        st.session_state["show_why_multimodal_hub"] = not st.session_state.get(
            "show_why_multimodal_hub", False
        )


    if st.session_state.get("show_why_multimodal_hub", False):
        with st.container(key="why_multimodal_hub_content"):
            opening_text_col, coin_toss_gif_col = st.columns([3, 2], vertical_alignment="top")
            with opening_text_col:
                st.markdown("""
In Michael Jackson’s *Smooth Criminal*, the protagonist enters a speakeasy-like salon cloaked in stillness. The atmosphere is quiet, subdued, and almost lifeless. Then, with a simple flick of his hand, he sends a coin spinning through the air. The coin arcs across the room and lands precisely in a jukebox. In an instant, everything changes.
                """)
            with coin_toss_gif_col:
                coin_toss_gif = Path(__file__).resolve().parent / "assets" / "smooth-criminal-coin-toss.gif"
                if coin_toss_gif.is_file():
                    st.image(str(coin_toss_gif), width=240, caption="Smooth Criminal coin toss")

            st.markdown("""
The room comes alive. Music fills the space. Movement replaces stillness. Personalities emerge. People dance, interact, and express themselves through rhythm, gesture, costume, sound, and performance. What was once a muted environment becomes a vibrant scene rich with energy, creativity, and human expression.

At the center of this transformation is a seemingly ordinary artifact: a coin. Yet that small object serves as a catalyst, triggering a chain reaction that remixes the entire environment. The coin does not create the people, the music, or the energy on its own. Rather, it unlocks possibilities that were already waiting to be activated.
            """)

            vision_text_col, vision_logo_col = st.columns([3, 1.2], vertical_alignment="center")
            with vision_text_col:
                st.markdown("That image inspires the vision behind the **Multimodal Studio Hub.**")
            with vision_logo_col:
                logo_path = Path(__file__).resolve().parent / "assets" / "msh-logo.jpg"
                if logo_path.is_file():
                    st.image(str(logo_path), width=220, caption="Multimodal Studio Hub")

            st.markdown("""
The Multimodal Studio Hub is designed to be that catalyst. It is a place where a seemingly ordinary idea, draft, assignment, or text can be transformed through the thoughtful use of multiple modes of communication. A piece of writing need not remain static or confined to words alone. Through sound, visuals, gesture, design, movement, spatial arrangement, and digital media, it can be remixed into something more engaging, impactful, and meaningful.

The Hub seeks to help students and instructors of English communication recognize and leverage the affordances of different communicative modes, from linguistic and visual expression to audio, oral, embodied, and interactive forms. By bringing together resources, exemplars, tools, and pedagogical practices, the Hub aims to spark creativity, encourage experimentation, and breathe new life into multimodal composing.

Just as a single coin sets an entire room in motion in *Smooth Criminal,* the Multimodal Studio Hub seeks to provide the inspiration, resources, and momentum that transform an initial idea into a rich and dynamic multimodal creation in a digital space.
            """)
    intro_heading_one = (
        "The Multimodal Studio Hub: An Interactive Making Space for Multimodal Teaching and Learning."
        if instructor else
        "The Multimodal Studio Hub: Connecting Students to Resources and Exemplars."
    )
    intro_heading_two = (
        "Supporting Multimodal Project Design and Assessment."
        if instructor else
        "Supporting Multimodal Project Design and Implementation"
    )
    intro_paragraph_one = (
        "The Multimodal Studio Hub (MSH) is a website and resource hub, featuring a wealth of resources and information for college instructors who wish to design and implement multimodal projects in English communication courses and for students who wish to view model exemplar projects."
        if instructor else
        "The Multimodal Studio Hub (MSH) is a website and resource hub, featuring a wealth of resources and information for college students who wish to design and implement multimodal projects in English communication courses and for students who wish to view model exemplar projects."
    )
    intro_paragraph_two = (
        'The website is a "making space", not a static resource list where users can browse real student work, get teaching materials, and examine multimodal assignment step-by-step, learn more about multimodal projects design, including summative and formative assessment of these projects.'
        if instructor else
        'The website is a "making space", not a static resource list where users can browse real student work, view model materials, and examine multimodal assignment step-by-step, and learn more about multimodal projects design.'
    )
    st.markdown(
        f'<h3>{esc(intro_heading_one)}</h3>'
        f'<div class="lead">{esc(intro_paragraph_one)}</div>'
        f'<h3>{esc(intro_heading_two)}</h3>'
        f'<div class="lead">{esc(intro_paragraph_two)}</div>',
        unsafe_allow_html=True,
    )
    if st.button("Explore the modes", key="home_explore_modes"):
        show_multimodal_modes_dialog()

    st.header("Start here")
    links = [
        ("Lesson Plans", "Plan a session", "Open ready-to-adapt plans with timelines and materials."),
        ("Rubrics", "Choose a rubric", "Compare criteria and performance levels, then download as PDF or Word."),
        ("Search Resources", "Find a resource", "Search guides, templates, and tools by keyword and genre."),
        ("Browse Exemplars", "See student work", "Study sample projects with instructor commentary."),
    ]
    if not instructor:
        links = [link for link in links if link[0] not in {"Lesson Plans", "Rubrics"}]

    left_col, right_col = st.columns(2, gap="large")
    for index, (page, heading, description) in enumerate(links):
        target_col = left_col if index % 2 == 0 else right_col
        with target_col:
            with card(f"start-here-{slug(page)}"):
                st.markdown(f'<h3 class="res-title">{esc(heading)}</h3>', unsafe_allow_html=True)
                st.write(description)
                st.button(
                    f"Open {page}",
                    key=f"start_here_open_{slug(page)}",
                    on_click=go_to,
                    args=(page,),
                )

    # Recently added resources
    st.header("Recently added")
    card_grid(
        RESOURCES[:3],
        lambda resource: render_resource_card(resource, related_dialog=True),
        columns=3,
    )


def page_about():
    """About page for the Multimodal Studio Hub."""
    st.markdown("""
    <style>
    .about-hero, .st-key-about_hero {
        display: flex; align-items: center; min-height: 320px;
        padding: clamp(24px, 5vw, 56px); margin-bottom: var(--s6);
        color: #fff;
        background: linear-gradient(90deg, rgba(22,33,62,.95) 0%, rgba(22,33,62,.82) 44%, rgba(22,33,62,.12) 100%),
        url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/about-page-hero.jpg") center / cover no-repeat;
        border-radius: 20px; overflow: hidden;
    }
    .about-hero h1, .st-key-about_hero h1 { color: #fff !important; margin: 0 0 var(--s3); }
    .about-hero p, .st-key-about_hero p { color: #F6F3FC !important; font-size: 1.05rem; max-width: 52ch; }
    .media-collage { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; transform: rotate(2deg); }
    .media-tile { min-height: 118px; display: flex; flex-direction: column; justify-content: center;
        align-items: center; border: 1px solid rgba(255,255,255,.3); border-radius: 16px;
        color: #fff; background: rgba(255,255,255,.12); backdrop-filter: blur(5px); }
    .media-tile span { font-size: 2rem; }
    .media-tile small { font-size: .9rem; font-weight: 700; margin-top: 4px; }
    .media-tile:nth-child(2) { background: rgba(255,107,91,.34); }
    .media-tile:nth-child(3) { background: rgba(31,163,154,.34); }
    .about-timeline { border-left: 3px solid var(--teal); padding: 4px 0 4px 20px; margin: 4px 0 20px; }
    .about-timeline h3 { margin: 0 0 8px; }
    .team-photo-fallback { min-height: 170px; display: grid; place-items: center; border-radius: 10px;
        background: linear-gradient(135deg, #4B3A7A, #1FA39A); color: white;
        font: 700 2.5rem 'Fraunces', Georgia, serif; }
    @media (max-width: 700px) {
        .about-hero, .st-key-about_hero {
            background-image: linear-gradient(rgba(22,33,62,.86), rgba(22,33,62,.80)),
            url("https://raw.githubusercontent.com/ewuoso-lgtm/Multimodalresourcehub/main/assets/about-page-hero.jpg");
            background-position: center; min-height: 280px;
        }
        .media-tile { min-height: 86px; }
    }
    </style>
    """, unsafe_allow_html=True)

    with st.container(key="about_hero"):
        st.markdown("# Many ways to make meaning")
        st.markdown(
            "The Multimodal Studio Hub brings together practical resources, examples, and teaching ideas for creating with text, sound, video, and interactive media."
        )


    # Center the shaded 3D logo sphere directly below the About hero.
    logo_path = Path(__file__).resolve().parent / "assets" / "msh-logo.jpg"
    if logo_path.is_file():
        logo_data = base64.b64encode(logo_path.read_bytes()).decode("ascii")
        sphere_html = """
        <style>
          #about-msh-logo-sphere { display: block; width: 160px; height: 160px; margin: 8px auto; }
          #about-msh-logo-texture { display: none; }
        </style>
        <div style="display:flex; justify-content:center; align-items:center;">
          <canvas id="about-msh-logo-sphere" width="180" height="180"
                  role="img" aria-label="Rotating Multimodal Studio Hub logo"></canvas>
          <img id="about-msh-logo-texture" src="data:image/jpeg;base64,__LOGO_DATA__" alt="" />
        </div>
        <script>
          const logoImage = document.getElementById("about-msh-logo-texture");
          const sphereCanvas = document.getElementById("about-msh-logo-sphere");
          const sphereContext = sphereCanvas.getContext("2d");
          const textureCanvas = document.createElement("canvas");
          const textureContext = textureCanvas.getContext("2d");

          function startAboutLogoSphere() {
            textureCanvas.width = logoImage.naturalWidth;
            textureCanvas.height = logoImage.naturalHeight;
            textureContext.drawImage(logoImage, 0, 0);
            const texture = textureContext.getImageData(0, 0, textureCanvas.width, textureCanvas.height);
            const output = sphereContext.createImageData(sphereCanvas.width, sphereCanvas.height);
            const source = texture.data;
            const pixels = output.data;
            const size = sphereCanvas.width;
            const radius = size / 2;
            const lightX = -0.35, lightY = 0.45, lightZ = 0.82;

            function render(angle) {
              for (let y = 0; y < size; y++) {
                const ny = (radius - y - 0.5) / radius;
                for (let x = 0; x < size; x++) {
                  const nx = (x + 0.5 - radius) / radius;
                  const distanceSquared = nx * nx + ny * ny;
                  const outputIndex = (y * size + x) * 4;
                  if (distanceSquared > 1) {
                    pixels[outputIndex + 3] = 0;
                    continue;
                  }
                  const nz = Math.sqrt(1 - distanceSquared);
                  const longitude = Math.atan2(nx, nz) + angle;
                  const u = ((longitude / (2 * Math.PI) + 0.5) % 1 + 1) % 1;
                  const latitude = Math.asin(ny);
                  const v = Math.max(0, Math.min(1, 0.5 - latitude / Math.PI));
                  const sourceX = Math.min(textureCanvas.width - 1, Math.floor(u * textureCanvas.width));
                  const sourceY = Math.min(textureCanvas.height - 1, Math.floor(v * textureCanvas.height));
                  const sourceIndex = (sourceY * textureCanvas.width + sourceX) * 4;
                  const illumination = Math.max(0, nx * lightX + ny * lightY + nz * lightZ);
                  const shade = 0.28 + 0.72 * illumination;
                  const highlight = Math.pow(illumination, 24) * 0.2;
                  pixels[outputIndex] = Math.min(255, source[sourceIndex] * shade + 255 * highlight);
                  pixels[outputIndex + 1] = Math.min(255, source[sourceIndex + 1] * shade + 255 * highlight);
                  pixels[outputIndex + 2] = Math.min(255, source[sourceIndex + 2] * shade + 255 * highlight);
                  pixels[outputIndex + 3] = Math.min(255, Math.round((1 - Math.sqrt(distanceSquared)) * radius * 2 + 127));
                }
              }
              sphereContext.putImageData(output, 0, 0);
            }

            render(0);
            if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
              const startTime = performance.now();
              function animate(now) {
                render(((now - startTime) / 8000) * 2 * Math.PI);
                requestAnimationFrame(animate);
              }
              requestAnimationFrame(animate);
            }
          }

          if (logoImage.complete && logoImage.naturalWidth) startAboutLogoSphere();
          else logoImage.onload = startAboutLogoSphere;
        </script>
        """.replace("__LOGO_DATA__", logo_data)
        components.html(sphere_html, height=180, scrolling=False)


    # The Why Block
    st.markdown("""
    <style>
    @keyframes about-why-glow {
      0%, 100% {
        box-shadow: 0 0 8px 2px rgba(255, 107, 91, .4);
      }
      50% {
        box-shadow: 0 0 18px 6px rgba(255, 107, 91, .75);
      }
    }

    .st-key-toggle_about_why_multimodal_learning button {
      min-height: 3.25rem;
      width: auto;
      padding: 0.65rem 1.4rem;
      border-radius: 999px !important;
      font-size: 1.25rem;
      font-weight: 700;
      animation: msh-tutor-buddy-glow 1.8s ease-in-out infinite;
    }

    @media (prefers-reduced-motion: reduce) {
      .st-key-toggle_about_why_multimodal_learning button {
        animation: none;
      }
    }
    </style>
    """, unsafe_allow_html=True)

    _, about_why_button_col, _ = st.columns([1, 2, 1])
    with about_why_button_col:
        _, centered_about_why_col, _ = st.columns([1, 2, 1])
        with centered_about_why_col:
            about_why_clicked = st.button(
                "Read: Why Multimodal Studio Learning?",
                key="toggle_about_why_multimodal_learning",
                type="secondary",
                use_container_width=False,
            )
    if about_why_clicked:
        st.session_state["show_about_why_multimodal_learning"] = not st.session_state.get(
            "show_about_why_multimodal_learning", False
        )

    if st.session_state.get("show_about_why_multimodal_learning", False):
        with st.container(key="about_why_multimodal_content"):
            st.write("People communicate in many forms. The Hub helps learners and instructors choose, combine, and teach the formats that best serve their purpose.")
            formats = [
                ("✍️", "Text", "Shape ideas through writing, structure, and language."),
                ("🎙️", "Audio", "Use voice, sound, and pacing to reach listeners."),
                ("🎬", "Video", "Combine image, narration, and movement to tell a story."),
                ("🖱️", "Interactive", "Invite audiences to explore, navigate, and participate."),
            ]
            cols = st.columns(4)
            for i, (col, (icon, title, description)) in enumerate(zip(cols, formats)):
                with col:
                    with card(f"about-format-{i}"):
                        st.markdown(f'<div class="format-icon" aria-hidden="true">{icon}</div><h3 class="res-title">{title}</h3>', unsafe_allow_html=True)
                        st.write(description)

    # Our Story and Mission
    st.header("Mission 💡")
    st.write(
        "The mission of the Multimodal Studio Hub is to support multimodal composition by "
        "providing a centralized collection of high-quality teaching and learning resources. "
        "The Hub brings together guides, lesson plans, activities, exemplars, and assessment "
        "tools that can help instructors and students engage with written, visual, audio, and "
        "video communication. Through accessible and user-centered resources, the Hub aims to "
        "foster effective design, critical media literacy, and the creation of meaningful "
        "digital content for real-world audiences."
    )
    st.subheader("Goals 🎯")
    st.write("The Multimodal Studio Hub aims to:")
    st.markdown("""
    - Increase access to multimodal composition resources for instructors and students.
    - Curate and organize guides, activities, lesson plans, exemplars, and rubrics that support multimodal instruction.
    - Facilitate the design, production, and revision of multimodal projects across text, image, audio, and video modes.
    - Encourage audience-centered communication and digital storytelling practices.
    - Ensure multimodal resources are accessible, inclusive, and easy to navigate and implement in educational settings.
    """)

    milestones = [
        ("The idea 💡", "Make multimodal teaching resources easier to find and use."),
        ("The collection 🧰", "Bring together guides, activities, exemplars, lesson plans, and rubrics."),
        ("What comes next? 🤔", "Keep growing the library with the needs of learners and instructors in mind."),
    ]
    cols = st.columns(3)
    for i, (col, (heading, description)) in enumerate(zip(cols, milestones), start=1):
        with col:
            with card(f"about-milestone-{i}"):
                st.markdown(f'<div class="about-timeline"><h3>{heading}</h3><p>{description}</p></div>', unsafe_allow_html=True)

    # Meet the Team. Replace names, bios, and photo paths with your team details.
    st.markdown("""
    <style>
    @keyframes exchange-button-glow {
        0%, 100% { box-shadow: 0 0 8px 2px rgba(255, 107, 91, .4); }
        50% { box-shadow: 0 0 18px 6px rgba(255, 107, 91, .75); }
    }
    .st-key-about_contact_me,
    .st-key-join_msh_exchange {
        display: flex;
        justify-content: center;
        width: 100%;
    }
    .st-key-about_contact_me [data-testid="stLinkButton"],
    .st-key-join_msh_exchange [data-testid="stLinkButton"] {
        display: flex;
        justify-content: center;
    }
    .st-key-about_contact_me a,
    .st-key-join_msh_exchange a {
        display: inline-flex;
        width: max-content;
        max-width: 100%;
        margin-left: auto !important;
        margin-right: auto !important;
    }
    .st-key-about_contact_me [data-testid^="stBaseLinkButton"],
    .st-key-join_msh_exchange [data-testid^="stBaseLinkButton"] {
        width: max-content;
        max-width: 100%;
        min-height: 3.25rem;
        margin: 0 auto;
        padding: 0.65rem 1.4rem;
        font-size: 1.25rem;
    }
    .st-key-join_msh_exchange [data-testid^="stBaseLinkButton"] {
        animation: exchange-button-glow 1.8s ease-in-out infinite;
    }
    @media (prefers-reduced-motion: reduce) {
        .st-key-join_msh_exchange [data-testid^="stBaseLinkButton"] {
            animation: none;
        }
    }
    </style>
    """, unsafe_allow_html=True)

    st.header("About the Multimodal Studio Hub Founder")
    team = [
        {"name": "Meet Isaac", "role": "Multimodal Learning",
         "bio": "I am a PhD student in Rhetoric and Professional Communication (RPC). I am also co-majoring in Human-Computer Interaction (HCI) at Iowa State University in Ames, Iowa. I am passionate about user experience design research, the rhetoric of multiliteracies, and multimodal program evaluation and remediation.",
         "photo": "assets/team-member-1.jpg"},
    ]
    cols = st.columns(len(team))
    for i, (col, member) in enumerate(zip(cols, team), start=1):
        with col:
            with card(f"about-team-{i}"):
                photo = Path(member["photo"])
                if photo.is_file():
                    st.image(str(photo), width=200)
                else:
                    initials = "".join(part[0] for part in member["name"].split()[:2]).upper()
                    st.markdown(f'<div class="team-photo-fallback" role="img" aria-label="Photo placeholder for {esc(member["name"])}">{initials}</div>', unsafe_allow_html=True)
                st.markdown(f'<h3 class="res-title">{esc(member["name"])}</h3>', unsafe_allow_html=True)
                st.caption(member["role"])
                st.write(member["bio"])
                if member["name"] == "Meet Isaac":
                    _, contact_col, _ = st.columns([1, 2, 1])
                    contact_col.link_button(
                        "Contact Me",
                        "mailto:ewuoso@iastate.edu?subject=Contact%20Isaac",
                        key="about_contact_me",
                        use_container_width=False,
                    )

    st.header("Stay In Touch 📨")
    st.write(
        "**The Multimodal Studio Hub Exchange** is a quarterly newsletter that brings together "
        "the latest research, insights, and developments in multimodal pedagogy. Created for "
        "educators in English and communication courses, it offers curated resources, teaching "
        "inspiration, and opportunities to connect with a growing interdisciplinary community "
        "of practice."
    )
    _, newsletter_button_col, _ = st.columns([1, 2, 1])
    newsletter_button_col.button(
        "Join the Multimodal Studio Hub Exchange",
        key="join_msh_exchange",
        type="primary",
        on_click=show_exchange_dialog,
        use_container_width=False,
    )

    # Call to Action
    st.divider()
    with panel("about-cta"):
        st.header("Ready to explore? 🔍")
        st.write("Find a resource for your next project, course, or creative idea.")
        c1, c2, c3 = st.columns([1, 1, 1.5])
        c1.button("Explore the Resource Library", key="about_library", type="primary",
                  on_click=go_to, args=("Search Resources",), use_container_width=True)
        c2.button("Browse Exemplars", key="about_exemplars", on_click=go_to,
                  args=("Browse Exemplars",), use_container_width=True)
        c3.link_button(
            "See the Hub's YouTube Channel",
            "https://youtube.com/@multimodalstudiohub?si=kDx4PdJnNcc1ypE1",
            use_container_width=True,
        )


# --- Search page helpers: callbacks run before the page reruns, so they can set widget values ---
def set_query(term):
    """Suggestion and history buttons: put a term in the search box."""
    st.session_state["search_query"] = term


def set_genre(genre):
    """Empty-state button: switch the genre filter."""
    st.session_state["search_genre"] = genre


def clear_search():
    """Reset the keyword box and the genre filter."""
    st.session_state["search_query"] = ""
    st.session_state["search_genre"] = "All genres"
    st.session_state["last_logged"] = ""


def clear_history():
    """Forget all recent searches."""
    st.session_state["search_history"] = []


def remember_search(query):
    """Save a search at the front of the history: no duplicates, newest first, capped at MAX_HISTORY."""
    q = query.strip()
    # Skip empty searches, and skip a search already recorded (so Clear history is not undone on the next rerun)
    if not q or q.lower() == st.session_state.get("last_logged", "").lower():
        return
    st.session_state["last_logged"] = q
    history = [h for h in st.session_state["search_history"] if h.lower() != q.lower()]
    st.session_state["search_history"] = ([q] + history)[:MAX_HISTORY]


def render_empty_state(query, genre):
    """Explain why nothing matched and offer a next step."""
    q = query.strip()
    elsewhere = search_resources(RESOURCES, query, "All genres") if genre != "All genres" else []
    if elsewhere:
        n = len(elsewhere)
        verb = "matches" if n == 1 else "match"
        notice(f'No {genre} resources match "{q}", but {n} in other genres {verb}.')
        st.button("Search all genres", key="all_genres", on_click=set_genre, args=("All genres",))
    elif q:
        notice(f'We could not find anything for "{q}". Try a shorter or more general word, check the spelling, or pick a suggested keyword above.')
    else:
        notice(f"There are no {genre} resources yet. Choose another genre or clear the search.")


def page_search():
    if st.session_state.get("recommendations_view", False):
        page_recommendations()
        return
    if st.session_state.get("featured_resource_view", False):
        page_featured_resource()
        return

    page_header(
        "Search resources",
        "Search by keyword, then narrow the results by genre.",
        hero_class="search-resources-hero",
    )

    # Make sure the session values exist before any widget reads them
    st.session_state.setdefault("search_query", "")
    st.session_state.setdefault("search_genre", "All genres")
    st.session_state.setdefault("search_history", [])

    # Search box, genre filter, and Clear button
    with panel("search"):
        c1, c2 = st.columns([3, 1])
        with c1:
            st.markdown("**Search resources**")
            st.caption("Type one or more words. A resource must match every word.")
            query = st.text_input(
                "Search resources",
                placeholder="Try: podcast, alt text, storyboard",
                key="search_query",
                label_visibility="collapsed",
            )
        with c2:
            st.markdown("**Genre**")
            st.caption("Show only one type of project.")
            genre = st.selectbox(
                "Genre",
                ["All genres"] + GENRES,
                key="search_genre",
                label_visibility="collapsed",
            )
        st.button("Clear search", key="clear_search", on_click=clear_search, help="Empty the search box and show all genres")

    # Save this search so it appears in "Recent searches"
    remember_search(query)

    # Glowing button styling for the featured resources video.
    st.markdown("""
    <style>
    @keyframes search-projects-glow {
      0%, 100% { box-shadow: 0 0 8px 2px rgba(255, 107, 91, .45); }
      50% { box-shadow: 0 0 18px 6px rgba(255, 107, 91, .75); }
    }
    .st-key-search_resources_projects button {
      min-height: 3.25rem;
      width: auto;
      padding: 0.65rem 1.4rem;
      border-radius: 999px !important;
      font-size: 1.25rem;
      font-weight: 700;
      animation: msh-tutor-buddy-glow 1.8s ease-in-out infinite;
    }
    @media (prefers-reduced-motion: reduce) {
      .st-key-search_resources_projects button { animation: none; }
    }
    </style>
    """, unsafe_allow_html=True)

    # Suggested keywords
    st.markdown("**Suggested keywords**")
    cols = st.columns(len(SUGGESTED_KEYWORDS))
    for col, term in zip(cols, SUGGESTED_KEYWORDS):
        col.button(term, key=f"sugg_{term}", on_click=set_query, args=(term,), help=f"Search for {term}", use_container_width=True)

    # Recent searches (only shown once there is a history)
    history = st.session_state["search_history"]
    if history:
        st.markdown("**Recent searches**")
        cols = st.columns(MAX_HISTORY + 1)
        for i, term in enumerate(history):
            cols[i].button(term, key=f"hist_{i}", on_click=set_query, args=(term,), help=f"Search again for {term}", use_container_width=True)
        cols[-1].button("Clear history", key="clear_history", on_click=clear_history, help="Forget recent searches")

    # No keyword and no genre: show featured resources instead of a long list
    if not query.strip() and genre == "All genres":
        featured_title_col, featured_button_col = st.columns([1.2, 1.8], vertical_alignment="center")
        with featured_title_col:
            st.header("Featured resources")
        with featured_button_col:
            _, centered_search_button_col, _ = st.columns([1, 2, 1])
            with centered_search_button_col:
                st.button(
                    "Watch: Resources & Multimodal Projects",
                    key="search_resources_projects",
                    type="secondary",
                    use_container_width=False,
                    help="A video will be added here.",
                )
        st.write(f"Start with these picks, or type a keyword or choose a genre to explore all {len(RESOURCES)} resources.")
        card_grid(
            [r for r in RESOURCES if r.get("featured")],
            lambda resource: render_resource_card(
                resource,
                featured_landing=True,
                related_dialog=True,
            ),
        )

        st.header("Reading and Other Recommendations")
        st.write("Explore recommended books, articles, and videos.")
        card_grid(READING_RECOMMENDATIONS, render_recommendation_card)
        return

    # Otherwise run the search; the count sits in a polite live region for screen readers
    results = search_resources(RESOURCES, query, genre)
    noun = "resource" if len(results) == 1 else "resources"
    detail = (f' for "{esc(query.strip())}"' if query.strip() else "") + (f" in {esc(genre)}" if genre != "All genres" else "")
    st.markdown(f'<div role="status" aria-live="polite"><strong>{len(results)} {noun} found</strong>{detail}</div>', unsafe_allow_html=True)

    if results:
        st.header("Results")
        card_grid(results, render_resource_card)
    else:
        render_empty_state(query, genre)


EXEMPLAR_CATEGORY_DESCRIPTIONS = {
    "Comics": "Explore sequential art that combines panels, images, and words to tell a story or explain an idea.",
    "Digital Story": "Explore personal or researched stories told through combinations of narration, images, sound, and video.",
    "Infographic": "Explore visual explanations that combine information, data, and concise writing.",
    "Podcast": "Explore audio projects built from interviews, narration, sound, and music.",
    "Poster": "Explore visual presentations that summarize research or communicate an argument.",
    "Video Essay": "Explore video-based arguments that combine narration, images, and evidence.",
    "Website": "Explore web projects that organize information and invite readers to navigate or interact.",
    "Newsletter": "Explore newsletter projects that inform a specific audience through writing and design.",
}


def open_exemplar_category(genre):
    """Open a genre view within Browse Exemplars."""
    st.session_state["exemplar_category"] = genre
    st.session_state["exemplar_category_view"] = True


def close_exemplar_category():
    """Return to the Browse Exemplars category list."""
    st.session_state["exemplar_category_view"] = False


def page_exemplars():
    """Show the exemplar category list or one selected category."""
    if st.session_state.get("exemplar_category_view", False):
        genre = st.session_state.get("exemplar_category")
        if genre in EXEMPLAR_GENRES:
            page_header(
                genre,
                EXEMPLAR_CATEGORY_DESCRIPTIONS[genre],
                hero_class="browse-exemplars-hero",
            )
            st.button(
                "Back to Browse Exemplars",
                key="exemplars_back_to_categories",
                on_click=close_exemplar_category,
            )
            shown = sorted(
                (exemplar for exemplar in EXEMPLARS if exemplar["genre"] == genre),
                key=lambda exemplar: exemplar["title"],
            )
            noun = "exemplar" if len(shown) == 1 else "exemplars"
            st.markdown(
                f'<div role="status" aria-live="polite"><strong>{len(shown)} {noun}</strong></div>',
                unsafe_allow_html=True,
            )
            if shown:
                card_grid(shown, render_exemplar)
            else:
                st.info(f"{genre} exemplars will be added here.")
            return

        st.session_state["exemplar_category_view"] = False

    page_header(
        "Browse Exemplars",
        "Choose a project format to explore sample multimodal projects.",
        hero_class="browse-exemplars-hero",
    )

    for start in range(0, len(EXEMPLAR_GENRES), 2):
        columns = st.columns(2)
        for column, genre in zip(columns, EXEMPLAR_GENRES[start:start + 2]):
            count = sum(exemplar["genre"] == genre for exemplar in EXEMPLARS)
            noun = "exemplar" if count == 1 else "exemplars"
            color = EXEMPLAR_GENRE_COLORS[genre]
            with column:
                with card(f"exemplar-category-{slug(genre)}"):
                    st.markdown(
                        f'<span class="badge" style="background:{color}">{esc(genre)}</span>',
                        unsafe_allow_html=True,
                    )
                    st.write(EXEMPLAR_CATEGORY_DESCRIPTIONS[genre])
                    st.caption(f"{count} {noun}")
                    st.button(
                        f"Browse {genre}",
                        key=f"open_exemplar_category_{slug(genre)}",
                        type="primary",
                        on_click=open_exemplar_category,
                        args=(genre,),
                    )


def lesson_plan_to_pdf(plan):
    """Create a print-ready PDF for one lesson plan."""
    from fpdf import FPDF

    pdf = FPDF(orientation="P", unit="mm", format="Letter")
    pdf.set_margins(18, 18, 18)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_title(plan["title"])
    pdf.set_author("The Multimodal Studio Hub")
    pdf.add_page()

    def write_text(text, line_height):
        # multi_cell defaults to moving the cursor to the right edge; reset it
        # after every block so the next block has the full printable width.
        pdf.multi_cell(0, line_height, latin(text), new_x="LMARGIN", new_y="NEXT")

    pdf.set_text_color(45, 30, 79)
    pdf.set_font("Helvetica", "B", 19)
    write_text(plan["title"], 9)
    pdf.set_draw_color(31, 163, 154)
    pdf.set_line_width(1.2)
    y = pdf.get_y() + 1
    pdf.line(18, y, 194, y)
    pdf.ln(5)

    pdf.set_text_color(75, 58, 122)
    pdf.set_font("Helvetica", "B", 10)
    write_text(
        f'Genre: {plan["genre"]}   |   Course level: {plan["level"]}   |   '
        f'Duration: {plan["duration_min"]} minutes',
        6,
    )
    pdf.ln(3)

    def section(heading, body=None, items=None):
        pdf.set_text_color(45, 30, 79)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, latin(heading), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(35, 31, 42)
        pdf.set_font("Helvetica", "", 10)
        if body:
            write_text(body, 5.5)
        if items:
            for index, item in enumerate(items, 1):
                prefix = f"{index}. " if heading == "Learning objectives" else "- "
                write_text(prefix + str(item), 5.5)
        pdf.ln(2)

    section("Description", body=plan["description"])
    section("Learning objectives", items=plan["objectives"])
    section("Preparation", body=plan["prep"])
    section("Materials", items=plan["materials"])

    pdf.set_text_color(45, 30, 79)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Timeline", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(35, 31, 42)
    pdf.set_font("Helvetica", "", 10)
    start = 0
    for minutes, activity in plan["timeline"]:
        write_text(f"{start}-{start + minutes} min: {activity}", 5.5)
        start += minutes
    pdf.ln(2)

    section("Assessment", body=plan["assessment"])
    pdf.set_text_color(90, 81, 112)
    pdf.set_font("Helvetica", "I", 8)
    write_text("Sample plan from Multimodal Studio Hub. Adapt it freely for your course.", 4)
    return bytes(pdf.output())


def lesson_plan_to_docx(plan):
    """Create an editable Word document for one lesson plan."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.8)
    section.right_margin = Inches(0.8)

    title = doc.add_heading(plan["title"], level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    for run in title.runs:
        run.font.color.rgb = RGBColor(45, 30, 79)

    meta = doc.add_paragraph()
    meta_run = meta.add_run(
        f'Genre: {plan["genre"]}  |  Course level: {plan["level"]}  |  '
        f'Duration: {plan["duration_min"]} minutes'
    )
    meta_run.bold = True
    meta_run.font.color.rgb = RGBColor(75, 58, 122)

    def add_section(heading, body=None, items=None, numbered=False):
        doc.add_heading(heading, level=1)
        if body:
            doc.add_paragraph(body)
        if items:
            style = "List Number" if numbered else "List Bullet"
            for item in items:
                doc.add_paragraph(str(item), style=style)

    add_section("Description", body=plan["description"])
    add_section("Learning objectives", items=plan["objectives"], numbered=True)
    add_section("Preparation", body=plan["prep"])
    add_section("Materials", items=plan["materials"])

    doc.add_heading("Timeline", level=1)
    table = doc.add_table(rows=1, cols=2)
    table.style = "Light Shading Accent 1"
    table.rows[0].cells[0].text = "Time"
    table.rows[0].cells[1].text = "Activity"
    start = 0
    for minutes, activity in plan["timeline"]:
        cells = table.add_row().cells
        cells[0].text = f"{start}-{start + minutes} min"
        cells[1].text = str(activity)
        start += minutes

    add_section("Assessment", body=plan["assessment"])
    note = doc.add_paragraph(
        "Sample plan from Multimodal Studio Hub. Adapt it freely for your course."
    )
    for run in note.runs:
        run.italic = True
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(90, 81, 112)

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def plans_to_zip(plans):
    """Bundle PDF and editable Word versions of each lesson plan into one zip."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for plan in plans:
            archive.writestr(f'{plan["id"]}.pdf', lesson_plan_to_pdf(plan))
            archive.writestr(f'{plan["id"]}.docx', lesson_plan_to_docx(plan))
    return buffer.getvalue()


def filter_plans(plans, genre, level, time_range):
    """Apply the three filters; "All ..." and "Any length" mean no filtering. Results are sorted by title."""
    low, high = TIME_BUCKETS.get(time_range, (0, 10_000))
    keep = [p for p in plans
            if (genre == "All genres" or p["genre"] == genre)
            and (level == "All levels" or p["level"] == level)
            and low <= p["duration_min"] <= high]
    return sorted(keep, key=lambda p: p["title"])


def render_plan_card(plan):
    """Preview card: badge, title, level and time, description, expandable plan preview, download button."""
    color = EXEMPLAR_GENRE_COLORS.get(plan["genre"], "#4B3A7A")
    with card(f'plan-{plan["id"]}'):
        st.markdown(f'<span class="badge" style="background:{color}">{esc(plan["genre"])}</span>', unsafe_allow_html=True)
        st.markdown(f'<h3 class="res-title">{esc(plan["title"])}</h3>', unsafe_allow_html=True)
        st.markdown(f'<span class="pill">Level: {esc(plan["level"])}</span><span class="pill">Time: {plan["duration_min"]} minutes</span>',
                    unsafe_allow_html=True)
        st.write(plan["description"])
        with st.expander("Preview plan"):
            st.markdown("**Learning objectives**")
            for obj in plan["objectives"]:
                st.markdown(f"- {obj}")
            st.markdown("**Preparation**")
            st.write(plan["prep"])
            st.markdown("**Timeline**")
            for minutes, activity in plan["timeline"]:
                st.markdown(f"- **{minutes} min:** {activity}")
            st.markdown("**Materials**")
            for item in plan["materials"]:
                st.markdown(f"- {item}")
            st.markdown("**Assessment**")
            st.write(plan["assessment"])
        # Downloads are an instructor tool; everyone else can still preview the plan above
        if auth.has_instructor_access(auth.current_user()):
            try:
                pdf_bytes = lesson_plan_to_pdf(plan)
                docx_bytes = lesson_plan_to_docx(plan)
            except ImportError:
                notice("PDF and Word downloads need the fpdf2 and python-docx packages. Add both to requirements.txt.", "alert", "alert")
                return
            pdf_col, word_col = st.columns(2)
            pdf_col.download_button(f'Download {plan["title"]} (PDF)', data=pdf_bytes, file_name=f'{plan["id"]}.pdf',
                                    mime="application/pdf", key=f'dl_pdf_{plan["id"]}', help="Downloads a print-ready PDF copy", type="primary")
            word_col.download_button(f'Download {plan["title"]} (Word)', data=docx_bytes, file_name=f'{plan["id"]}.docx',
                                     mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                     key=f'dl_docx_{plan["id"]}', help="Editable in Word or Google Docs", type="primary")
        render_related_resources("lesson", plan["genre"], plan["title"])


def render_compact_plan_result(plan):
    """Show a scannable lesson-plan row with full details revealed on demand."""
    with st.container(border=True):
        st.markdown(f'<h3 class="res-title">{esc(plan["title"])}</h3>', unsafe_allow_html=True)
        st.caption(
            f'{plan["genre"]} · Level: {plan["level"]} · '
            f'{plan["duration_min"]} minutes'
        )
        st.write(plan["description"])
        with st.expander("Full lesson plan"):
            st.markdown("**Learning objectives**")
            for objective in plan.get("objectives", []):
                st.markdown(f"- {objective}")
            st.markdown("**Preparation**")
            st.write(plan.get("prep", ""))
            st.markdown("**Timeline**")
            for minutes, activity in plan.get("timeline", []):
                st.markdown(f"- **{minutes} min:** {activity}")
            st.markdown("**Materials**")
            for material in plan.get("materials", []):
                st.markdown(f"- {material}")
            st.markdown("**Assessment**")
            st.write(plan.get("assessment", ""))

            if auth.has_instructor_access(auth.current_user()):
                try:
                    pdf_bytes = lesson_plan_to_pdf(plan)
                    docx_bytes = lesson_plan_to_docx(plan)
                except ImportError:
                    notice(
                        "PDF and Word downloads need the fpdf2 and python-docx packages. Add both to requirements.txt.",
                        "alert",
                        "alert",
                    )
                    return
                pdf_col, word_col = st.columns(2)
                pdf_col.download_button(
                    f'Download {plan["title"]} (PDF)',
                    data=pdf_bytes,
                    file_name=f'{plan["id"]}.pdf',
                    mime="application/pdf",
                    key=f"catalog_dl_pdf_{plan['id']}",
                    help="Downloads a print-ready PDF copy",
                    type="primary",
                )
                word_col.download_button(
                    f'Download {plan["title"]} (Word)',
                    data=docx_bytes,
                    file_name=f'{plan["id"]}.docx',
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    key=f"catalog_dl_docx_{plan['id']}",
                    help="Editable in Word or Google Docs",
                    type="primary",
                )


def lesson_download_message(user):
    """Explain why lesson plan downloads are locked for this user."""
    if auth.is_instructor(user):
        return "Your instructor access is pending review, so lesson plan downloads are not unlocked yet. You can preview every plan."
    return "Lesson plan downloads are available to verified instructors. You can preview every plan."


def open_lesson_category(genre):
    """Open a category within the Lesson Plans page."""
    st.session_state["lesson_category"] = genre
    st.session_state["lesson_category_view"] = True


def close_lesson_category():
    """Return to the Lesson Plans category list."""
    st.session_state["lesson_category_view"] = False


def lesson_plan_modalities(plan):
    """Return the composition modes represented by a lesson plan's project type."""
    by_genre = {
        "Website": ["Written", "Visual", "Interactive"],
        "Infographic": ["Written", "Visual"],
        "Comics": ["Written", "Visual"],
        "Podcast": ["Written", "Audio"],
        "Cross-genre": ["Written", "Visual", "Audio", "Video", "Interactive"],
        "Video Essay": ["Written", "Visual", "Audio", "Video"],
        "Poster": ["Written", "Visual"],
        "Digital Story": ["Written", "Visual", "Audio", "Video"],
        "Newsletter": ["Written", "Visual"],
    }
    return by_genre.get(plan.get("genre"), ["Written"])


def set_lesson_project_type_filter():
    """Apply the selected project type to the Browse All lesson plan catalog."""
    selected = st.session_state.get("lesson_project_type_picker")
    st.session_state["lesson_catalog_project_type"] = (
        selected if selected in LESSON_GENRES else "All project types"
    )


def load_place_based_projects():
    """Load reviewed, anonymized examples used to populate the place-based map."""
    data_path = Path(__file__).resolve().parent / "data" / "place_based_projects.json"
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []


def place_state_or_region(project):
    """Return the broad location label used by the first place selector."""
    return str(project.get("state") or project.get("region") or "Other regions")


def place_city_or_region(project):
    """Return the city or more specific region shown within a selected state."""
    return str(project.get("city") or project.get("region") or place_state_or_region(project))


def reset_place_location_choices():
    """Clear city and project choices when the state or region changes."""
    st.session_state["place_city_choice"] = "Choose a city or region"
    st.session_state["place_project_choice"] = "Choose a project example"


def reset_place_project_choice():
    """Clear the project selection when the city or region changes."""
    st.session_state["place_project_choice"] = "Choose a project example"


def select_place_based_project_from_map():
    """Sync a selected map marker with the state, city, and project selectors."""
    event = st.session_state.get("place_based_project_map")
    try:
        selection = event.get("selection", {})
        objects = selection.get("objects", {}).get("place-based-project-markers", [])
    except (AttributeError, TypeError):
        objects = []
    if objects:
        project = objects[0]
        project_id = project.get("id")
        if project_id:
            st.session_state["place_state_choice"] = place_state_or_region(project)
            st.session_state["place_city_choice"] = place_city_or_region(project)
            st.session_state["place_project_choice"] = str(project_id)


def page_lessons():
    """Show the lesson plan category list or one selected category."""
    user = auth.current_user()
    if st.session_state.get("lesson_category_view", False):
        genre = st.session_state.get("lesson_category")
        if genre in LESSON_GENRES:
            page_header(
                genre,
                LESSON_CATEGORY_DESCRIPTIONS[genre],
                hero_class="lesson-plans-hero",
            )
            st.button(
                "Back to Lesson Plans",
                key="lesson_plans_back_to_categories",
                on_click=close_lesson_category,
            )
            plans = sorted(
                (plan for plan in LESSON_PLANS if plan["genre"] == genre),
                key=lambda plan: plan["title"],
            )
            noun = "lesson plan" if len(plans) == 1 else "lesson plans"
            st.markdown(
                f'<div role="status" aria-live="polite"><strong>{len(plans)} {noun}</strong></div>',
                unsafe_allow_html=True,
            )
            if plans:
                if auth.has_instructor_access(user):
                    st.download_button(
                        f"Download all {len(plans)} shown (PDF + Word ZIP)",
                        data=plans_to_zip(plans),
                        file_name=f"{slug(genre)}-lesson-plans.zip",
                        mime="application/zip",
                        key=f"lesson_category_zip_{slug(genre)}",
                        help="PDF and editable Word files for each lesson plan, bundled in a zip",
                        type="primary",
                    )
                else:
                    notice(lesson_download_message(user))
                card_grid(plans, render_plan_card)
            else:
                st.info(f"{genre} lesson plans will be added here.")
            return

        st.session_state["lesson_category_view"] = False

    page_header(
        "Lesson Plans",
        "Browse adaptable multimodal assignments, or discover how place and community shape project design. Downloads are available to verified instructors.",
        hero_class="lesson-plans-hero",
    )

    st.subheader("Browse All Lesson Plans")
    st.write("Find resources through conventional searching and filtering.")
    with panel("lesson-catalog-filters"):
        filter_cols = st.columns([1.5, 1.15, 1.5, 1.0])
        topic_query = filter_cols[0].text_input(
            "Search by topic",
            key="lesson_catalog_topic",
            placeholder="Topic, audience, or composing task",
        )
        modality_options = sorted({mode for plan in LESSON_PLANS for mode in lesson_plan_modalities(plan)})
        chosen_modalities = filter_cols[1].multiselect(
            "Filter by modality",
            modality_options,
            key="lesson_catalog_modalities",
        )
        objective_options = sorted({objective for plan in LESSON_PLANS for objective in plan.get("objectives", [])})
        chosen_objectives = filter_cols[2].multiselect(
            "Filter by learning objective",
            objective_options,
            key="lesson_catalog_objectives",
        )
        project_type = filter_cols[3].selectbox(
            "Filter by project type",
            ["All project types"] + LESSON_GENRES,
            key="lesson_catalog_project_type",
        )

    query = topic_query.strip().casefold()
    filtered_plans = []
    for plan in LESSON_PLANS:
        searchable = " ".join([
            plan.get("title", ""),
            plan.get("description", ""),
            plan.get("genre", ""),
            " ".join(plan.get("objectives", [])),
        ]).casefold()
        if query and query not in searchable:
            continue
        plan_modalities = lesson_plan_modalities(plan)
        if chosen_modalities and not set(chosen_modalities).intersection(plan_modalities):
            continue
        if chosen_objectives and not set(chosen_objectives).intersection(plan.get("objectives", [])):
            continue
        if project_type != "All project types" and plan.get("genre") != project_type:
            continue
        filtered_plans.append(plan)

    st.caption(f"{len(filtered_plans)} lesson plan{'s' if len(filtered_plans) != 1 else ''} match the current filters.")
    if filtered_plans:
        filter_signature = (
            query,
            tuple(sorted(chosen_modalities)),
            tuple(sorted(chosen_objectives)),
            project_type,
        )
        if st.session_state.get("lesson_catalog_filter_signature") != filter_signature:
            st.session_state["lesson_catalog_filter_signature"] = filter_signature
            st.session_state["lesson_catalog_visible_count"] = 4

        visible_count = min(
            len(filtered_plans),
            max(4, int(st.session_state.get("lesson_catalog_visible_count", 4))),
        )
        visible_plans = sorted(filtered_plans, key=lambda plan: plan["title"])[:visible_count]
        st.caption(f"Showing {len(visible_plans)} of {len(filtered_plans)} matching lesson plans.")
        for plan in visible_plans:
            render_compact_plan_result(plan)

        remaining = len(filtered_plans) - len(visible_plans)
        if remaining:
            reveal_count = min(4, remaining)
            if st.button(
                f"Show {reveal_count} more lesson plan{'s' if reveal_count != 1 else ''}",
                key="lesson_catalog_show_more",
            ):
                st.session_state["lesson_catalog_visible_count"] = len(visible_plans) + reveal_count
                st.rerun()
    else:
        st.info("No lesson plans match those filters. Try clearing one or more filters.")

    st.subheader("Explore Project-Based Lesson Plans")
    st.write(
        "Explore a collection of project-based lesson plans designed for English composition courses. "
        "These projects engage students in authentic writing and communication tasks involving digital storytelling, "
        "visual rhetoric, podcasting, video essays, research-based writing, and community-engaged composition. "
        "Browse projects by type, learning objectives, or modality to discover adaptable instructional activities, "
        "teaching resources, and assessment materials that support multimodal composing."
    )
    st.caption("Use the catalog above to search by topic and filter by modality, learning objective, or project type.")
    st.markdown("**Explore by project type**")
    selected_project_type = st.selectbox(
        "Choose a project type to filter the lesson plan catalog",
        ["Choose a project type"] + LESSON_GENRES,
        key="lesson_project_type_picker",
        on_change=set_lesson_project_type_filter,
    )
    if selected_project_type != "Choose a project type":
        count = sum(plan["genre"] == selected_project_type for plan in LESSON_PLANS)
        noun = "lesson plan" if count == 1 else "lesson plans"
        color = EXEMPLAR_GENRE_COLORS.get(selected_project_type, "#4B3A7A")
        with card(f"lesson-project-type-{slug(selected_project_type)}"):
            st.markdown(
                f'<span class="badge" style="background:{color}">{esc(selected_project_type)}</span>',
                unsafe_allow_html=True,
            )
            st.write(LESSON_CATEGORY_DESCRIPTIONS[selected_project_type])
            st.caption(f"{count} matching {noun}; the Browse All catalog above is filtered to this project type.")

    st.subheader("Explore Projects by Place")
    st.write(
        "This feature complements existing lesson plan browsing. Each map marker displays a brief, anonymized "
        "project example, including its geographical context, project type, learning objectives, and a link to the "
        "corresponding lesson plan. This feature provides instructors with an additional pathway for discovering "
        "teaching resources while illustrating how geographical and community contexts can inform multimodal composition."
    )

    place_projects = load_place_based_projects()
    usable_projects = []
    for project in place_projects:
        try:
            latitude = float(project["latitude"])
            longitude = float(project["longitude"])
        except (KeyError, TypeError, ValueError):
            continue
        if project.get("id") and -90 <= latitude <= 90 and -180 <= longitude <= 180:
            usable_projects.append({**project, "latitude": latitude, "longitude": longitude})

    project_by_id = {str(project["id"]): project for project in usable_projects}
    if not usable_projects:
        st.info(
            "No place-based project examples have been added yet. The map and dropdowns will show curated, "
            "anonymized examples after location and project details are added."
        )

    with st.expander("View an interactive map", expanded=False):
        if not usable_projects:
            empty_map = pdk.Deck(
                layers=[],
                initial_view_state=pdk.ViewState(latitude=39.5, longitude=-98.35, zoom=3, pitch=0),
                map_style=None,
            )
            st.pydeck_chart(
                empty_map,
                key="place_based_project_map_empty",
                height=420,
                alt="Interactive map reserved for anonymized place-based multimodal project examples.",
            )
        else:
            marker_layer_id = "place-based-project-markers"
            place_layer = pdk.Layer(
                "ScatterplotLayer",
                data=usable_projects,
                id=marker_layer_id,
                get_position="[longitude, latitude]",
                get_radius=10000,
                get_fill_color="[255, 107, 91, 210]",
                get_line_color="[45, 30, 79, 255]",
                line_width_min_pixels=1,
                pickable=True,
                auto_highlight=True,
            )
            center_lat = sum(project["latitude"] for project in usable_projects) / len(usable_projects)
            center_lon = sum(project["longitude"] for project in usable_projects) / len(usable_projects)
            place_deck = pdk.Deck(
                layers=[place_layer],
                initial_view_state=pdk.ViewState(
                    latitude=center_lat,
                    longitude=center_lon,
                    zoom=3 if len(usable_projects) > 1 else 5,
                    pitch=0,
                ),
                tooltip={"text": "{region}\\n{project_type}"},
                map_style=None,
            )
            st.pydeck_chart(
                place_deck,
                on_select=select_place_based_project_from_map,
                selection_mode="single-object",
                key="place_based_project_map",
                height=480,
                alt="Interactive map of anonymized place-based multimodal project examples. Select a marker for details.",
            )

    with st.expander("Select a location or region", expanded=False):
        if usable_projects:
            state_options = sorted({place_state_or_region(project) for project in usable_projects})
            state_counts = {
                state: sum(place_state_or_region(project) == state for project in usable_projects)
                for state in state_options
            }
            selected_state = st.selectbox(
                "State or region",
                options=["Choose a state or region"] + state_options,
                format_func=lambda state: (
                    state
                    if state == "Choose a state or region"
                    else f"{state} · {state_counts[state]} project{'s' if state_counts[state] != 1 else ''}"
                ),
                key="place_state_choice",
                on_change=reset_place_location_choices,
            )
            if selected_state != "Choose a state or region":
                city_options = sorted({
                    place_city_or_region(project)
                    for project in usable_projects
                    if place_state_or_region(project) == selected_state
                })
            else:
                city_options = []
            city_counts = {
                city: sum(
                    place_state_or_region(project) == selected_state
                    and place_city_or_region(project) == city
                    for project in usable_projects
                )
                for city in city_options
            }

            selected_city = st.selectbox(
                "City or region",
                options=["Choose a city or region"] + city_options,
                format_func=lambda city: (
                    city
                    if city == "Choose a city or region"
                    else f"{city} · {city_counts[city]} project{'s' if city_counts[city] != 1 else ''}"
                ),
                disabled=not city_options,
                key="place_city_choice",
                on_change=reset_place_project_choice,
            )
            matching_projects = [
                project for project in usable_projects
                if selected_state != "Choose a state or region"
                and selected_city != "Choose a city or region"
                and place_state_or_region(project) == selected_state
                and place_city_or_region(project) == selected_city
            ]

            selected_project = None
            if len(matching_projects) == 1:
                selected_project = matching_projects[0]
            elif len(matching_projects) > 1:
                project_ids = [str(project["id"]) for project in matching_projects]
                selected_id = st.selectbox(
                    "Project example",
                    options=["Choose a project example"] + project_ids,
                    key="place_project_choice",
                    format_func=lambda project_id: (
                        "Choose a project example"
                        if project_id == "Choose a project example"
                        else next(
                            (
                                str(project.get("title") or project.get("project_type") or "Project example")
                                for project in matching_projects
                                if str(project["id"]) == project_id
                            ),
                            "Project example",
                        )
                    ),
                )
                selected_project = next(
                    (
                        project for project in matching_projects
                        if str(project["id"]) == selected_id
                    ),
                    None,
                )
        else:
            selected_project = None
            if place_projects:
                st.caption("Place-based examples need valid map coordinates before locations can be selected.")
            else:
                st.caption("State and city choices will appear here when approved place-based examples are added.")

    with st.expander("Read a brief project description", expanded=False):
        if selected_project:
            st.caption(selected_project.get("region", "Location or region not specified"))
            st.markdown(f"**Project type:** {esc(selected_project.get('project_type', 'Not specified'))}")
            st.write(selected_project.get("description", ""))
        else:
            st.caption("Select a location or region to view its anonymized project description.")

    with st.expander("Identify relevant learning objectives", expanded=False):
        if selected_project and selected_project.get("objectives"):
            for objective in selected_project["objectives"]:
                st.markdown(f"- {esc(objective)}")
        else:
            st.caption("Learning objectives will appear here after you select a project example.")

    with st.expander("Access the corresponding lesson plan", expanded=False):
        if selected_project:
            related_plan = next(
                (plan for plan in LESSON_PLANS if plan.get("id") == selected_project.get("lesson_plan_id")),
                None,
            )
            if related_plan:
                st.markdown(f"**{esc(related_plan['title'])}**")
                render_plan_card(related_plan)
            else:
                st.info("A corresponding lesson plan has not been linked to this example yet.")
        else:
            st.caption("Select a place-based project example to view its corresponding lesson plan.")


def rubric_total(rubric):
    """Total points available across all criteria."""
    return sum(c["max_points"] for c in rubric["criteria"])


def latin(text):
    """PDF core fonts only support Latin-1; replace anything else so generation never fails."""
    return str(text).encode("latin-1", "replace").decode("latin-1")


def rubric_table_html(rubric):
    """Preview table: criteria down the side, performance levels across, points shown in every cell."""
    head = '<tr><th scope="col">Criterion</th>' + "".join(f'<th scope="col">{esc(n)}</th>' for n, _ in PERFORMANCE_LEVELS) + "</tr>"
    rows = ""
    for c in rubric["criteria"]:
        cells = "".join(
            f'<td><strong>{level_points(c["max_points"], share)} pts</strong> {esc(d)}</td>'
            for (_, share), d in zip(PERFORMANCE_LEVELS, c["descriptors"])
        )
        rows += f'<tr><th scope="row" class="crit">{esc(c["name"])} ({c["max_points"]} pts)</th>{cells}</tr>'
    return f'<div class="table-wrap"><table class="rubric" aria-label="{esc(rubric["title"])}">{head}{rows}</table></div>'


def rubric_to_pdf(rubric):
    """Landscape US Letter PDF with a blank Score column and total line, ready to print and mark."""
    from fpdf import FPDF  # imported here so the other pages still work if the package is missing
    from fpdf.fonts import FontFace

    pdf = FPDF(orientation="L", unit="mm", format="Letter")
    pdf.set_margins(12, 12, 12)
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 9, latin(rubric["title"]), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, latin(rubric["description"]), new_x="LMARGIN", new_y="NEXT")
    total = rubric_total(rubric)
    pdf.cell(0, 7, latin(f'Genre: {rubric["genre"]}      Total: {total} points      Student: ______________________________'),
             new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.set_font("Helvetica", "", 10)
    header_style = FontFace(emphasis="BOLD", color=(255, 255, 255), fill_color=(22, 33, 62))
    with pdf.table(col_widths=(36, 48, 48, 48, 48, 27), headings_style=header_style, line_height=5.2, text_align="LEFT") as table:
        header = table.row()
        for label in ["Criterion"] + [name for name, _ in PERFORMANCE_LEVELS] + ["Score"]:
            header.cell(label)
        for c in rubric["criteria"]:
            row = table.row()
            row.cell(latin(f'{c["name"]} ({c["max_points"]} pts)'))
            for (_, share), d in zip(PERFORMANCE_LEVELS, c["descriptors"]):
                row.cell(latin(f'{level_points(c["max_points"], share)} pts: {d}'))
            row.cell(f'____ / {c["max_points"]}')
        last = table.row()
        last.cell("Total score", colspan=5, align="R")
        last.cell(f"____ / {total}")
    return bytes(pdf.output())


def rubric_to_docx(rubric):
    """Editable Word version: landscape, same table as the PDF, header row shaded."""
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    section = doc.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = Inches(11), Inches(8.5)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(section, side, Inches(0.6))

    doc.add_heading(rubric["title"], level=1)
    doc.add_paragraph(rubric["description"])
    total = rubric_total(rubric)
    doc.add_paragraph(f'Genre: {rubric["genre"]}     Total: {total} points     Student: ______________________________')

    table = doc.add_table(rows=1, cols=len(PERFORMANCE_LEVELS) + 2)
    table.style = "Table Grid"

    def shade(cell, fill):
        """Cell background (shading type CLEAR with a fill color, as Word expects)."""
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill)
        cell._tc.get_or_add_tcPr().append(shd)

    for cell, label in zip(table.rows[0].cells, ["Criterion"] + [n for n, _ in PERFORMANCE_LEVELS] + ["Score"]):
        shade(cell, "16213E")
        run = cell.paragraphs[0].add_run(label)
        run.bold = True
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(255, 255, 255)

    for c in rubric["criteria"]:
        cells = table.add_row().cells
        shade(cells[0], "EEF2F6")
        name_run = cells[0].paragraphs[0].add_run(f'{c["name"]} ({c["max_points"]} pts)')
        name_run.bold = True
        name_run.font.size = Pt(10)
        for cell, (_, share), d in zip(cells[1:], PERFORMANCE_LEVELS, c["descriptors"]):
            pts = cell.paragraphs[0].add_run(f'{level_points(c["max_points"], share)} pts: ')
            pts.bold = True
            pts.font.size = Pt(10)
            cell.paragraphs[0].add_run(d).font.size = Pt(10)
        cells[-1].paragraphs[0].add_run(f'____ / {c["max_points"]}').font.size = Pt(10)

    last = table.add_row().cells
    merged = last[0].merge(last[-2])
    merged.paragraphs[0].add_run("Total score").bold = True
    merged.paragraphs[0].alignment = 2  # right-aligned
    last[-1].paragraphs[0].add_run(f"____ / {total}").bold = True

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def render_rubric_card(rubric):
    """Card: badge, title, point total, preview expander, and PDF / Word download buttons."""
    color = EXEMPLAR_GENRE_COLORS.get(rubric["genre"], "#4B3A7A")
    total = rubric_total(rubric)
    with card(f'rubric-{rubric["id"]}'):
        st.markdown(f'<span class="badge" style="background:{color}">{esc(rubric["genre"])}</span>', unsafe_allow_html=True)
        st.markdown(f'<h3 class="res-title">{esc(rubric["title"])}</h3>', unsafe_allow_html=True)
        st.markdown(f'<span class="pill">Total: {total} points</span><span class="pill">{len(rubric["criteria"])} criteria</span>'
                    f'<span class="pill">{len(PERFORMANCE_LEVELS)} performance levels</span>', unsafe_allow_html=True)
        st.write(rubric["description"])
        render_related_resources("rubric", rubric["genre"], rubric["title"])
        with st.expander("Preview rubric"):
            levels = ", ".join(f"{name} {round(share * 100)}%" for name, share in PERFORMANCE_LEVELS)
            st.caption(f"Each level earns a share of the criterion's points: {levels}.")
            st.markdown(rubric_table_html(rubric), unsafe_allow_html=True)
        try:
            pdf_bytes, docx_bytes = rubric_to_pdf(rubric), rubric_to_docx(rubric)
        except ImportError:
            notice("PDF and Word downloads need the fpdf2 and python-docx packages. Add both to requirements.txt.", "alert", "alert")
            return
        c1, c2 = st.columns(2)
        c1.download_button(f'Download {rubric["title"]} (PDF)', data=pdf_bytes, file_name=f'{rubric["id"]}.pdf',
                           mime="application/pdf", key=f'pdf_{rubric["id"]}', help="Print-ready, landscape", type="primary")
        c2.download_button(f'Download {rubric["title"]} (Word)', data=docx_bytes, file_name=f'{rubric["id"]}.docx',
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                           key=f'docx_{rubric["id"]}', help="Editable in Word or Google Docs", type="primary")


def open_rubric_category(genre):
    """Open a rubric category inside the Rubrics page."""
    st.session_state["rubric_category"] = genre
    st.session_state["rubric_category_view"] = True


def close_rubric_category():
    """Return to the Rubrics category list."""
    st.session_state["rubric_category_view"] = False


def page_rubrics():
    """Show rubric category cards or one selected category."""
    if st.session_state.get("rubric_category_view", False):
        genre = st.session_state.get("rubric_category")
        if genre in RUBRIC_GENRES:
            category_label = next(
                label for category_genre, label in RUBRIC_CATEGORIES
                if category_genre == genre
            )
            rubrics = [rubric for rubric in RUBRICS if rubric["genre"] == genre]
            description = (
                rubrics[0]["description"]
                if rubrics
                else f"{category_label} resources will be added here."
            )
            page_header(category_label, description, hero_class="rubrics-hero")
            st.button(
                "Back to Rubrics",
                key="rubrics_back_to_categories",
                on_click=close_rubric_category,
            )
            noun = "rubric" if len(rubrics) == 1 else "rubrics"
            st.markdown(
                f'<div role="status" aria-live="polite"><strong>{len(rubrics)} {noun}</strong></div>',
                unsafe_allow_html=True,
            )
            if rubrics:
                for rubric in rubrics:
                    render_rubric_card(rubric)
            else:
                st.info(f"{category_label} resources will be added here.")
            return

        st.session_state["rubric_category_view"] = False

    page_header(
        "Rubrics",
        "Choose a project format to preview its rubric and download a PDF or Word copy.",
        hero_class="rubrics-hero",
    )

    for start_index in range(0, len(RUBRIC_CATEGORIES), 2):
        columns = st.columns(2)
        for column, (genre, label) in zip(
            columns,
            RUBRIC_CATEGORIES[start_index:start_index + 2],
        ):
            rubric = next(
                (item for item in RUBRICS if item["genre"] == genre),
                None,
            )
            color = EXEMPLAR_GENRE_COLORS.get(genre, "#4B3A7A")
            with column:
                with card(f"rubric-category-{slug(genre)}"):
                    st.markdown(
                        f'<span class="badge" style="background:{color}">{esc(label)}</span>',
                        unsafe_allow_html=True,
                    )
                    if rubric:
                        st.write(rubric["description"])
                        st.caption("1 rubric")
                    else:
                        st.write(f"{label} resources will be added here.")
                        st.caption("No rubrics yet")
                    st.button(
                        f"Browse {label}",
                        key=f"open_rubric_category_{slug(genre)}",
                        type="primary",
                        on_click=open_rubric_category,
                        args=(genre,),
                    )


# ---------------------------------------------------------------------------
# 6. ROUTER AND SIDEBAR
# The sidebar radio stores the current page in st.session_state["nav"];
# PAGES maps each label to the function that draws it.
# ---------------------------------------------------------------------------
def page_project_space():
    """Render collaborative projects for the current signed-in user."""
    projects.render_projects_page(auth.current_user())


PAGES = {
    "Home": page_home,
    "Search Resources": page_search,
    "Browse Exemplars": page_exemplars,
    "Project Space": page_project_space,
    "Lesson Plans": page_lessons,
    "Rubrics": page_rubrics,
    "About": page_about,
}


def render_copyright_footer():
    """Show the site copyright notice at the bottom of the current page."""
    st.markdown(
        '<footer class="site-footer">Copyright &copy; 2026 The Multimodal Studio Hub. All Rights Reserved&nbsp;&nbsp;<a href="https://youtube.com/@multimodalstudiohub?si=kDx4PdJnNcc1ypE1" target="_blank" rel="noopener noreferrer" aria-label="Visit Multimodal Studio Hub on YouTube" title="Visit Multimodal Studio Hub on YouTube" style="display:inline-flex;align-items:center;vertical-align:middle;color:#FF0000;text-decoration:none;"><svg aria-hidden="true" width="24" height="17" viewBox="0 0 24 17" xmlns="http://www.w3.org/2000/svg" style="display:block;"><rect width="24" height="17" rx="4" fill="#FF0000"/><path d="M10 4.5L16 8.5L10 12.5V4.5Z" fill="#FFFFFF"/></svg></a></footer>',
        unsafe_allow_html=True,
    )


def show_welcome_splash():
    """Show only the welcome intro until the visitor chooses to continue."""
    if st.session_state.get("welcome_splash_shown"):
        return

    st.html("""
    <div class="hero hero-home welcome-splash">
      <h1 class="hero-title">Welcome to the Multimodal Studio Hub</h1>
      <p>Explore resources for creating, teaching, and learning through text, audio, video, and interactive media.</p>
    </div>
    """)

    with st.container(horizontal=True, horizontal_alignment="center"):
        if st.button(
            "Introducing the Multimodal Studio Hub",
            key="open_intro_video_dialog",
            width="content",
        ):
            show_intro_video_dialog()

    components.html(
        """
        <script>
        try {
          const appWindow = window.parent;
          const appDocument = appWindow.document;
          const button = appDocument.querySelector(".st-key-open_intro_video_dialog button");
          if (button && !button.parentElement.querySelector(".msh-intro-thinking-installed")) {
            const row = button.parentElement;
            row.style.display = "flex";
            row.style.alignItems = "center";
            row.style.justifyContent = "center";
            row.style.gap = "10px";

            const thinking = appDocument.createElement("span");
            thinking.className = "msh-intro-thinking-installed msh-intro-thinking-pulse";
            thinking.textContent = "🤔";
            thinking.setAttribute("aria-hidden", "true");
            row.insertBefore(thinking, button);

            const style = appDocument.createElement("style");
            style.textContent = [
              "@keyframes msh-intro-thinking-nudge {0%,100%{transform:translateX(0) scale(1)}50%{transform:translateX(4px) scale(1.04)}}",
              ".msh-intro-thinking-pulse{display:inline-flex;font-size:1.45rem;line-height:1;animation:msh-intro-thinking-nudge 1.8s ease-in-out infinite}",
              "@media(prefers-reduced-motion:reduce){.msh-intro-thinking-pulse{animation:none!important}}"
            ].join("");
            appDocument.head.appendChild(style);

            if (appWindow.matchMedia("(pointer: fine) and (prefers-reduced-motion: no-preference)").matches) {
              appDocument.addEventListener("pointermove", (event) => {
                const rect = button.getBoundingClientRect();
                const x = Math.max(-1, Math.min(1, (event.clientX - (rect.left + rect.width / 2)) / (rect.width / 2)));
                const y = Math.max(-1, Math.min(1, (event.clientY - (rect.top + rect.height / 2)) / (rect.height / 2)));
                thinking.style.marginLeft = (x * 3).toFixed(1) + "px";
                thinking.style.marginTop = (y * 2).toFixed(1) + "px";
              });
            }
          }
        } catch (error) {
          // The Streamlit component sandbox may block access to the parent page.
        }
        </script>
        """,
        height=0,
    )

    st.markdown('<div style="height: 8rem;"></div>', unsafe_allow_html=True)
    time.sleep(2)
    st.markdown(
        """
        <style>
        .st-key-welcome_begin button {
            min-height: 72px !important;
            padding: 22px 36px !important;
            font-size: 1.5rem !important;
            line-height: 1.2 !important;
        }
        .st-key-welcome_begin button p {
            font-size: 1.5rem !important;
        }
        .st-key-welcome_learn_more button {
            min-height: 36px !important;
            padding: 11px 18px !important;
            font-size: .75rem !important;
            line-height: 1.2 !important;
        }
        .st-key-welcome_learn_more button p {
            font-size: .75rem !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    with st.container(horizontal=True, horizontal_alignment="center", gap="medium"):
        if st.button(
            "Returning? Sign in",
            key="welcome_begin",
            type="primary",
            width="content",
        ):
            st.session_state["welcome_splash_shown"] = True
            st.session_state["auth_tab"] = "Log in"
            st.rerun()

        if st.button(
            "New? Join Now",
            key="welcome_learn_more",
            width="content",
        ):
            st.session_state["welcome_splash_shown"] = True
            st.session_state["auth_tab"] = "Sign up"
            st.rerun()

    components.html(
        """
        <script>
        try {
          const appWindow = window.parent;
          const appDocument = appWindow.document;
          const button = appDocument.querySelector(".st-key-welcome_learn_more button");
          if (button && !button.parentElement.querySelector(".msh-signup-hands-installed")) {
            const row = button.parentElement;
            row.style.display = "flex";
            row.style.alignItems = "center";
            row.style.justifyContent = "center";
            row.style.gap = "10px";

            const makeHand = (emoji, side) => {
              const holder = appDocument.createElement("span");
              holder.className = "msh-signup-hand msh-signup-hand-" + side;
              holder.setAttribute("aria-hidden", "true");
              const pulse = appDocument.createElement("span");
              pulse.className = "msh-signup-hand-pulse";
              pulse.textContent = emoji;
              holder.appendChild(pulse);
              return holder;
            };
            const leftHand = makeHand("👉", "left");
            const rightHand = makeHand("👈", "right");
            leftHand.classList.add("msh-signup-hands-installed");
            button.parentElement.insertBefore(leftHand, button);
            row.appendChild(rightHand);

            const style = appDocument.createElement("style");
            style.textContent = [
              "@keyframes msh-signup-nudge-right {0%,100%{transform:translateX(0) scale(1)}50%{transform:translateX(4px) scale(1.04)}}",
              "@keyframes msh-signup-nudge-left {0%,100%{transform:translateX(0) scale(1)}50%{transform:translateX(-4px) scale(1.04)}}",
              ".msh-signup-hand{display:inline-flex;font-size:1.45rem;line-height:1}",
              ".msh-signup-hand-left .msh-signup-hand-pulse{display:inline-block;animation:msh-signup-nudge-right 1.8s ease-in-out infinite}",
              ".msh-signup-hand-right .msh-signup-hand-pulse{display:inline-block;animation:msh-signup-nudge-left 1.8s ease-in-out infinite}",
              "@media(prefers-reduced-motion:reduce){.msh-signup-hand-pulse{animation:none!important}}"
            ].join("");
            appDocument.head.appendChild(style);

            if (appWindow.matchMedia("(pointer: fine) and (prefers-reduced-motion: no-preference)").matches) {
              appDocument.addEventListener("pointermove", (event) => {
                const rect = button.getBoundingClientRect();
                const x = Math.max(-1, Math.min(1, (event.clientX - (rect.left + rect.width / 2)) / (rect.width / 2)));
                const y = Math.max(-1, Math.min(1, (event.clientY - (rect.top + rect.height / 2)) / (rect.height / 2)));
                leftHand.style.marginLeft = (x * 3).toFixed(1) + "px";
                leftHand.style.marginTop = (y * 2).toFixed(1) + "px";
                rightHand.style.marginRight = (-x * 3).toFixed(1) + "px";
                rightHand.style.marginTop = (y * 2).toFixed(1) + "px";
              });
            }
          }
        } catch (error) {
          // The Streamlit component sandbox may block access to the parent page.
        }
        </script>
        """,
        height=0,
    )

    with st.container(horizontal=True, horizontal_alignment="center"):
        if st.button(
            "Continue as a Guest",
            key="welcome_guest",
            width="content",
        ):
            st.session_state["welcome_splash_shown"] = True
            st.session_state["guest_mode"] = True
            st.session_state["nav"] = "About"
            st.session_state["top_nav"] = "About"
            st.session_state.pop("guest_requested_page", None)
            st.rerun()

    components.html(
        """
        <script>
        try {
          const appWindow = window.parent;
          const appDocument = appWindow.document;
          const button = appDocument.querySelector(".st-key-welcome_guest button");
          if (button && !button.parentElement.querySelector(".msh-guest-walker-installed")) {
            const row = button.parentElement;
            row.style.display = "flex";
            row.style.flexDirection = "column";
            row.style.alignItems = "center";
            row.style.justifyContent = "center";
            row.style.gap = "8px";

            const walker = appDocument.createElement("span");
            walker.className = "msh-guest-walker msh-guest-walker-installed";
            walker.textContent = "🚶";
            walker.setAttribute("aria-hidden", "true");
            row.appendChild(walker);

            const style = appDocument.createElement("style");
            style.textContent = [
              "@keyframes msh-guest-walker-nudge {0%,100%{transform:translate(var(--mouse-x,0px),var(--mouse-y,0px))}50%{transform:translate(var(--mouse-x,0px),calc(var(--mouse-y,0px) - 4px))}}",
              ".msh-guest-walker{display:inline-flex;font-size:1.45rem;line-height:1;animation:msh-guest-walker-nudge 1.8s ease-in-out infinite}",
              "@media(prefers-reduced-motion:reduce){.msh-guest-walker{animation:none!important;transform:none!important}}"
            ].join("");
            appDocument.head.appendChild(style);

            if (appWindow.matchMedia("(pointer: fine) and (prefers-reduced-motion: no-preference)").matches) {
              appDocument.addEventListener("pointermove", (event) => {
                const rect = button.getBoundingClientRect();
                const x = Math.max(-1, Math.min(1, (event.clientX - (rect.left + rect.width / 2)) / (rect.width / 2)));
                const y = Math.max(-1, Math.min(1, (event.clientY - (rect.top + rect.height / 2)) / (rect.height / 2)));
                walker.style.setProperty("--mouse-x", (x * 3).toFixed(1) + "px");
                walker.style.setProperty("--mouse-y", (y * 2).toFixed(1) + "px");
              });
            }
          }
        } catch (error) {
          // The Streamlit component sandbox may block access to the parent page.
        }
        </script>
        """,
        height=0,
    )

    render_copyright_footer()


def install_sitewide_emoji_motion():
    """Add accessible, restrained motion to emoji after the splash screen."""
    components.html(
        """
        <script>
        (() => {
        try {
          const appWindow = window.parent;
          const appDocument = appWindow.document;
          if (appDocument.querySelector(".welcome-splash")) return;

          if (appWindow.__mshScanEmojiMotion) {
            appWindow.__mshScanEmojiMotion();
            return;
          }

          const reducedMotion = appWindow.matchMedia("(prefers-reduced-motion: reduce)");
          const finePointer = appWindow.matchMedia("(pointer: fine)");
          const style = appDocument.createElement("style");
          style.textContent = [
            "@keyframes msh-emoji-gentle-nudge {0%,100%{transform:translate(0,0)}50%{transform:translate(var(--msh-nudge-x,0px),calc(var(--msh-nudge-y,0px) - 1px))}}",
            ".msh-emoji-motion{display:inline-block;vertical-align:baseline;transform:translate3d(var(--msh-pointer-x,0px),var(--msh-pointer-y,0px),0);transition:transform .16s ease-out;will-change:transform}",
            ".msh-emoji-motion__glyph{display:inline-block;animation:msh-emoji-gentle-nudge 2.2s ease-in-out infinite}",
            "@media(prefers-reduced-motion:reduce){.msh-emoji-motion,.msh-emoji-motion__glyph{animation:none!important;transition:none!important;transform:none!important;will-change:auto!important}}"
          ].join("");
          appDocument.head.appendChild(style);

          const emojiPattern = /(?:\\p{Regional_Indicator}{2}|[#*0-9]\\uFE0F?\\u20E3|\\p{Extended_Pictographic}(?:\\uFE0F|\\uFE0E)?(?:\\p{Emoji_Modifier}|\\uFE0F|\\uFE0E|\\u200D\\p{Extended_Pictographic}(?:\\uFE0F|\\uFE0E)?)*))/gu;
          const excludedTags = new Set(["SCRIPT", "STYLE", "TEXTAREA", "INPUT", "OPTION", "NOSCRIPT"]);
          const interactiveSelector = "button, a[href], [role='button']";
          const wrappers = new Set();
          let framePending = false;
          let lastPointer = null;

          function isVisible(element) {
            const rect = element.getBoundingClientRect();
            return rect.width > 0 && rect.height > 0;
          }

          function nearestAction(element) {
            const parentAction = element.closest(interactiveSelector);
            if (parentAction && isVisible(parentAction)) return parentAction;

            const from = element.getBoundingClientRect();
            const fromX = from.left + from.width / 2;
            const fromY = from.top + from.height / 2;
            let nearest = null;
            let bestDistance = Infinity;
            for (const action of appDocument.querySelectorAll(interactiveSelector)) {
              if (!isVisible(action)) continue;
              const rect = action.getBoundingClientRect();
              const dx = rect.left + rect.width / 2 - fromX;
              const dy = rect.top + rect.height / 2 - fromY;
              const distance = dx * dx + dy * dy;
              if (distance < bestDistance) {
                nearest = action;
                bestDistance = distance;
              }
            }
            return nearest;
          }

          function setNudge(wrapper) {
            const glyph = wrapper.firstElementChild;
            if (!glyph) return;
            const action = nearestAction(wrapper);
            if (!action) {
              glyph.style.setProperty("--msh-nudge-x", "0px");
              glyph.style.setProperty("--msh-nudge-y", "-1px");
              return;
            }
            const from = wrapper.getBoundingClientRect();
            const to = action.getBoundingClientRect();
            const dx = to.left + to.width / 2 - (from.left + from.width / 2);
            const dy = to.top + to.height / 2 - (from.top + from.height / 2);
            const length = Math.hypot(dx, dy) || 1;
            glyph.style.setProperty("--msh-nudge-x", (dx / length * 2).toFixed(1) + "px");
            glyph.style.setProperty("--msh-nudge-y", (dy / length * 2).toFixed(1) + "px");
          }

          function wrapTextNode(node) {
            const parent = node.parentElement;
            if (!parent || parent.closest(".msh-emoji-motion") || excludedTags.has(parent.tagName)) return;
            if (parent.isContentEditable || parent.closest("[contenteditable='true']")) return;

            const value = node.nodeValue;
            emojiPattern.lastIndex = 0;
            if (!emojiPattern.test(value)) return;
            emojiPattern.lastIndex = 0;

            const fragment = appDocument.createDocumentFragment();
            const createdWrappers = [];
            let lastIndex = 0;
            for (const match of value.matchAll(emojiPattern)) {
              if (match.index > lastIndex) fragment.appendChild(appDocument.createTextNode(value.slice(lastIndex, match.index)));
              const wrapper = appDocument.createElement("span");
              wrapper.className = "msh-emoji-motion";
              const glyph = appDocument.createElement("span");
              glyph.className = "msh-emoji-motion__glyph";
              glyph.textContent = match[0];
              wrapper.appendChild(glyph);
              fragment.appendChild(wrapper);
              wrappers.add(wrapper);
              createdWrappers.push(wrapper);
              lastIndex = match.index + match[0].length;
            }
            if (lastIndex < value.length) fragment.appendChild(appDocument.createTextNode(value.slice(lastIndex)));
            node.parentNode.replaceChild(fragment, node);
            createdWrappers.forEach(setNudge);
          }

          function scan(root) {
            if (!root) return;
            if (root.nodeType === Node.TEXT_NODE) {
              wrapTextNode(root);
              return;
            }
            if (root.nodeType === Node.ELEMENT_NODE && root.closest && root.closest(".msh-emoji-motion")) return;
            const walker = appDocument.createTreeWalker(root, NodeFilter.SHOW_TEXT);
            const textNodes = [];
            while (walker.nextNode()) textNodes.push(walker.currentNode);
            textNodes.forEach(wrapTextNode);
            wrappers.forEach((wrapper) => {
              if (!wrapper.isConnected) wrappers.delete(wrapper);
            });
          }

          function applyPointerResponse() {
            framePending = false;
            if (!lastPointer || reducedMotion.matches || !finePointer.matches) return;
            wrappers.forEach((wrapper) => {
              if (!wrapper.isConnected) {
                wrappers.delete(wrapper);
                return;
              }
              const rect = wrapper.getBoundingClientRect();
              const centerX = rect.left + rect.width / 2;
              const centerY = rect.top + rect.height / 2;
              const pointerX = Math.max(-1, Math.min(1, (lastPointer.x - centerX) / Math.max(rect.width, 160)));
              const pointerY = Math.max(-1, Math.min(1, (lastPointer.y - centerY) / Math.max(rect.height, 120)));
              wrapper.style.setProperty("--msh-pointer-x", (pointerX * 1.2).toFixed(1) + "px");
              wrapper.style.setProperty("--msh-pointer-y", (pointerY * 1.2).toFixed(1) + "px");
            });
          }

          function onPointerMove(event) {
            lastPointer = {x: event.clientX, y: event.clientY};
            if (!framePending) {
              framePending = true;
              appWindow.requestAnimationFrame(applyPointerResponse);
            }
          }

          function resetMotion() {
            wrappers.forEach((wrapper) => {
              wrapper.style.removeProperty("--msh-pointer-x");
              wrapper.style.removeProperty("--msh-pointer-y");
            });
          }

          appWindow.__mshScanEmojiMotion = scan;
          scan(appDocument.body);
          const observer = new appWindow.MutationObserver((records) => {
            for (const record of records) {
              record.addedNodes.forEach((node) => {
                if (node.nodeType === Node.ELEMENT_NODE || node.nodeType === Node.TEXT_NODE) scan(node);
              });
            }
          });
          observer.observe(appDocument.body, {childList: true, subtree: true});

          if (finePointer.matches && !reducedMotion.matches) {
            appDocument.addEventListener("pointermove", onPointerMove, {passive: true});
          }
          reducedMotion.addEventListener?.("change", (event) => {
            if (event.matches) resetMotion();
            else if (finePointer.matches) appDocument.addEventListener("pointermove", onPointerMove, {passive: true});
          });
          finePointer.addEventListener?.("change", (event) => {
            if (event.matches && !reducedMotion.matches) appDocument.addEventListener("pointermove", onPointerMove, {passive: true});
            else {
              appDocument.removeEventListener("pointermove", onPointerMove);
              resetMotion();
            }
          });
        } catch (error) {
          // Keep the site functional if the embedded component cannot reach the page.
        }
        })();
        </script>
        """,
        height=0,
    )


def continue_from_guest(auth_tab):
    """Leave guest mode and open the requested sign-in or sign-up tab."""
    st.session_state["guest_mode"] = False
    st.session_state["welcome_splash_shown"] = True
    st.session_state["auth_tab"] = auth_tab
    st.session_state.pop("guest_requested_page", None)
    st.rerun()


def render_guest_access_prompt():
    """Ask guests to create an account or sign in before opening other sections."""
    st.title("Join the Multimodal Studio Hub")
    st.info("Guests can view the About page. Join or sign in to continue to the rest of the Hub.")
    with st.container(horizontal=True, horizontal_alignment="center", gap="medium"):
        if st.button("Join Now", type="primary", width="content", key="guest_join_now"):
            continue_from_guest("Sign up")
        if st.button("Sign In", width="content", key="guest_sign_in"):
            continue_from_guest("Log in")


WEATHER_CITY = "Chicago"
WEATHER_STATE = "IL"  # Default weather location when browser location is declined or unavailable.


@st.cache_data(ttl=600, show_spinner=False)
def fetch_weather(city, state, api_key, latitude=None, longitude=None):
    """Fetch current Fahrenheit temperature, humidity, and condition."""
    params = {"appid": api_key, "units": "imperial"}
    if latitude is not None and longitude is not None:
        params.update({"lat": latitude, "lon": longitude})
    else:
        params["q"] = f"{city},{state},US" if state else f"{city},US"
    url = f"https://api.openweathermap.org/data/2.5/weather?{urlencode(params)}"
    try:
        with urlopen(url, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
        conditions = payload.get("weather") or [{}]
        return {
            "temperature": round(float(payload["main"]["temp"])),
            "humidity": int(payload["main"]["humidity"]),
            "condition": str(conditions[0].get("description") or "Unknown").title(),
        }
    except (URLError, TimeoutError, KeyError, TypeError, ValueError, json.JSONDecodeError):
        return None


@st.cache_data(ttl=3600, show_spinner=False)
def reverse_geocode_location(latitude, longitude, api_key):
    """Return (city, state) for coordinates using OpenWeather reverse geocoding."""
    query = urlencode({"lat": latitude, "lon": longitude, "limit": 1, "appid": api_key})
    url = f"https://api.openweathermap.org/geo/1.0/reverse?{query}"
    try:
        with urlopen(url, timeout=5) as response:
            places = json.loads(response.read().decode("utf-8"))
        if not places:
            return None
        place = places[0]
        city = str(place.get("name") or "").strip()
        state = str(place.get("state") or "").strip()
        return (city, state) if city else None
    except (URLError, TimeoutError, KeyError, TypeError, ValueError, json.JSONDecodeError):
        return None


def weather_location_details(api_key):
    """Resolve the selected weather location, falling back to Chicago."""
    mode = st.session_state.get("weather_location_mode", "Chicago (default)")
    if mode == "Enter city and state":
        city = st.session_state.get("weather_manual_city", WEATHER_CITY).strip() or WEATHER_CITY
        state = st.session_state.get("weather_manual_state", WEATHER_STATE).strip() or WEATHER_STATE
        return city, state, None, None

    if mode == "Use my location" and api_key:
        coords = st.session_state.get("weather_coordinates")
        if coords:
            place = reverse_geocode_location(coords["latitude"], coords["longitude"], api_key)
            if place:
                return place[0], place[1], coords["latitude"], coords["longitude"]

    return WEATHER_CITY, WEATHER_STATE, None, None


def render_weather_location_controls(api_key):
    """Offer opt-in browser location, a Chicago default, and manual city/state entry."""
    with st.expander("Weather location", expanded=False):
        st.caption(
            "Chicago is the default. You can keep it, enter a city and state, or request "
            "your browser location. If you allow location access, the coordinates are sent "
            "to OpenWeather to look up your city and weather."
        )
        mode = st.radio(
            "Choose a location",
            ["Chicago (default)", "Use my location", "Enter city and state"],
            key="weather_location_mode",
        )

        if mode == "Use my location":
            if not api_key:
                st.info("Location-based weather needs the site administrator to add an OpenWeather API key.")
            else:
                st.caption("Select the button below, then allow or decline the browser’s location request.")
                st.session_state.setdefault("weather_location_request_id", 0)
                if st.button("Request browser location", key="weather_location_request"):
                    st.session_state["weather_location_request_id"] += 1
                    st.session_state["weather_location_request_pending"] = True
                    st.session_state.pop("weather_location_error", None)
                    st.session_state.pop("weather_coordinates", None)

                if st.session_state.get("weather_location_request_pending"):
                    result = get_geolocation(
                        component_key=f"weather_location_{st.session_state['weather_location_request_id']}"
                    )
                    if result is None:
                        st.info("Waiting for your browser’s location permission…")
                    elif result.get("error"):
                        st.session_state["weather_location_request_pending"] = False
                        st.session_state["weather_location_error"] = result["error"].get(
                            "message", "Location lookup failed."
                        )
                        st.rerun()
                    elif result.get("coords"):
                        coords = result["coords"]
                        st.session_state["weather_coordinates"] = {
                            "latitude": float(coords["latitude"]),
                            "longitude": float(coords["longitude"]),
                        }
                        st.session_state["weather_location_request_pending"] = False
                        st.session_state.pop("weather_location_error", None)
                        st.rerun()

                error = st.session_state.get("weather_location_error")
                if error:
                    st.warning(
                        f"Location was not available ({error}). Chicago is being used. "
                        "You can also choose a city and state manually."
                    )

        elif mode == "Enter city and state":
            st.session_state.setdefault("weather_manual_city", WEATHER_CITY)
            st.session_state.setdefault("weather_manual_state", WEATHER_STATE)
            st.text_input("City", key="weather_manual_city")
            st.text_input("State", key="weather_manual_state", help="For example: IL or Illinois.")


def greeting_weather_bar(user_name):
    """Show the greeting, current Central Time details, city, and Fahrenheit weather."""
    now = datetime.now(ZoneInfo("America/Chicago"))
    hour = now.hour
    if hour < 12:
        greeting = "Good morning 🌤️"
    elif 12 <= hour < 17:
        greeting = "Good afternoon 🌅"
    else:
        greeting = "Good evening 🌃"

    try:
        api_key = st.secrets["OPENWEATHER_API_KEY"].strip()
    except Exception:
        # Secrets are optional until the owner adds the weather API key.
        api_key = ""

    city, state, latitude, longitude = weather_location_details(api_key)
    if api_key:
        weather_data = fetch_weather(
            city, state, api_key, latitude=latitude, longitude=longitude
        )
        if weather_data is None and (city, state) != (WEATHER_CITY, WEATHER_STATE):
            city, state, latitude, longitude = WEATHER_CITY, WEATHER_STATE, None, None
            weather_data = fetch_weather(city, state, api_key)

        if weather_data:
            weather = (
                f'{weather_data["temperature"]}°F · '
                f'💧 {weather_data["humidity"]}% · '
                f'{html.escape(weather_data["condition"])}'
            )
        else:
            weather = "Weather unavailable"
    else:
        weather = "Weather setup pending"

    time_label = now.strftime("%I:%M %p").lstrip("0")
    date_label = f"{now.strftime('%A, %B')} {now.day}, {now.year}"
    location_label = html.escape(f"{city}, {state}" if state else city)
    safe_name = html.escape(str(user_name))
    st.markdown(
        f"""
        <div class="greeting-bar">
          <strong class="greeting-title">{greeting}, {safe_name}!</strong>
          <div class="greeting-details">
            <span>{location_label} · 🌡️ {weather}</span>
            <span>{time_label}</span>
            <span>{date_label} 🗓️</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    render_weather_location_controls(api_key)

def time_based_greeting():
    """Return a greeting based on the current time in Central Time."""
    hour = datetime.now(ZoneInfo("America/Chicago")).hour

    if hour < 12:
        return "Good morning 🌤️"
    if 12 <= hour < 17:
        return "Good afternoon 🌅"
    # The day starts at midnight, so morning covers 12:00 AM through 11:59 AM.
    return "Good evening 🌃"


def set_tutorial_visibility(state_key, is_visible):
    """Set whether a tutorial video is shown."""
    st.session_state[state_key] = is_visible


def sync_sidebar_navigation():
    """Keep the top navigation in sync when the sidebar page changes."""
    st.session_state["top_nav"] = st.session_state["nav"]


def sync_top_navigation():
    """Keep the sidebar navigation in sync when the top page selector changes."""
    st.session_state["nav"] = st.session_state["top_nav"]


def main():
    st.session_state.setdefault("site_text_size", 18)
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        f"""
        <style>
        [data-testid="stMain"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stMain"] [data-testid="stMarkdownContainer"] li {{
            font-size: {st.session_state["site_text_size"]}px !important;
            line-height: 1.6 !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.session_state.setdefault("nav", "Home")
    st.session_state.setdefault("top_nav", st.session_state["nav"])

    # Signed-in users and ordinary visitors can open public read-only share links.
    # Guest mode is restricted to About and must not bypass that page gate.
    guest_mode = bool(st.session_state.get("guest_mode"))
    if not guest_mode:
        projects.handle_shared_link()

    if not guest_mode and not auth.current_user() and not st.session_state.get("welcome_splash_shown"):
        show_welcome_splash()
        st.stop()

    # Install a single shared motion effect only after the splash screen.
    install_sitewide_emoji_motion()

    # Branded sidebar header: shown on every screen, including sign-in and tutorials
    with st.sidebar:
        with st.container(key="sidebar_brand"):
            logo_col, brand_col = st.columns([1, 3])
            with logo_col:
                st.image(
                    str(Path(__file__).resolve().parent / "assets" / "msh-logo.jpg"),
                    width=52,
                )
            with brand_col:
                st.markdown(
                    '<div class="brand">Multimodal Studio Hub</div>'
                    '<div class="tagline">Teaching resources for multimodal projects</div>',
                    unsafe_allow_html=True,
                )

    # Guests can browse About only. Other visitors must sign in before entering the Hub.
    if guest_mode:
        user = {"role": "guest"}
        if st.session_state.get("nav") != "About":
            st.session_state["guest_requested_page"] = st.session_state.get("nav")
            st.session_state["nav"] = "About"
            st.session_state["top_nav"] = "About"
    else:
        user = auth.require_login()
        if st.session_state.pop("_login_success_sound_pending", False):
            auth._login_sound_browser_control("play")
        user_name = user.get("display_name") or user.get("username") or "there"

        # Keep the greeting and Central Time weather details beside each other on every page.
        greeting_weather_bar(user_name)
        projects.redeem_pending_share(user)

    with st.sidebar:
        st.markdown('<div class="sidebar-section-heading">Reading preferences</div>', unsafe_allow_html=True)
        appearance_mode = st.radio(
            "Appearance",
            ["Light", "Dark"],
            horizontal=True,
            key="appearance_mode",
        )
        if appearance_mode == "Dark":
            st.markdown(
                """
                <style>
                /* Match Streamlit's own theme tokens to the user-selected dark appearance. */
                :root, html, body, #root, .stApp, [data-testid="stAppViewContainer"] {
                  color-scheme: dark;
                  --background-color: #17151C !important;
                  --secondary-background-color: #26232D !important;
                  --text-color: #FFFFFF !important;
                  --primary-color: #FF6B5B !important;
                  --st-background-color: #17151C !important;
                  --st-secondary-background-color: #26232D !important;
                  --st-text-color: #FFFFFF !important;
                  --st-primary-color: #FF6B5B !important;
                  --plum: #F2ECF8;
                  --plum-soft: #D8CBEA;
                  --lavender: #26232D;
                  --ink: #F4F0FA;
                  --muted: #C9C1D3;
                  --line: #494354;
                }
                .stApp {
                  background: #17151C !important;
                  color: #F4F0FA !important;
                }
                [data-testid="stMain"], [data-testid="stMainBlockContainer"] {
                  background: transparent !important;
                  color: #F4F0FA !important;
                }
                [data-testid="stSidebar"] {
                  background: #201D28 !important;
                  border-color: #494354 !important;
                  color: #F4F0FA !important;
                }
                .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5,
                [data-testid="stMarkdownContainer"] p,
                [data-testid="stMarkdownContainer"] li,
                [data-testid="stWidgetLabel"] p,
                [data-testid="stCaptionContainer"],
                [data-testid="stRadio"] label p,
                [data-testid="stCheckbox"] label p {
                  color: #F4F0FA !important;
                }
                [class*="st-key-card_"], [class*="st-key-panel_"],
                .st-key-top_nav_panel, [data-testid="stExpander"] {
                  background: #26232D !important;
                  border-color: #494354 !important;
                  color: #F4F0FA !important;
                }
                [data-baseweb="input"], [data-baseweb="select"] > div,
                [data-baseweb="textarea"], .stApp input, .stApp textarea {
                  background: #1F1C26 !important;
                  color: #F4F0FA !important;
                  border-color: #5A5267 !important;
                }
                [data-baseweb="select"] *, [data-baseweb="input"] *,
                [data-baseweb="textarea"] * {
                  color: #F4F0FA !important;
                }
                [data-testid="stBaseButton-secondary"],
                [data-testid="stBaseButton-secondary"] p,
                [data-testid^="stBaseLinkButton"],
                [data-testid^="stBaseLinkButton"] p {
                  background: #302B3A !important;
                  border-color: #A89AB9 !important;
                  color: #F4F0FA !important;
                }
                [data-testid="stBaseButton-primary"],
                [data-testid="stBaseButton-primary"] p {
                  background: #FF6B5B !important;
                  border-color: #FF6B5B !important;
                  color: #1E1533 !important;
                }
                [data-testid="stSidebar"] .st-key-sidebar_brand {
                  background: #2B2635 !important;
                  border-color: #494354 !important;
                }
                [data-testid="stSidebar"] .st-key-sidebar_brand .brand,
                [data-testid="stSidebar"] .st-key-sidebar_brand .tagline,
                .sidebar-section-heading {
                  color: #F4F0FA !important;
                }
                .notice {
                  background: #302530 !important;
                  border-color: #69444C !important;
                  color: #F4F0FA !important;
                }
                .notice.success {
                  background: #20312F !important;
                  border-color: #3D6861 !important;
                  color: #F4F0FA !important;
                }
                .pill {
                  background: #302B3A !important;
                  border-color: #5A5267 !important;
                  color: #F4F0FA !important;
                }
                /* Force every app text element to white in dark mode. */
                .stApp * {
                  color: #FFFFFF !important;
                }
                .stApp input::placeholder,
                .stApp textarea::placeholder {
                  color: #FFFFFF !important;
                  opacity: 0.8;
                }
                .stApp .greeting-bar,
                .stApp .greeting-bar .greeting-title,
                .stApp .greeting-bar .greeting-details,
                .stApp .greeting-bar .greeting-details span {
                  background: #20312F !important;
                  border-color: #3D6861 !important;
                  color: #F4F0FA !important;
                }
                /* Keep every button surface dark enough for white labels. */
                .stApp button:not([data-testid="stBaseButton-primary"]) {
                  background: #302B3A !important;
                  border-color: #A89AB9 !important;
                  color: #FFFFFF !important;
                }
                .stApp button:not([data-testid="stBaseButton-primary"]):hover {
                  background: #40394B !important;
                }
                .stApp [data-testid="stBaseButton-primary"],
                .stApp [data-testid="stBaseButton-primary"]:hover {
                  background: #963A33 !important;
                  border-color: #FF8274 !important;
                  color: #FFFFFF !important;
                }
                .stApp [data-testid="stBaseButton-primary"] p {
                  color: #FFFFFF !important;
                }
                /* Selected radio labels were using the light plum heading color. */
                .stApp [data-testid="stRadio"] label {
                  background: transparent !important;
                }
                .stApp [data-testid="stRadio"] label:has(input:checked) {
                  background: #493D58 !important;
                }
                .stApp [data-testid="stRadio"] label:has(input:checked) p {
                  color: #FFFFFF !important;
                }
                [data-baseweb="popover"], [data-baseweb="menu"],
                [role="listbox"], [role="option"] {
                  background: #26232D !important;
                  color: #FFFFFF !important;
                }
                /* Darken Streamlit's built-in notice, expander, and bordered panel surfaces. */
                .stApp [data-testid="stAlert"] {
                  background: #20312F !important;
                  border-color: #3D6861 !important;
                  color: #FFFFFF !important;
                }
                .stApp [data-testid="stExpander"] details,
                .stApp [data-testid="stExpander"] details > summary,
                .stApp [data-testid="stExpander"] details > div,
                .stApp [data-testid="stVerticalBlockBorderWrapper"],
                .stApp [class*="st-key-panel_"],
                .stApp [class*="st-key-card_"],
                .stApp [class*="st-key-panel_"] [data-testid="stVerticalBlockBorderWrapper"],
                .stApp [class*="st-key-card_"] [data-testid="stVerticalBlockBorderWrapper"] {
                  background-color: #26232D !important;
                  border-color: #494354 !important;
                }
                .stApp [data-testid="stExpander"] details > summary *,
                .stApp [data-testid="stExpander"] details > div * {
                  color: #FFFFFF !important;
                }
                /* Streamlit radio labels and their nested wrappers use separate light surfaces. */
                .stApp [data-testid="stRadio"] [role="radiogroup"] label,
                .stApp [data-testid="stRadio"] [role="radiogroup"] label > div,
                .stApp [data-testid="stRadio"] [role="radiogroup"] label > div > div,
                .stApp [data-testid="stRadio"] [role="radio"] {
                  background: #302B3A !important;
                  border-color: #5A5267 !important;
                  color: #FFFFFF !important;
                }
                .stApp [data-testid="stRadio"] [role="radio"][aria-checked="true"],
                .stApp [data-testid="stRadio"] label:has(input:checked),
                .stApp [data-testid="stRadio"] label:has(input:checked) > div,
                .stApp [data-testid="stRadio"] label:has(input:checked) > div > div {
                  background: #493D58 !important;
                  color: #FFFFFF !important;
                }
                .stApp [data-testid="stRadio"] [role="radio"] *,
                .stApp [data-testid="stRadio"] label:has(input:checked) * {
                  color: #FFFFFF !important;
                }
                .stApp table, .stApp th, .stApp td {
                  background: #26232D !important;
                  border-color: #494354 !important;
                  color: #FFFFFF !important;
                }
                /* Preserve a clear coral identity with readable white button labels. */
                .stApp button:not([data-testid="stBaseButton-primary"]) {
                  background: #302B3A !important;
                  border-color: #A89AB9 !important;
                  color: #FFFFFF !important;
                }
                .stApp [data-testid="stBaseButton-primary"],
                .stApp [data-testid="stBaseButton-primary"]:hover {
                  background: #963A33 !important;
                  border-color: #FF8274 !important;
                  color: #FFFFFF !important;
                }
                /* Contrast repair: Streamlit uses nested surfaces for alerts, widgets, and bordered blocks. */
                .stApp [data-testid="stAlert"],
                .stApp [data-testid="stAlert"] > div,
                .stApp [data-testid="stAlert"] [data-testid],
                .stApp [data-testid="stVerticalBlockBorderWrapper"],
                .stApp [data-testid="stVerticalBlockBorderWrapper"] > div,
                .stApp [data-testid="stVerticalBlockBorderWrapper"] > div > div,
                .stApp .st-key-panel_, .stApp [class*="st-key-panel_"],
                .stApp [class*="st-key-card_"],
                .stApp .st-key-top_nav_panel,
                .stApp .st-key-top_nav_panel [data-testid="stExpander"],
                .stApp .st-key-top_nav_panel [data-testid="stExpander"] details,
                .stApp .st-key-top_nav_panel [data-testid="stExpander"] summary {
                  background-color: #26232D !important;
                  border-color: #494354 !important;
                }
                .stApp [data-testid="stAlert"] *,
                .stApp [data-testid="stVerticalBlockBorderWrapper"] *,
                .stApp [class*="st-key-panel_"] *,
                .stApp [class*="st-key-card_"],
                .stApp .st-key-top_nav_panel * {
                  color: #FFFFFF !important;
                }
                /* Horizontal page navigation and other radio choices. */
                .stApp [data-testid="stRadio"] [role="radiogroup"] > label,
                .stApp [data-testid="stRadio"] [role="radiogroup"] > label > div,
                .stApp [data-testid="stRadio"] [role="radiogroup"] > label > div > div,
                .stApp [data-testid="stRadio"] [role="radiogroup"] label,
                .stApp [data-testid="stRadio"] [role="radiogroup"] label > div,
                .stApp [data-testid="stRadio"] [role="radiogroup"] label > div > div {
                  background-color: #302B3A !important;
                  border-color: #5A5267 !important;
                  color: #FFFFFF !important;
                }
                .stApp [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked),
                .stApp [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) > div,
                .stApp [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) > div > div {
                  background-color: #493D58 !important;
                  border-color: #FF8274 !important;
                  color: #FFFFFF !important;
                }
                .stApp [data-testid="stRadio"] [role="radiogroup"] label p,
                .stApp [data-testid="stRadio"] [role="radiogroup"] label span {
                  color: #FFFFFF !important;
                }
                /* Give secondary actions a dark surface, including generated link buttons. */
                .stApp [data-testid="stBaseButton-secondary"],
                .stApp [data-testid^="stBaseLinkButton"],
                .stApp [data-testid="stBaseButton-secondary"] *,
                .stApp [data-testid^="stBaseLinkButton"] * {
                  background-color: #302B3A !important;
                  border-color: #A89AB9 !important;
                  color: #FFFFFF !important;
                }
                /* Streamlit's bordered containers paint their surface on a pseudo-element. */
                .stApp [data-testid="stVerticalBlockBorderWrapper"]::before,
                .stApp [data-testid="stVerticalBlockBorderWrapper"]::after,
                .stApp [class*="st-key-panel_"]::before,
                .stApp [class*="st-key-card_"]::before,
                .stApp .st-key-top_nav_panel::before,
                .stApp .st-key-top_nav_panel [data-testid="stExpander"]::before,
                .stApp [data-testid="stExpander"] details,
                .stApp [data-testid="stExpander"] summary {
                  background-color: #26232D !important;
                  border-color: #494354 !important;
                }
                .stApp [data-testid="stAlert"],
                .stApp [data-testid="stAlert"] > div,
                .stApp [data-testid="stAlert"] > div > div {
                  background-color: #20312F !important;
                  border-color: #3D6861 !important;
                  color: #FFFFFF !important;
                }
                /* Radio options use Base Web surfaces inside labels. This also styles the top page picker. */
                .stApp [data-testid="stRadio"] [role="radiogroup"] label,
                .stApp [data-testid="stRadio"] [role="radiogroup"] label > div,
                .stApp [data-testid="stRadio"] [role="radiogroup"] label > div > div,
                .stApp [data-testid="stRadio"] [role="radiogroup"] [data-baseweb="radio"],
                .stApp [data-testid="stRadio"] [role="radiogroup"] [data-baseweb="radio"] > div,
                .stApp [data-testid="stRadio"] [role="radiogroup"] [data-baseweb="radio"] > div > div {
                  background: #302B3A !important;
                  background-color: #302B3A !important;
                  border-color: #5A5267 !important;
                  color: #FFFFFF !important;
                }
                .stApp [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked),
                .stApp [data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) > div,
                .stApp [data-testid="stRadio"] [role="radiogroup"] [data-baseweb="radio"]:has(input:checked) > div {
                  background: #493D58 !important;
                  background-color: #493D58 !important;
                  border-color: #FF8274 !important;
                }
                .stApp [data-testid="stRadio"] [role="radiogroup"] label *,
                .stApp [data-testid="stRadio"] [role="radiogroup"] [data-baseweb="radio"] * {
                  color: #FFFFFF !important;
                }
                /* Set the actual clickable button and its inner label surface. */
                .stApp [data-testid="stButton"] > button,
                .stApp [data-testid="stDownloadButton"] > button,
                .stApp [data-testid="stLinkButton"] > a {
                  background: #302B3A !important;
                  background-color: #302B3A !important;
                  border: 1px solid #A89AB9 !important;
                  color: #FFFFFF !important;
                }
                .stApp [data-testid="stButton"] > button *,
                .stApp [data-testid="stDownloadButton"] > button *,
                .stApp [data-testid="stLinkButton"] > a * {
                  background-color: transparent !important;
                  color: #FFFFFF !important;
                }
                .stApp [data-testid="stButton"] > button[kind="primary"],
                .stApp [data-testid="stDownloadButton"] > button[kind="primary"] {
                  background: #963A33 !important;
                  border-color: #FF8274 !important;
                }
                /* Keep filter controls dark, including their nested input/select wrappers. */
                .stApp [data-testid="stVerticalBlockBorderWrapper"] [data-baseweb="input"],
                .stApp [data-testid="stVerticalBlockBorderWrapper"] [data-baseweb="select"] > div,
                .stApp [data-testid="stVerticalBlockBorderWrapper"] textarea {
                  background: #1F1C26 !important;
                  border-color: #5A5267 !important;
                  color: #FFFFFF !important;
                }
                /* High-specificity overrides for Streamlit's generated component styles. */
                html body #root div.stApp div[data-testid="stRadio"] div[role="radiogroup"] label,
                html body #root div.stApp div[data-testid="stRadio"] div[role="radiogroup"] label *,
                html body #root div.stApp div[data-testid="stRadio"] div[role="radiogroup"] label::before,
                html body #root div.stApp div[data-testid="stRadio"] div[role="radiogroup"] label::after {
                  background-color: #302B3A !important;
                  border-color: #5A5267 !important;
                  color: #FFFFFF !important;
                }
                html body #root div.stApp div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked),
                html body #root div.stApp div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) *,
                html body #root div.stApp div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked)::before,
                html body #root div.stApp div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked)::after {
                  background-color: #493D58 !important;
                  border-color: #FF8274 !important;
                  color: #FFFFFF !important;
                }
                html body #root div.stApp div[data-testid="stVerticalBlockBorderWrapper"],
                html body #root div.stApp div[data-testid="stVerticalBlockBorderWrapper"]::before,
                html body #root div.stApp div[data-testid="stVerticalBlockBorderWrapper"] > div,
                html body #root div.stApp div[class*="st-key-panel_"],
                html body #root div.stApp div[class*="st-key-card_"],
                html body #root div.stApp div.st-key-top_nav_panel,
                html body #root div.stApp div.st-key-top_nav_panel [data-testid="stExpander"],
                html body #root div.stApp div.st-key-top_nav_panel [data-testid="stExpander"] summary {
                  background-color: #26232D !important;
                  border-color: #494354 !important;
                }
                html body #root div.stApp div[data-testid="stButton"] > button,
                html body #root div.stApp div[data-testid="stDownloadButton"] > button,
                html body #root div.stApp div[data-testid="stLinkButton"] > a,
                html body #root div.stApp div[data-testid="stButton"] > button *,
                html body #root div.stApp div[data-testid="stDownloadButton"] > button *,
                html body #root div.stApp div[data-testid="stLinkButton"] > a * {
                  background-color: #302B3A !important;
                  border-color: #A89AB9 !important;
                  color: #FFFFFF !important;
                }
                html body #root div.stApp div[data-testid="stButton"] > button[kind="primary"],
                html body #root div.stApp div[data-testid="stButton"] > button[kind="primary"] * {
                  background-color: #963A33 !important;
                  border-color: #FF8274 !important;
                  color: #FFFFFF !important;
                }
                </style>
                """,
                unsafe_allow_html=True,
            )
        st.slider(
            "Adjust text size (px)",
            min_value=14,
            max_value=32,
            value=18,
            key="site_text_size",
        )
        st.divider()
        st.markdown('<div class="sidebar-section-heading browse-hub-heading">Browse the Hub</div>', unsafe_allow_html=True)
        is_instructor = auth.is_instructor(user) if not guest_mode else False
        available_pages = ["About"] if guest_mode else [
            page for page in PAGES
            if is_instructor or page not in {"Lesson Plans", "Rubrics"}
        ]
        if st.session_state.get("nav") not in available_pages:
            st.session_state["nav"] = "Home"
            st.session_state["top_nav"] = "Home"

        page_icons = {
            "Home": "🏠",
            "Search Resources": "🔎",
            "Browse Exemplars": "🖼️",
            "Project Space": "🧩",
            "Lesson Plans": "📝",
            "Rubrics": "📊",
            "About": "ℹ️",
        }
        st.radio(
            "Browse the Hub",
            available_pages,
            key="nav",
            format_func=lambda page: f"{page_icons[page]}  {page}",
            label_visibility="collapsed",
            on_change=sync_sidebar_navigation,
        )
        st.toggle(
            "Sound effects",
            value=True,
            key="sound_effects_enabled",
            help="Play the transition sound when you switch between major pages.",
        )

        if not guest_mode:
            st.divider()
            st.markdown('<div class="sidebar-section-heading">Tutorial</div>', unsafe_allow_html=True)
            st.caption("New here? Watch the tutorial.")
            if user.get("role") == "student":
                video_is_visible = st.session_state.get("show_student_tutorial_video", False)
                st.button(
                    "Hide Tutorial" if video_is_visible else "Show Tutorial",
                    key="student_tutorial_video",
                    on_click=set_tutorial_visibility,
                    args=("show_student_tutorial_video", not video_is_visible),
                    use_container_width=True,
                )
            elif user.get("role") == "instructor":
                video_is_visible = st.session_state.get("show_instructor_tutorial_video", False)
                st.button(
                    "Hide Tutorial" if video_is_visible else "Show Tutorial",
                    key="instructor_tutorial_video",
                    on_click=set_tutorial_visibility,
                    args=("show_instructor_tutorial_video", not video_is_visible),
                    use_container_width=True,
                )
    
            if user.get("role") in {"student", "instructor"}:
                st.button(
                    "Watch: How to Use the Multimodal Tutor Buddy",
                    key="tutor_buddy_tutorial_video",
                    use_container_width=True,
                    help="A video will be added here.",
                )
    
            st.divider()
            auth.render_account_sidebar(user)  # profile, role, replay tutorial, and log out

    if not guest_mode and user.get("role") == "student" and st.session_state.get("show_student_tutorial_video", False):
        _, video_col, _ = st.columns([0.5, 3, 0.5])
        with video_col:
            st.video("https://www.youtube.com/watch?v=6etcFarw_mc")
    elif not guest_mode and user.get("role") == "instructor" and st.session_state.get("show_instructor_tutorial_video", False):
        _, video_col, _ = st.columns([0.5, 3, 0.5])
        with video_col:
            st.video("https://youtu.be/BX-O7NU8tWE")

    # This collapsible horizontal selector stays available when the sidebar is collapsed.
    with st.container(key="top_nav_panel"):
        with st.expander("Browse the Hub", expanded=True):
            st.radio(
                "Browse the Hub",
                available_pages,
                key="top_nav",
                horizontal=True,
                format_func=lambda page: f"{page_icons[page]} {page}",
                label_visibility="collapsed",
                on_change=sync_top_navigation,
            )

    if guest_mode and st.session_state.get("guest_requested_page"):
        render_guest_access_prompt()
    else:
        selected_page = st.session_state.get("nav", "Home")
        if selected_page in {"Lesson Plans", "Rubrics"} and not auth.is_instructor(user):
            st.session_state["nav"] = "Home"
            st.session_state["top_nav"] = "Home"
            selected_page = "Home"
        PAGES[selected_page]()

    render_copyright_footer()

    # Apply Streamlit 1.68 widget surfaces after page rendering. Radio options are
    # rendered as stRadioOption, and success notices use stAlertContainer.
    if st.session_state.get("appearance_mode") == "Dark":
        st.markdown(
            """
            <style>
            html body #root .stApp [data-testid="stRadioOption"],
            html body #root .stApp [data-testid="stRadioOption"] *,
            html body #root .stApp [data-testid="stRadioOption"]::before,
            html body #root .stApp [data-testid="stRadioOption"]::after {
              background-color: #302B3A !important;
              border-color: #5A5267 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stRadioOption"][aria-checked="true"],
            html body #root .stApp [data-testid="stRadioOption"]:has([aria-checked="true"]),
            html body #root .stApp [data-testid="stRadioOption"][aria-checked="true"] *,
            html body #root .stApp [data-testid="stRadioOption"]:has([aria-checked="true"]) * {
              background-color: #493D58 !important;
              border-color: #FF8274 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stRadioGroup"] {
              background: #26232D !important;
            }
            html body #root .stApp [data-testid="stAlertContainer"] {
              background-color: #20312F !important;
              border-color: #3D6861 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stAlertContainer"] * {
              color: #FFFFFF !important;
            }
            html body #root .stApp [class*="st-key-panel_"],
            html body #root .stApp [class*="st-key-panel_"]::before,
            html body #root .stApp [class*="st-key-panel_"] > div,
            html body #root .stApp [class*="st-key-panel_"] .stVerticalBlock,
            html body #root .stApp [class*="st-key-card_"],
            html body #root .stApp [class*="st-key-card_"]::before,
            html body #root .stApp [class*="st-key-card_"] .stVerticalBlock,
            html body #root .stApp .st-key-top_nav_panel,
            html body #root .stApp .st-key-top_nav_panel [data-testid="stExpander"] details,
            html body #root .stApp .st-key-top_nav_panel [data-testid="stExpander"] summary {
              background-color: #26232D !important;
              border-color: #494354 !important;
            }
            html body #root .stApp [data-testid="stButton"] button,
            html body #root .stApp [data-testid="stDownloadButton"] button,
            html body #root .stApp [data-testid="stLinkButton"] a {
              background-color: #302B3A !important;
              border-color: #A89AB9 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stButton"] button *,
            html body #root .stApp [data-testid="stDownloadButton"] button *,
            html body #root .stApp [data-testid="stLinkButton"] a * {
              background: transparent !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stButton"] button[kind="primary"],
            html body #root .stApp [data-testid="stButton"] button[kind="primary"] * {
              background-color: #963A33 !important;
              border-color: #FF8274 !important;
              color: #FFFFFF !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <style>
            html body #root .stApp div[data-testid="stRadio"] [role="radiogroup"] label,
            html body #root .stApp div[data-testid="stRadio"] [role="radiogroup"] label > div,
            html body #root .stApp div[data-testid="stRadio"] [role="radiogroup"] label > div > div,
            html body #root .stApp div[data-testid="stRadio"] [role="radiogroup"] label::before,
            html body #root .stApp div[data-testid="stRadio"] [role="radiogroup"] label::after {
              background: #302B3A !important;
              border-color: #5A5267 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp div[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked),
            html body #root .stApp div[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) > div,
            html body #root .stApp div[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) > div > div {
              background: #493D58 !important;
              border-color: #FF8274 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp div[data-testid="stRadio"] [role="radiogroup"] label *,
            html body #root .stApp div[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) * {
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"],
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]::before,
            html body #root .stApp [class*="st-key-panel_"],
            html body #root .stApp [class*="st-key-panel_"]::before,
            html body #root .stApp [class*="st-key-card_"],
            html body #root .stApp [class*="st-key-card_"]::before,
            html body #root .stApp .st-key-top_nav_panel,
            html body #root .stApp .st-key-top_nav_panel [data-testid="stExpander"],
            html body #root .stApp .st-key-top_nav_panel [data-testid="stExpander"] summary {
              background: #26232D !important;
              background-color: #26232D !important;
              border-color: #494354 !important;
            }
            html body #root .stApp [data-testid="stAlert"],
            html body #root .stApp [data-testid="stAlert"] > div,
            html body #root .stApp [data-testid="stAlert"] > div > div {
              background: #20312F !important;
              background-color: #20312F !important;
              border-color: #3D6861 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stButton"] button,
            html body #root .stApp [data-testid="stDownloadButton"] button,
            html body #root .stApp [data-testid="stLinkButton"] a {
              background: #302B3A !important;
              background-color: #302B3A !important;
              border: 1px solid #A89AB9 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stButton"] button *,
            html body #root .stApp [data-testid="stDownloadButton"] button *,
            html body #root .stApp [data-testid="stLinkButton"] a * {
              background: transparent !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stButton"] button[kind="primary"],
            html body #root .stApp [data-testid="stButton"] button[kind="primary"] * {
              background: #963A33 !important;
              border-color: #FF8274 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stExpander"] details,
            html body #root .stApp [data-testid="stExpander"] summary,
            html body #root .stApp [data-testid="stExpander"] details > div {
              background: #26232D !important;
              border-color: #494354 !important;
              color: #FFFFFF !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <style>
            /* Final dark-mode pass: target the painted Streamlit 1.68 surfaces. */
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"],
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]::before,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]::after,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"] > div,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"] > div::before,
            html body #root .stApp [class*="st-key-panel_"],
            html body #root .stApp [class*="st-key-panel_"]::before,
            html body #root .stApp [class*="st-key-panel_"] > div,
            html body #root .stApp .st-key-top_nav_panel,
            html body #root .stApp .st-key-top_nav_panel [data-testid="stExpander"],
            html body #root .stApp .st-key-top_nav_panel [data-testid="stExpander"] details,
            html body #root .stApp .st-key-top_nav_panel [data-testid="stExpander"] summary {
              background: #26232D !important;
              background-color: #26232D !important;
              border-color: #5A5267 !important;
            }
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"] *,
            html body #root .stApp [class*="st-key-panel_"] *,
            html body #root .stApp .st-key-top_nav_panel * {
              color: #FFFFFF !important;
            }
            /* The button's data-testid is on the button itself in this Streamlit build. */
            html body #root .stApp button[data-testid^="stBaseButton"],
            html body #root .stApp [data-testid="stButton"] > button,
            html body #root .stApp [data-testid="stDownloadButton"] > button,
            html body #root .stApp [data-testid="stLinkButton"] > a,
            html body #root .stApp [data-testid^="stBaseLinkButton"] {
              background: #302B3A !important;
              background-color: #302B3A !important;
              border: 1px solid #A89AB9 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp button[data-testid^="stBaseButton"] *,
            html body #root .stApp [data-testid="stButton"] > button *,
            html body #root .stApp [data-testid="stDownloadButton"] > button *,
            html body #root .stApp [data-testid="stLinkButton"] > a *,
            html body #root .stApp [data-testid^="stBaseLinkButton"] * {
              background: transparent !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp button[data-testid="stBaseButton-primary"],
            html body #root .stApp button[data-testid="stBaseButton-primary"] * {
              background: #FF6B5B !important;
              border-color: #FF8274 !important;
              color: #1E1533 !important;
            }
            /* Dark select, multiselect, and text-input wrappers inside filter panels. */
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"] [data-baseweb="select"] > div,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"] [data-baseweb="input"],
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"] [data-baseweb="textarea"],
            html body #root .stApp [class*="st-key-panel_"] [data-baseweb="select"] > div,
            html body #root .stApp [class*="st-key-panel_"] [data-baseweb="input"],
            html body #root .stApp [class*="st-key-panel_"] [data-baseweb="textarea"] {
              background: #1F1C26 !important;
              background-color: #1F1C26 !important;
              border-color: #6A6078 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stRadioOption"],
            html body #root .stApp [data-testid="stRadioOption"] *,
            html body #root .stApp [data-testid="stRadioOption"]::before,
            html body #root .stApp [data-testid="stRadioOption"]::after {
              background: #302B3A !important;
              background-color: #302B3A !important;
              border-color: #5A5267 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stRadioOption"]:has([aria-checked="true"]),
            html body #root .stApp [data-testid="stRadioOption"][aria-checked="true"],
            html body #root .stApp [data-testid="stRadioOption"]:has([aria-checked="true"]) * {
              background: #493D58 !important;
              background-color: #493D58 !important;
              border-color: #FF8274 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stAlertContainer"] {
              background: #20312F !important;
              background-color: #20312F !important;
              border-color: #3D6861 !important;
              color: #FFFFFF !important;
            }
            html body #root .stApp [data-testid="stAlertContainer"] * {
              color: #FFFFFF !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <style>
            /* Content cards stay softly lit in dark mode so long titles and descriptions
               keep ink-dark text; surrounding page chrome and filter controls stay dark. */
            html body #root .stApp [class*="st-key-card_"],
            html body #root .stApp [class*="st-key-card_"]::before,
            html body #root .stApp [class*="st-key-card_"] > div,
            html body #root .stApp [class*="st-key-card_"] [data-testid="stVerticalBlockBorderWrapper"],
            html body #root .stApp [class*="st-key-card_"] [data-testid="stVerticalBlockBorderWrapper"]::before,
            html body #root .stApp [class*="st-key-card_"] [data-testid="stExpander"],
            html body #root .stApp [class*="st-key-card_"] [data-testid="stExpander"] details,
            html body #root .stApp [class*="st-key-card_"] [data-testid="stExpander"] summary,
            html body #root .stApp [class*="st-key-card_"] [data-testid="stExpander"] details > div {
              background: #F2EEF7 !important;
              background-color: #F2EEF7 !important;
              border-color: #C7BBD7 !important;
            }
            html body #root .stApp [class*="st-key-card_"] [data-testid="stMarkdownContainer"] p,
            html body #root .stApp [class*="st-key-card_"] [data-testid="stMarkdownContainer"] li,
            html body #root .stApp [class*="st-key-card_"] [data-testid="stMarkdownContainer"] strong,
            html body #root .stApp [class*="st-key-card_"] h3,
            html body #root .stApp [class*="st-key-card_"] h4,
            html body #root .stApp [class*="st-key-card_"] h5,
            html body #root .stApp [class*="st-key-card_"] h6,
            html body #root .stApp [class*="st-key-card_"] [data-testid="stWidgetLabel"] p,
            html body #root .stApp [class*="st-key-card_"] [data-testid="stCaptionContainer"] {
              color: #211A2E !important;
            }
            html body #root .stApp [class*="st-key-card_"] h3,
            html body #root .stApp [class*="st-key-card_"] h4,
            html body #root .stApp [class*="st-key-card_"] h5,
            html body #root .stApp [class*="st-key-card_"] h6 {
              color: #2D1E4F !important;
            }
            html body #root .stApp [class*="st-key-card_"] [data-testid="stMarkdownContainer"] a {
              color: #315B8A !important;
              text-decoration: underline !important;
            }
            /* Colored badges and dark pills remain legible inside the light card surface. */
            html body #root .stApp [class*="st-key-card_"] .badge,
            html body #root .stApp [class*="st-key-card_"] .pill {
              color: #FFFFFF !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <style>
            /* Resource cards are identifiable by their .res-title heading. Give each
               card a light ink-on-paper surface so the universal dark-mode text rule
               cannot wash out long titles and descriptions. */
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title),
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title)::before,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) > div,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) [data-testid="stExpander"],
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) [data-testid="stExpander"] details,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) [data-testid="stExpander"] summary,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) [data-testid="stExpander"] details > div {
              background: #F2EEF7 !important;
              background-color: #F2EEF7 !important;
              border-color: #C7BBD7 !important;
            }
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) [data-testid="stMarkdownContainer"] p,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) [data-testid="stMarkdownContainer"] li,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) [data-testid="stMarkdownContainer"] strong,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) h3,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) h4,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) h5,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) h6,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) [data-testid="stCaptionContainer"] {
              color: #211A2E !important;
            }
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) h3,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) h4,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) h5,
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) h6 {
              color: #2D1E4F !important;
            }
            html body #root .stApp [data-testid="stVerticalBlockBorderWrapper"]:has(h3.res-title) [data-testid="stMarkdownContainer"] a {
              color: #315B8A !important;
              text-decoration: underline !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

    # Install a page-navigation sound handler in the parent document so audio.play()
    # runs directly from the user's navigation click (required by browser autoplay policies).
    sound_path = Path(__file__).resolve().parent / "assets" / "page-transition.mp3.b64"
    if sound_path.is_file():
        sound_source = ""
        if not st.session_state.get("_sound_effect_source_sent", False):
            sound_b64 = sound_path.read_text(encoding="ascii").strip()
            sound_source = f"data:audio/mpeg;base64,{sound_b64}"
        sound_config = json.dumps({
            "enabled": bool(st.session_state.get("sound_effects_enabled", True)),
            "currentPage": st.session_state.get("nav", "Home"),
            "pages": list(PAGES.keys()),
        })
        components.html(
            """
            <script>
            try {
              const appWindow = window.parent;
              const appDocument = appWindow.document;
              const config = __MSH_SOUND_CONFIG__;
              const soundSource = "__MSH_SOUND_SOURCE__";
              if (soundSource) config.source = soundSource;
              else if (appWindow.__mshSoundConfig) config.source = appWindow.__mshSoundConfig.source;
              appWindow.__mshSoundConfig = config;
              appWindow.__mshSoundPage = config.currentPage;

              if (!appWindow.__mshSoundNavigationInstalled) {
                appWindow.__mshSoundNavigationInstalled = true;

                appDocument.addEventListener("click", (event) => {
                  const nav = event.target.closest(".st-key-nav, .st-key-top_nav");
                  if (!nav) return;
                  const option = event.target.closest('[role="radio"], label') || event.target;
                  const label = (option.innerText || option.textContent || "").trim();
                  const currentConfig = appWindow.__mshSoundConfig;
                  const nextPage = currentConfig.pages.find((page) => label.includes(page));
                  if (!nextPage || nextPage === appWindow.__mshSoundPage) return;

                  appWindow.__mshSoundPage = nextPage;
                  if (!currentConfig.enabled) return;
                  const audio = new appWindow.Audio(currentConfig.source);
                  audio.volume = 0.65;
                  audio.play().catch(() => {});
                }, true);

                appDocument.addEventListener("change", (event) => {
                  const toggle = event.target.closest(".st-key-sound_effects_enabled");
                  if (toggle && event.target.type === "checkbox") {
                    appWindow.__mshSoundConfig.enabled = event.target.checked;
                  }
                }, true);
              }
            } catch (error) {
              // The Streamlit component sandbox may block access to the parent page.
            }
            </script>
            """.replace("__MSH_SOUND_CONFIG__", sound_config).replace(
                "__MSH_SOUND_SOURCE__", sound_source
            ),
            height=0,
        )
        st.session_state["_sound_effect_source_sent"] = True

    # Show a brief click ring across the Streamlit app.
    components.html(
        """
        <script>
        try {
          const appWindow = window.parent;
          const appDocument = appWindow.document;
          if (!appWindow.__mshClickRingInstalled) {
            appWindow.__mshClickRingInstalled = true;

            const style = appDocument.createElement("style");
            style.textContent = `
              @keyframes msh-click-ring {
                from { opacity: .9; transform: translate(-50%, -50%) scale(.7); }
                to { opacity: 0; transform: translate(-50%, -50%) scale(1.8); }
              }
              .msh-click-ring {
                position: fixed;
                width: 28px;
                height: 28px;
                border: 3px solid #FF6B5B;
                border-radius: 50%;
                pointer-events: none;
                z-index: 2147483647;
                animation: msh-click-ring .55s ease-out forwards;
              }
            `;
            appDocument.head.appendChild(style);

            appDocument.addEventListener("click", (event) => {
              const ring = appDocument.createElement("span");
              ring.className = "msh-click-ring";
              ring.style.left = event.clientX + "px";
              ring.style.top = event.clientY + "px";
              appDocument.body.appendChild(ring);
              appWindow.setTimeout(() => ring.remove(), 600);
            }, true);
          }
        } catch (error) {
          // The Streamlit component sandbox may block access to the parent page.
        }
        </script>
        """,
        height=0,
    )


if __name__ == "__main__":
    main()
