"""Custom CSS themes (Light & Dark) for a modern AI SaaS Streamlit interface."""

from __future__ import annotations


def get_custom_css(theme: str = "light") -> str:
    """Return responsive, SaaS-style CSS with complete Light and Dark mode overrides."""
    is_dark = theme == "dark"

    bg_app = "#0B0F19" if is_dark else "#F8FAFC"
    bg_sidebar = "#111827" if is_dark else "#FFFFFF"
    bg_card = "#161E2E" if is_dark else "#FFFFFF"
    bg_card_subtle = "#1E293B" if is_dark else "#F1F5F9"
    bg_user_msg = "#172554" if is_dark else "#EFF6FF"
    bg_ai_msg = "#161E2E" if is_dark else "#FFFFFF"
    bg_code = "#0F172A" if is_dark else "#F1F5F9"
    text_primary = "#F1F5F9" if is_dark else "#0F172A"
    text_secondary = "#94A3B8" if is_dark else "#475569"
    text_muted = "#64748B" if is_dark else "#64748B"
    border_color = "#263244" if is_dark else "#E2E8F0"
    border_strong = "#334155" if is_dark else "#CBD5E1"
    accent = "#3B82F6" if is_dark else "#2563EB"
    accent_soft = "rgba(59, 130, 246, 0.14)" if is_dark else "rgba(37, 99, 235, 0.08)"
    badge_green_bg = "rgba(16, 185, 129, 0.16)" if is_dark else "#ECFDF5"
    badge_green_fg = "#34D399" if is_dark else "#047857"
    shadow_sm = "0 1px 2px rgba(0, 0, 0, 0.35)" if is_dark else "0 1px 3px rgba(15, 23, 42, 0.06)"
    shadow_md = "0 4px 12px rgba(0, 0, 0, 0.4)" if is_dark else "0 4px 14px rgba(15, 23, 42, 0.07)"
    color_scheme = "dark" if is_dark else "light"

    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {{
    color-scheme: {color_scheme};
    --dm-bg-app: {bg_app};
    --dm-bg-sidebar: {bg_sidebar};
    --dm-bg-card: {bg_card};
    --dm-bg-subtle: {bg_card_subtle};
    --dm-bg-user: {bg_user_msg};
    --dm-bg-ai: {bg_ai_msg};
    --dm-bg-code: {bg_code};
    --dm-text: {text_primary};
    --dm-text-secondary: {text_secondary};
    --dm-text-muted: {text_muted};
    --dm-border: {border_color};
    --dm-border-strong: {border_strong};
    --dm-accent: {accent};
    --dm-accent-soft: {accent_soft};
    --dm-green-bg: {badge_green_bg};
    --dm-green-fg: {badge_green_fg};
    --dm-shadow-sm: {shadow_sm};
    --dm-shadow-md: {shadow_md};
}}

html, body, [class*="css"] {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}}

/* Main App Canvas */
.stApp, section[data-testid="stMain"] {{
    background-color: var(--dm-bg-app) !important;
    color: var(--dm-text) !important;
}}

/* Clean Top Header */
#MainMenu, footer, div[data-testid="stAppDeployButton"], div[data-testid="stDecoration"] {{
    display: none !important;
}}
header[data-testid="stHeader"] {{
    background: transparent !important;
}}
header[data-testid="stHeader"] button,
button[data-testid="stExpandSidebarButton"],
button[data-testid="stSidebarCollapseButton"] {{
    color: var(--dm-text) !important;
}}

/* Force native Streamlit Markdown & text elements to match active theme */
div[data-testid="stMarkdownContainer"],
div[data-testid="stMarkdownContainer"] p,
div[data-testid="stMarkdownContainer"] li,
div[data-testid="stMarkdownContainer"] ul,
div[data-testid="stMarkdownContainer"] ol,
div[data-testid="stMarkdownContainer"] strong,
div[data-testid="stMarkdownContainer"] em,
div[data-testid="stMarkdownContainer"] h1,
div[data-testid="stMarkdownContainer"] h2,
div[data-testid="stMarkdownContainer"] h3,
div[data-testid="stMarkdownContainer"] h4,
div[data-testid="stMarkdownContainer"] th,
div[data-testid="stMarkdownContainer"] td,
div[data-testid="stHeading"] * {{
    color: var(--dm-text) !important;
}}
div[data-testid="stMarkdownContainer"] a {{
    color: var(--dm-accent) !important;
}}
div[data-testid="stMarkdownContainer"] code {{
    background-color: var(--dm-bg-code) !important;
    color: var(--dm-text) !important;
    padding: 0.12rem 0.35rem;
    border-radius: 5px;
}}
div[data-testid="stCaptionContainer"],
div[data-testid="stCaptionContainer"] * {{
    color: var(--dm-text-secondary) !important;
}}

