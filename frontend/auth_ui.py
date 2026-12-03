"""Look and feel of the sign-in page: branding panel, card styling and icons."""

from urllib.parse import quote

import streamlit as st

INDIGO = "#4F3CE0"
INK = "#14123A"
MUTED = "#6B6A8A"


def _svg_url(svg: str) -> str:
    return "data:image/svg+xml;utf8," + quote(svg)


ICONS = {
    "mail": '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" fill="none" '
    'stroke="#6B6A8A" stroke-width="1.8" viewBox="0 0 24 24"><rect x="3" y="5" width="18" '
    'height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
    "lock": '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" fill="none" '
    'stroke="#6B6A8A" stroke-width="1.8" viewBox="0 0 24 24"><rect x="5" y="11" width="14" '
    'height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>',
    "user": '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" fill="none" '
    'stroke="#6B6A8A" stroke-width="1.8" viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/>'
    '<path d="M4 21c0-4 4-6 8-6s8 2 8 6"/></svg>',
    "phone": '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" fill="none" '
    'stroke="#6B6A8A" stroke-width="1.8" viewBox="0 0 24 24"><rect x="7" y="2" width="10" '
    'height="20" rx="2"/><path d="M11 18h2"/></svg>',
    "key": '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" fill="none" '
    'stroke="#6B6A8A" stroke-width="1.8" viewBox="0 0 24 24"><circle cx="8" cy="15" r="4"/>'
    '<path d="m11 12 9-9m-4 4 3 3"/></svg>',
    "google": '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" '
    'viewBox="0 0 48 48"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 '
    "36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3 0 5.8 1.1 7.9 3l5.7-5.7C34 6.1 29.3 4 24 4 "
    '12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/><path fill="#FF3D00" '
    'd="m6.3 14.7 6.6 4.8C14.7 15.1 19 12 24 12c3 0 5.8 1.1 7.9 3l5.7-5.7C34 6.1 29.3 4 24 4 '
    '16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 '
    '35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path '
    'fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 '
    '44 24c0-1.3-.1-2.4-.4-3.5z"/></svg>',
    "apple": '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 '
    '24"><path fill="#111" d="M16.4 12.6c0-2.6 2.1-3.8 2.2-3.9-1.2-1.8-3.1-2-3.7-2-1.6-.2-3.1.9-'
    "3.9.9-.8 0-2-.9-3.4-.9-1.7 0-3.3 1-4.2 2.6-1.8 3.1-.5 7.7 1.3 10.2.8 1.2 1.8 2.6 3.1 2.5 "
    "1.2 0 1.7-.8 3.2-.8s1.9.8 3.2.8c1.3 0 2.2-1.2 3-2.4.9-1.4 1.3-2.7 1.3-2.8 0 0-2.6-1-2.6-"
    '4.2zM13.9 5c.7-.8 1.1-1.9 1-3-1 0-2.1.7-2.8 1.5-.6.7-1.2 1.8-1 2.9 1.1.1 2.1-.6 2.8-1.4z"/>'
    "</svg>",
}

LOGO = """
<svg width="58" height="54" viewBox="0 0 58 54" xmlns="http://www.w3.org/2000/svg">
  <defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#8B5CF6"/><stop offset="1" stop-color="#4338CA"/>
  </linearGradient></defs>
  <path d="M29 52 C14 41 3 32 3 18 C3 9 10 3 18 3 C23 3 27 6 29 10 C31 6 35 3 40 3
           C48 3 55 9 55 18 C55 32 44 41 29 52Z" fill="url(#lg)"/>
  <path d="M10 26 H21 L25 18 L30 34 L34 24 H48" fill="none" stroke="white"
        stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

ILLUSTRATION = """
<svg viewBox="0 0 360 300" xmlns="http://www.w3.org/2000/svg" class="cnx-illus">
  <defs>
    <radialGradient id="hg" cx="40%" cy="30%" r="80%">
      <stop offset="0" stop-color="#A5B4FC"/><stop offset="0.55" stop-color="#6D5DF5"/>
      <stop offset="1" stop-color="#4338CA"/>
    </radialGradient>
    <filter id="sh" x="-30%" y="-30%" width="160%" height="160%">
      <feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#6D5DF5" flood-opacity=".25"/>
    </filter>
  </defs>
  <ellipse cx="180" cy="160" rx="160" ry="62" fill="none" stroke="#C7C2F5" stroke-width="2"
           transform="rotate(-18 180 160)"/>
  <ellipse cx="180" cy="160" rx="150" ry="70" fill="none" stroke="#DDD9FA" stroke-width="2"
           transform="rotate(22 180 160)"/>
  <circle cx="48" cy="214" r="8" fill="#7C6CF2"/>
  <path filter="url(#sh)" d="M180 262 C120 220 78 186 78 130 C78 96 104 74 134 74
        C154 74 170 86 180 102 C190 86 206 74 226 74 C256 74 282 96 282 130
        C282 186 240 220 180 262Z" fill="url(#hg)"/>
  <path d="M104 156 H148 L162 126 L180 190 L196 146 H252" fill="none" stroke="white"
        stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
  <g filter="url(#sh)">
    <rect x="44" y="40" width="72" height="72" rx="18" fill="white"/>
    <path d="M80 56 C80 56 64 76 64 86 a16 16 0 0 0 32 0 C96 76 80 56 80 56Z" fill="#F0567A"/>
    <rect x="216" y="10" width="72" height="72" rx="18" fill="white"/>
    <rect x="234" y="24" width="36" height="46" rx="6" fill="#4F3CE0"/>
    <rect x="244" y="20" width="16" height="8" rx="3" fill="#4F3CE0"/>
    <path d="M252 36 v22 M241 47 h22" stroke="white" stroke-width="6" stroke-linecap="round"/>
    <rect x="270" y="200" width="68" height="76" rx="18" fill="white"/>
    <rect x="286" y="212" width="36" height="52" rx="10" fill="#4F3CE0"/>
    <path d="M304 222 C304 222 296 232 296 237 a8 8 0 0 0 16 0 C312 232 304 222 304 222Z"
          fill="white"/>
    <circle cx="304" cy="254" r="4" fill="white"/>
  </g>
</svg>"""

BENEFITS = [
    (
        '<svg width="22" height="22" viewBox="0 0 24 24" fill="#5B4BE8"><path d="M6 2h8l6 6v12a2 '
        '2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm7 1.5V9h5.5M8 13h8M8 17h6" stroke="white" '
        'stroke-width="1.6"/></svg>',
        "Upload Reports",
        "Blood tests, diabetes reports &amp; more",
    ),
    (
        '<svg width="22" height="22" viewBox="0 0 24 24" fill="#5B4BE8"><rect x="4" y="12" '
        'width="4" height="8" rx="1.5"/><rect x="10" y="7" width="4" height="13" rx="1.5"/><rect '
        'x="16" y="3" width="4" height="17" rx="1.5"/></svg>',
        "Track Trends",
        "Monitor your health over time",
    ),
    (
        '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#5B4BE8" '
        'stroke-width="2" stroke-linecap="round"><path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 '
        '10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/></svg>',
        "Get Insights",
        "AI-powered health recommendations",
    ),
]


def branding_panel() -> str:
    items = "".join(
        f'<div class="cnx-benefit"><div class="cnx-benefit-icon">{icon}</div><div>'
        f'<div class="cnx-benefit-title">{title}</div><div class="cnx-benefit-sub">{sub}</div>'
        "</div></div>"
        for icon, title, sub in BENEFITS
    )
    return f"""
<div class="cnx-brand">
  <div class="cnx-logo">{LOGO}<div><div class="cnx-logo-name">CuraNex</div>
    <div class="cnx-logo-tag">Track. Understand. Thrive.</div></div></div>
  <div class="cnx-hero">
    <div class="cnx-hero-text">
      <h1>Your Health,<br>Our Priority</h1>
      <p>Upload your medical reports, track key health metrics and get personalised
      insights, all in one place.</p>
    </div>
    {ILLUSTRATION}
  </div>
  <div class="cnx-benefits">{items}</div>
  <div class="cnx-script">A Healthier You,<br>A Happier Tomorrow</div>
</div>"""


def _input_icon(label: str, icon: str) -> str:
    return (
        f'input[aria-label="{label}"] {{ background-image: url("{_svg_url(ICONS[icon])}"); '
        "background-repeat: no-repeat; background-position: 14px center; "
        "padding-left: 46px !important; }"
    )


def _button_icon(key: str, icon: str) -> str:
    return (
        f'.st-key-{key} button {{ background-image: url("{_svg_url(ICONS[icon])}"); '
        "background-repeat: no-repeat; background-position: calc(50% - 92px) center; }"
    )


INPUT_ICONS = [
    ("Email Address", "mail"),
    ("Password", "lock"),
    ("Full Name", "user"),
    ("Mobile Number", "phone"),
    ("Confirm Password", "lock"),
    ("New Password", "lock"),
    ("Confirm New Password", "lock"),
    ("Verification Code", "key"),
]


def apply_auth_styles(active_tab: str | None) -> None:
    active = (
        f".st-key-auth_card .st-key-tab_{active_tab} button {{ color: {INDIGO} !important; "
        f"border-bottom: 3px solid {INDIGO} !important; }}"
        if active_tab
        else ""
    )
    icons = "\n".join(_input_icon(label, icon) for label, icon in INPUT_ICONS)
    st.markdown(
        f"""
<style>
header[data-testid="stHeader"], [data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"] {{ display: none !important; }}
.stApp {{
  background: radial-gradient(1200px 700px at 10% 0%, #EDE9FF 0%, transparent 60%),
              radial-gradient(900px 600px at 100% 100%, #E4E1FB 0%, transparent 60%),
              #F6F4FF;
}}
.block-container {{ padding-top: 2.2rem; max-width: 1240px; }}

.cnx-brand {{ padding: 8px 8px 0 8px; color: {INK}; }}
.cnx-logo {{ display: flex; align-items: center; gap: 14px; }}
.cnx-logo-name {{ font-size: 40px; font-weight: 800; letter-spacing: -0.5px; line-height: 1; }}
.cnx-logo-tag {{ font-size: 15px; color: #2F2C5C; margin-top: 6px; }}
.cnx-hero {{ display: flex; align-items: center; gap: 6px; margin-top: 34px; }}
.cnx-hero-text {{ flex: 1 1 50%; }}
.cnx-hero h1 {{ font-size: 46px; line-height: 1.12; font-weight: 800; color: {INK};
  margin: 0 0 18px 0; padding: 0; letter-spacing: -1px; }}
.cnx-hero p {{ font-size: 17px; color: #3D3B66; line-height: 1.55; margin: 0; }}
.cnx-illus {{ flex: 1 1 50%; width: 50%; max-width: 330px; }}
.cnx-benefits {{ margin-top: 26px; display: flex; flex-direction: column; gap: 18px; }}
.cnx-benefit {{ display: flex; align-items: center; gap: 16px; }}
.cnx-benefit-icon {{ width: 54px; height: 54px; border-radius: 50%; background: #E9E5FF;
  display: flex; align-items: center; justify-content: center; flex: none; }}
.cnx-benefit-title {{ font-weight: 600; font-size: 17px; color: {INK}; }}
.cnx-benefit-sub {{ font-size: 14px; color: {MUTED}; }}
.cnx-script {{ margin-top: 34px; font-family: "Snell Roundhand", "Segoe Script",
  "Brush Script MT", cursive; font-size: 32px; color: #5B4BE8; line-height: 1.25; }}

.st-key-auth_card {{
  background: white; border-radius: 28px; padding: 34px 42px 28px 42px;
  box-shadow: 0 24px 60px rgba(79, 60, 224, 0.12), 0 2px 6px rgba(20, 18, 58, 0.04);
  border: 1px solid #ECEAFB;
}}
.cnx-card-title {{ font-size: 32px; font-weight: 800; color: {INK}; margin: 10px 0 2px 0; }}
.cnx-card-sub {{ font-size: 16px; color: {MUTED}; margin-bottom: 14px; }}

/* Tabs */
.st-key-auth_card [class*="st-key-tab_"] button {{
  background: transparent !important; color: #8C8AA8 !important; border: none !important;
  border-bottom: 3px solid #ECEAFB !important; border-radius: 0 !important;
  font-size: 22px !important; font-weight: 600 !important; padding: 6px 0 12px 0 !important;
  box-shadow: none !important;
}}
.st-key-auth_card [class*="st-key-tab_"] button p {{ font-size: 22px !important; }}
{active}

/* Inputs */
.st-key-auth_card input {{ border-radius: 14px !important; height: 50px; font-size: 16px; }}
.st-key-auth_card [data-testid="stTextInput"] div:has(> input) {{
  border-radius: 14px !important; border: 1.5px solid #E3E0F7 !important;
  background-color: white !important; }}
.st-key-auth_card [data-testid="stTextInput"] div:has(> input):focus-within {{
  border-color: {INDIGO} !important; }}
.st-key-auth_card input {{ background-color: white !important; }}
{icons}

/* Primary buttons */
.st-key-auth_card button[kind="primaryFormSubmit"], .st-key-auth_card button[kind="primary"] {{
  background: {INDIGO} !important; color: white !important; border-radius: 14px !important;
  height: 54px; font-size: 18px !important; border: none !important;
  box-shadow: 0 10px 24px rgba(79, 60, 224, 0.28) !important;
}}
.st-key-auth_card button[kind="primaryFormSubmit"] p,
.st-key-auth_card button[kind="primary"] p {{ font-size: 18px !important; font-weight: 600; }}

/* Link-style buttons */
.st-key-auth_card [class*="st-key-link_"] button,
.st-key-auth_card [class*="st-key-link_"] button:hover {{
  background: transparent !important; color: {INDIGO} !important; border: none !important;
  box-shadow: none !important; padding: 0 !important; min-height: 0 !important;
  font-weight: 600 !important;
}}
.st-key-auth_card .st-key-link_forgot {{ align-self: flex-end; margin-left: auto; }}
.st-key-auth_card [class*="st-key-tab_"] button p {{ color: inherit !important; }}
.st-key-auth_card .st-key-link_signup button, .st-key-auth_card .st-key-link_login button {{
  padding-top: 9px !important; }}

/* Social buttons */
.st-key-auth_card .st-key-google button, .st-key-auth_card .st-key-apple button {{
  background-color: white !important; color: {INK} !important; height: 52px;
  border: 1.5px solid #E3E0F7 !important; border-radius: 14px !important; font-weight: 500;
}}
{_button_icon("google", "google")}
{_button_icon("apple", "apple")}
.cnx-or {{ display: flex; align-items: center; gap: 14px; color: {MUTED}; margin: 4px 0 8px; }}
.cnx-or:before, .cnx-or:after {{ content: ""; flex: 1; height: 1px; background: #E3E0F7; }}
.cnx-switch {{ text-align: right; color: #3D3B66; }}
.st-key-auth_card [data-testid="stForm"] {{ border: none; padding: 0; }}
.st-key-auth_card [data-testid="stCheckbox"] label p {{ font-size: 15px; color: #2F2C5C; }}

@media (max-width: 900px) {{
  .cnx-hero {{ flex-direction: column; }} .cnx-illus {{ width: 70%; }}
  .cnx-hero h1 {{ font-size: 36px; }}
}}
</style>""",
        unsafe_allow_html=True,
    )