/* Sidebar Styling */
section[data-testid="stSidebar"] {{
    background-color: var(--dm-bg-sidebar) !important;
    border-right: 1px solid var(--dm-border) !important;
}}
section[data-testid="stSidebar"] > div {{
    background-color: var(--dm-bg-sidebar) !important;
}}
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] label p {{
    color: var(--dm-text) !important;
}}

/* Main Content Width */
.block-container {{
    max-width: 920px;
    padding-top: 1.5rem;
    padding-bottom: 6rem;
}}

/* Brand Header in Sidebar */
.dm-brand {{
    display: flex;
    align-items: center;
    gap: 0.7rem;
    padding: 0.25rem 0 0.75rem 0;
    border-bottom: 1px solid var(--dm-border);
    margin-bottom: 0.9rem;
}}
.dm-brand-icon {{
    width: 36px;
    height: 36px;
    border-radius: 10px;
    background: var(--dm-accent);
    color: #FFFFFF !important;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    font-size: 1rem;
    flex-shrink: 0;
    box-shadow: var(--dm-shadow-sm);
}}
.dm-brand-title {{
    font-size: 1.05rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: var(--dm-text);
    line-height: 1.2;
}}
.dm-brand-sub {{
    font-size: 0.74rem;
    color: var(--dm-text-muted);
}}

/* File Uploader (Sidebar) */
section[data-testid="stFileUploaderDropzone"] {{
    background-color: var(--dm-bg-subtle) !important;
    border: 1.5px dashed var(--dm-border-strong) !important;
    border-radius: 12px !important;
    color: var(--dm-text) !important;
    padding: 0.85rem !important;
}}
section[data-testid="stFileUploaderDropzone"] span,
section[data-testid="stFileUploaderDropzone"] small,
section[data-testid="stFileUploaderDropzone"] div,
div[data-testid="stFileUploaderDropzoneInstructions"] * {{
    color: var(--dm-text-secondary) !important;
}}
section[data-testid="stFileUploaderDropzone"] svg {{
    fill: var(--dm-text-secondary) !important;
    color: var(--dm-text-secondary) !important;
}}
section[data-testid="stFileUploaderDropzone"] button {{
    background-color: var(--dm-bg-card) !important;
    color: var(--dm-text) !important;
    border: 1px solid var(--dm-border-strong) !important;
    border-radius: 8px !important;
}}
section[data-testid="stFileUploaderDropzone"] button:hover {{
    border-color: var(--dm-accent) !important;
    color: var(--dm-accent) !important;
}}
div[data-testid="stFileUploaderFile"] {{
    background-color: var(--dm-bg-card) !important;
    border: 1px solid var(--dm-border) !important;
    border-radius: 10px !important;
    padding: 0.35rem 0.6rem !important;
    margin-top: 0.4rem !important;
}}
div[data-testid="stFileUploaderFileName"],
div[data-testid="stFileUploaderFile"] small,
div[data-testid="stFileUploaderFileData"] * {{
    color: var(--dm-text) !important;
}}
div[data-testid="stFileUploaderFile"] small {{
    color: var(--dm-text-secondary) !important;
}}
div[data-testid="stFileUploaderDeleteBtn"] button {{
    background: transparent !important;
    border: none !important;
    color: var(--dm-text-secondary) !important;
}}
div[data-testid="stFileUploaderDeleteBtn"] button svg {{
    fill: var(--dm-text-secondary) !important;
}}

/* Selectboxes & Inputs (React Aria ComboBox + BaseWeb fallback) */
div[data-testid="stSelectbox"] div[role="group"],
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div {{
    background-color: var(--dm-bg-card) !important;
    border: 1px solid var(--dm-border-strong) !important;
    border-radius: 10px !important;
    color: var(--dm-text) !important;
}}
div[data-testid="stSelectbox"] input[role="combobox"],
div[data-testid="stSelectbox"] button[aria-label="Open"],
div[data-testid="stSelectbox"] div[data-baseweb="select"] *,
div[data-baseweb="select"] span,
div[data-baseweb="select"] div,
div[data-baseweb="input"] input {{
    background-color: transparent !important;
    color: var(--dm-text) !important;
    -webkit-text-fill-color: var(--dm-text) !important;
}}
div[data-testid="stSelectbox"] svg,
div[data-baseweb="select"] svg {{
    fill: var(--dm-text-secondary) !important;
    color: var(--dm-text-secondary) !important;
}}
.react-aria-Popover,
div[role="listbox"],
div[data-baseweb="popover"] > div,
ul[data-baseweb="menu"] {{
    background-color: var(--dm-bg-card) !important;
    border: 1px solid var(--dm-border) !important;
    color: var(--dm-text) !important;
    border-radius: 10px !important;
}}
[role="option"] {{
    background-color: var(--dm-bg-card) !important;
    color: var(--dm-text) !important;
}}
[role="option"]:hover,
[role="option"][aria-selected="true"],
[role="option"][data-focused="true"] {{
    background-color: var(--dm-bg-subtle) !important;
    color: var(--dm-text) !important;
}}

/* Sidebar Document Cards */
.dm-doc-card {{
    background: var(--dm-bg-card);
    border: 1px solid var(--dm-border);
    border-radius: 10px;
    padding: 0.65rem 0.75rem;
    margin-bottom: 0.45rem;
    transition: border-color 0.15s ease, transform 0.15s ease;
}}
.dm-doc-card:hover {{
    border-color: var(--dm-accent);
}}
.dm-doc-name {{
    font-size: 0.84rem;
    font-weight: 600;
    color: var(--dm-text);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}}
.dm-doc-meta {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 0.3rem;
    font-size: 0.74rem;
    color: var(--dm-text-secondary);
}}
.dm-status-badge {{
    display: inline-flex;
    align-items: center;
    gap: 0.25rem;
    padding: 0.1rem 0.45rem;
    border-radius: 999px;
    background: var(--dm-green-bg);
    color: var(--dm-green-fg) !important;
    font-weight: 600;
    font-size: 0.68rem;
}}

/* Welcome Hero */
.dm-hero {{
    background: var(--dm-bg-card);
    border: 1px solid var(--dm-border);
    border-radius: 16px;
    padding: 2rem 1.75rem;
    margin-top: 0.75rem;
    margin-bottom: 1.25rem;
    box-shadow: var(--dm-shadow-md);
}}
.dm-hero-pill {{
    display: inline-block;
    padding: 0.22rem 0.65rem;
    border-radius: 999px;
    background: var(--dm-accent-soft);
    color: var(--dm-accent) !important;
    font-size: 0.74rem;
    font-weight: 600;
    margin-bottom: 0.75rem;
}}
.dm-hero h1 {{
    font-size: 1.75rem;
    font-weight: 700;
    letter-spacing: -0.025em;
    color: var(--dm-text);
    margin: 0 0 0.5rem 0;
}}
.dm-hero p {{
    font-size: 0.96rem;
    line-height: 1.6;
    color: var(--dm-text-secondary);
    margin: 0;
}}
.dm-stat-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 0.75rem;
    margin-top: 1.25rem;
}}
.dm-stat-chip {{
    background: var(--dm-bg-subtle);
    border: 1px solid var(--dm-border);
    border-radius: 10px;
    padding: 0.45rem 0.8rem;
    font-size: 0.8rem;
    color: var(--dm-text-secondary);
}}
.dm-stat-chip strong {{
    color: var(--dm-text);
}}

/* Chat Message Bubbles */
div[data-testid="stChatMessage"] {{
    background-color: var(--dm-bg-ai) !important;
    border: 1px solid var(--dm-border) !important;
    border-radius: 14px !important;
    padding: 0.95rem 1.15rem !important;
    margin-bottom: 0.75rem !important;
    box-shadow: var(--dm-shadow-sm);
    color: var(--dm-text) !important;
}}
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{
    background-color: var(--dm-bg-user) !important;
}}
.dm-msg-meta {{
    font-size: 0.72rem;
    color: var(--dm-text-muted);
    margin-top: 0.35rem;
    margin-bottom: 0.4rem;
}}

/* Source Citation Cards */
.dm-sources-header {{
    font-size: 0.76rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--dm-text-muted);
    margin: 0.65rem 0 0.4rem 0;
}}
.dm-source-card {{
    background: var(--dm-bg-card);
    border: 1px solid var(--dm-border);
    border-radius: 10px;
    padding: 0.7rem 0.85rem;
    margin-bottom: 0.45rem;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
}}
.dm-source-card:hover {{
    border-color: var(--dm-accent);
    box-shadow: var(--dm-shadow-sm);
}}
.dm-source-top {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    margin-bottom: 0.3rem;
}}
.dm-source-title {{
    font-size: 0.82rem;
    font-weight: 600;
    color: var(--dm-text);
}}
.dm-source-badges {{
    display: flex;
    align-items: center;
    gap: 0.35rem;
    flex-shrink: 0;
}}
.dm-page-pill {{
    background: var(--dm-accent-soft);
    color: var(--dm-accent) !important;
    font-size: 0.71rem;
    font-weight: 600;
    padding: 0.12rem 0.48rem;
    border-radius: 999px;
}}
.dm-score-pill {{
    background: var(--dm-bg-subtle);
    color: var(--dm-text-secondary) !important;
    font-size: 0.7rem;
    font-weight: 500;
    padding: 0.12rem 0.45rem;
    border-radius: 999px;
}}
.dm-source-excerpt {{
    font-size: 0.8rem;
    line-height: 1.48;
    color: var(--dm-text-secondary);
}}

/* Buttons, Download Buttons, and Popover Triggers */
.stButton > button,
.stDownloadButton > button,
div[data-testid="stPopover"] > div > button,
button[data-testid="stBaseButton-secondary"],
button[data-testid="stBaseButton-primary"],
div[data-testid="stFormSubmitButton"] > button {{
    border-radius: 9px !important;
    border: 1px solid var(--dm-border-strong) !important;
    background-color: var(--dm-bg-card) !important;
    color: var(--dm-text) !important;
    font-weight: 500 !important;
    font-size: 0.83rem !important;
    transition: all 0.15s ease !important;
}}
.stButton > button:hover,
.stDownloadButton > button:hover,
div[data-testid="stPopover"] > div > button:hover,
button[data-testid="stBaseButton-secondary"]:hover,
div[data-testid="stFormSubmitButton"] > button:hover {{
    border-color: var(--dm-accent) !important;
    color: var(--dm-accent) !important;
    background-color: var(--dm-accent-soft) !important;
    transform: translateY(-1px);
}}
.stButton > button:disabled,
button[data-testid="stBaseButton-secondary"]:disabled {{
    opacity: 0.45 !important;
}}
div[data-testid="stPopover"] button svg {{
    fill: currentColor !important;
    color: currentColor !important;
}}

/* Popover Body, Status Widget, Alerts & Dialog Modal */
div[data-testid="stAlert"],
div[data-testid="stAlertContainer"],
div[role="alert"] {{
    background-color: var(--dm-accent-soft) !important;
    color: var(--dm-text) !important;
    border: 1px solid var(--dm-border-strong) !important;
    border-radius: 12px !important;
}}
div[data-testid="stAlert"] *,
div[data-testid="stAlertContainer"] * {{
    color: var(--dm-text) !important;
}}
div[data-testid="stPopoverBody"],
div[data-testid="stDialog"] div[role="dialog"],
div[data-testid="stStatusWidget"] {{
    background-color: var(--dm-bg-card) !important;
    color: var(--dm-text) !important;
    border: 1px solid var(--dm-border) !important;
}}
div[data-testid="stStatusWidget"] * {{
    color: var(--dm-text) !important;
}}
div[data-testid="stTextArea"] textarea {{
    background-color: var(--dm-bg-subtle) !important;
    color: var(--dm-text) !important;
    border: 1px solid var(--dm-border) !important;
}}
div[data-testid="stCodeBlock"] pre {{
    background-color: var(--dm-bg-code) !important;
    color: var(--dm-text) !important;
}}

/* Bottom Container & Chat Input (eliminates dark bar & fixes input contrast) */
div[data-testid="stBottom"],
div[data-testid="stBottom"] > div,
div[data-testid="stBottomBlockContainer"] {{
    background-color: var(--dm-bg-app) !important;
    background: var(--dm-bg-app) !important;
}}
div[data-testid="stBottom"] {{
    border-top: 1px solid var(--dm-border);
}}
div[data-testid="stChatInput"],
div[data-testid="stChatInput"] > div,
div[data-testid="stChatInput"] [data-baseweb="textarea"] {{
    background-color: var(--dm-bg-card) !important;
    border-color: var(--dm-border-strong) !important;
    border-radius: 14px !important;
    color: var(--dm-text) !important;
}}
div[data-testid="stChatInput"] > div {{
    border: 1.5px solid var(--dm-border-strong) !important;
    box-shadow: var(--dm-shadow-md) !important;
}}
div[data-testid="stChatInput"] > div:focus-within {{
    border-color: var(--dm-accent) !important;
}}
textarea[data-testid="stChatInputTextArea"] {{
    background-color: transparent !important;
    color: var(--dm-text) !important;
    -webkit-text-fill-color: var(--dm-text) !important;
    caret-color: var(--dm-accent) !important;
}}
textarea[data-testid="stChatInputTextArea"]::placeholder {{
    color: var(--dm-text-muted) !important;
    -webkit-text-fill-color: var(--dm-text-muted) !important;
    opacity: 1 !important;
}}
button[data-testid="stChatInputSubmitButton"] {{
    background-color: var(--dm-accent) !important;
    color: #FFFFFF !important;
    border-radius: 10px !important;
    border: none !important;
}}
button[data-testid="stChatInputSubmitButton"]:disabled {{
    background-color: var(--dm-bg-subtle) !important;
    color: var(--dm-text-muted) !important;
}}
button[data-testid="stChatInputSubmitButton"] svg {{
    fill: currentColor !important;
}}

/* Responsive Adjustments */
@media (max-width: 768px) {{
    .block-container {{
        padding-left: 0.9rem;
        padding-right: 0.9rem;
    }}
    .dm-hero {{
        padding: 1.35rem 1.15rem;
    }}
    .dm-hero h1 {{
        font-size: 1.4rem;
    }}
}}
</style>
"""
