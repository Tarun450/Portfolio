"""Generate lightweight SVG artwork for the portfolio.

Run: python scripts/make_assets.py
Creates project thumbnails, an avatar, and an OG cover under static/img/.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from palette import (  # noqa: E402
    BLUE,
    BLUE_SOFT,
    LIME,
    GREEN,
    GREEN_SOFT,
    INK,
    LINE,
    MUTED,
    PAPER,
    RED,
    RED_SOFT,
)

IMG = ROOT / "static" / "img"
PROJ = IMG / "projects"

W, H = 640, 400


def frame(inner: str, bg: str = PAPER) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img">
  <rect width="{W}" height="{H}" fill="{bg}"/>
  <g stroke="{LINE}" stroke-width="1" opacity=".55">
    <path d="M0 80h{W}M0 160h{W}M0 240h{W}M0 320h{W}"/>
    <path d="M80 0v{H}M160 0v{H}M240 0v{H}M320 0v{H}M400 0v{H}M480 0v{H}M560 0v{H}"/>
  </g>
  {inner}
</svg>"""


def label(text: str, x: int, y: int, size: int = 13, fill: str = MUTED, weight: int = 500) -> str:
    return (
        f'<text x="{x}" y="{y}" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" '
        f'font-size="{size}" letter-spacing="1.6" fill="{fill}" font-weight="{weight}">{text}</text>'
    )


def card(x: int, y: int, w: int, h: int, fill: str = "#FFFFFF", r: int = 18) -> str:
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
        f'stroke="{LINE}" stroke-width="1"/>'
    )


def build_assets() -> dict[Path, str]:
    # ---------------------------------------------------------------- scam simulator
    scam = frame(
        f"""
  {card(380, 46, 176, 312, "#FFFFFF", 26)}
  <rect x="396" y="62" width="144" height="280" rx="16" fill="#FAF8F3"/>
  <rect x="444" y="70" width="48" height="7" rx="3.5" fill="{INK}" opacity=".18"/>
  <circle cx="468" cy="150" r="34" fill="{RED_SOFT}"/>
  <path d="M468 134v22" stroke="{RED}" stroke-width="5" stroke-linecap="round"/>
  <circle cx="468" cy="170" r="3.4" fill="{RED}"/>
  {label("INCOMING CALL", 416, 208, 10, MUTED)}
  <text x="468" y="236" text-anchor="middle" font-family="Georgia, serif" font-size="19" fill="{INK}">Unknown number</text>
  <rect x="414" y="258" width="108" height="26" rx="13" fill="{GREEN}"/>
  <text x="468" y="275" text-anchor="middle" font-family="ui-sans-serif, system-ui" font-size="11" fill="#fff">Answer</text>
  <rect x="414" y="292" width="108" height="26" rx="13" fill="none" stroke="{LINE}"/>
  <text x="468" y="309" text-anchor="middle" font-family="ui-sans-serif, system-ui" font-size="11" fill="{MUTED}">Decline</text>
  {label("SCAM SIMULATION", 56, 64, 12, GREEN)}
  <text x="56" y="106" font-family="Georgia, serif" font-size="34" fill="{INK}">Digital arrest</text>
  <text x="56" y="142" font-family="Georgia, serif" font-size="34" font-style="italic" fill="{INK}">awareness.</text>
  {label("VULNERABILITY SCORE", 56, 196, 10)}
  <rect x="56" y="210" width="150" height="8" rx="4" fill="{LINE}"/>
  <rect x="56" y="210" width="96" height="8" rx="4" fill="{RED}"/>
  {label("3RD PLACE · GENZ PULSE 2025", 56, 356, 11, INK)}
"""
    )

    # ---------------------------------------------------------------- wifi chat
    wifi = frame(
        f"""
  {label("WI-FI DIRECT", 56, 64, 12, GREEN)}
  <text x="56" y="108" font-family="Georgia, serif" font-size="36" fill="{INK}">Chat without</text>
  <text x="56" y="146" font-family="Georgia, serif" font-size="36" font-style="italic" fill="{INK}">the internet.</text>
  <g stroke="{GREEN}" stroke-width="6" fill="none" stroke-linecap="round">
    <path d="M78 214a44 44 0 0 1 62 0"/>
    <path d="M94 232a22 22 0 0 1 30 0"/>
    <circle cx="109" cy="250" r="4" fill="{GREEN}" stroke="none"/>
  </g>
  <rect x="330" y="70" width="240" height="64" rx="20" fill="{GREEN}"/>
  <text x="352" y="108" font-family="ui-sans-serif, system-ui" font-size="16" fill="#fff">Hey, you online?</text>
  <rect x="380" y="156" width="210" height="64" rx="20" fill="#FFFFFF" stroke="{LINE}"/>
  <text x="402" y="194" font-family="ui-sans-serif, system-ui" font-size="16" fill="{INK}">No Wi-Fi needed.</text>
  <rect x="330" y="252" width="256" height="64" rx="20" fill="#FFFFFF" stroke="{LINE}"/>
  <text x="352" y="290" font-family="ui-sans-serif, system-ui" font-size="16" fill="{INK}">Nearby devices only.</text>
  {label("ANDROID · JAVA · OFFLINE", 56, 356, 11, INK)}
"""
    )

    # ---------------------------------------------------------------- limeonic
    limeonic = frame(
        f"""
  {label("LIMEONIC FORK", 56, 64, 12, LIME)}
  <text x="56" y="108" font-family="Georgia, serif" font-size="36" fill="{INK}">Lime</text>
  <text x="56" y="146" font-family="Georgia, serif" font-size="36" font-style="italic" fill="{INK}">&amp; Fresh.</text>
  {label("LIME IDENTITY · OWN SIGNING KEY", 56, 196, 10)}
  {card(330, 56, 250, 300, "#0F1A0A", 22)}
  <rect x="346" y="72" width="218" height="118" rx="14" fill="{LIME}" opacity=".85"/>
  <circle cx="455" cy="131" r="30" fill="#0F1A0A" opacity=".35"/>
  <path d="M449 118l20 13-20 13z" fill="#fff"/>
  <rect x="346" y="206" width="140" height="9" rx="4.5" fill="#FFFFFF" opacity=".85"/>
  <rect x="346" y="224" width="90" height="7" rx="3.5" fill="#FFFFFF" opacity=".4"/>
  <g fill="{LIME}">
    <rect x="346" y="262" width="8" height="26" rx="3"/>
    <rect x="360" y="252" width="8" height="36" rx="3"/>
    <rect x="374" y="266" width="8" height="22" rx="3"/>
    <rect x="388" y="246" width="8" height="42" rx="3"/>
    <rect x="402" y="258" width="8" height="30" rx="3"/>
  </g>
  <rect x="346" y="308" width="218" height="6" rx="3" fill="#FFFFFF" opacity=".2"/>
  <rect x="346" y="308" width="132" height="6" rx="3" fill="{LIME}"/>
  {label("STAGE 2A · THEME TOKENS", 56, 356, 11, INK)}
"""
    )

    # ---------------------------------------------------------------- reddit finder
    reddit = frame(
        f"""
  {label("AUTOMATION", 56, 64, 12, GREEN)}
  <text x="56" y="108" font-family="Georgia, serif" font-size="36" fill="{INK}">Find</text>
  <text x="56" y="146" font-family="Georgia, serif" font-size="36" font-style="italic" fill="{INK}">opportunities.</text>
  <g font-family="ui-sans-serif, system-ui" font-size="12" fill="{INK}">
    <rect x="56" y="196" width="118" height="42" rx="10" fill="#FFFFFF" stroke="{LINE}"/>
    <text x="72" y="222">Reddit posts</text>
    <rect x="208" y="196" width="118" height="42" rx="10" fill="#FFFFFF" stroke="{LINE}"/>
    <text x="224" y="222">AI filter</text>
    <rect x="360" y="196" width="118" height="42" rx="10" fill="#FFFFFF" stroke="{LINE}"/>
    <text x="376" y="222">Dedupe</text>
    <rect x="512" y="196" width="96" height="42" rx="10" fill="{GREEN}"/>
    <text x="528" y="222" fill="#fff">Telegram</text>
  </g>
  <g stroke="{GREEN}" stroke-width="2" fill="none">
    <path d="M174 217h34M326 217h34M478 217h34"/>
  </g>
  <g fill="{GREEN}"><circle cx="192" cy="217" r="3"/><circle cx="344" cy="217" r="3"/><circle cx="496" cy="217" r="3"/></g>
  {label("HUMAN REVIEW STAYS IN THE LOOP", 56, 300, 10)}
  {label("N8N · TELEGRAM · SHEETS", 56, 356, 11, INK)}
"""
    )

    # ---------------------------------------------------------------- n8n android
    n8n = frame(
        f"""
  {label("SELF-HOSTED", 56, 64, 12, GREEN)}
  <text x="56" y="108" font-family="Georgia, serif" font-size="36" fill="{INK}">n8n on</text>
  <text x="56" y="146" font-family="Georgia, serif" font-size="36" font-style="italic" fill="{INK}">Android.</text>
  {card(300, 56, 284, 300, "#0E1116", 18)}
  <rect x="316" y="72" width="252" height="26" rx="8" fill="#1A1F27"/>
  <circle cx="330" cy="85" r="4" fill="#EF4444"/><circle cx="344" cy="85" r="4" fill="#F59E0B"/><circle cx="358" cy="85" r="4" fill="#22C55E"/>
  <g font-family="ui-monospace, Menlo, monospace" font-size="12" fill="#9BE7C4">
    <text x="320" y="128">$ proot -0 debian</text>
    <text x="320" y="152" fill="#E5E7EB">$ npm i -g n8n</text>
    <text x="320" y="176" fill="#E5E7EB">$ n8n start</text>
    <text x="320" y="200" fill="#9BE7C4">editor: localhost:5678</text>
    <text x="320" y="224" fill="#9BE7C4">mcp: connected</text>
  </g>
  <rect x="316" y="250" width="252" height="1" fill="#2A303A"/>
  {label("TERMUX · DEBIAN PROOT", 56, 356, 11, INK)}
"""
    )

    # ---------------------------------------------------------------- olive & oak
    olive = frame(
        f"""
  {card(56, 56, 250, 300, "#FFFFFF", 16)}
  {label("OLIVE &amp; OAK", 80, 96, 11, GREEN)}
  <text x="80" y="136" font-family="Georgia, serif" font-size="30" fill="{INK}">Menu</text>
  <path d="M80 156h120" stroke="{LINE}"/>
  <g font-family="Georgia, serif" font-size="14" fill="{INK}">
    <text x="80" y="188">Charred octopus</text><text x="270" y="188" text-anchor="end">18</text>
    <text x="80" y="222">Truffle rigatoni</text><text x="270" y="222" text-anchor="end">16</text>
    <text x="80" y="256">Olive oil cake</text><text x="270" y="256" text-anchor="end">9</text>
  </g>
  <g stroke="{LINE}" stroke-width="1"><path d="M80 200h190M80 234h190M80 268h190"/></g>
  <circle cx="430" cy="150" r="70" fill="{GREEN_SOFT}"/>
  <path d="M430 108c-18 26-18 52 0 84 18-32 18-58 0-84z" fill="{GREEN}" opacity=".8"/>
  {label("STATIC · GITHUB PAGES", 330, 300, 11, INK)}
  {label("FREELANCE DEMO", 330, 324, 10)}
"""
    )

    # ---------------------------------------------------------------- hermes
    hermes = frame(
        f"""
  {label("AGENT SETUP", 56, 64, 12, GREEN)}
  <text x="56" y="108" font-family="Georgia, serif" font-size="36" fill="{INK}">Hermes</text>
  <text x="56" y="146" font-family="Georgia, serif" font-size="36" font-style="italic" fill="{INK}">on a phone.</text>
  <circle cx="440" cy="180" r="66" fill="none" stroke="{GREEN}" stroke-width="2"/>
  <circle cx="440" cy="180" r="44" fill="{GREEN_SOFT}"/>
  <circle cx="440" cy="180" r="16" fill="{GREEN}"/>
  <g stroke="{GREEN}" stroke-width="1.6" opacity=".7">
    <path d="M440 114v22M440 224v22M374 180h22M484 180h22"/>
    <path d="M393 133l16 16M471 211l16 16M487 133l-16 16M409 211l-16 16"/>
  </g>
  <g fill="{GREEN}"><circle cx="440" cy="112" r="5"/><circle cx="440" cy="248" r="5"/><circle cx="372" cy="180" r="5"/><circle cx="508" cy="180" r="5"/></g>
  {label("TERMUX · CLOUDFLARE WORKERS AI", 56, 356, 11, INK)}
"""
    )

    # ---------------------------------------------------------------- ai creator agent
    ai_creator = frame(
        f"""
  {label("EDITORIAL PIPELINE", 56, 64, 12, GREEN)}
  <text x="56" y="112" font-family="Georgia, serif" font-size="34" fill="{INK}">One post,</text>
  <text x="56" y="148" font-family="Georgia, serif" font-size="34" font-style="italic" fill="{INK}">or nothing.</text>
  <g font-family="ui-sans-serif, system-ui" font-size="11" fill="{INK}">
    <rect x="56" y="186" width="104" height="34" rx="9" fill="#FFFFFF" stroke="{LINE}"/>
    <text x="68" y="208">Hacker News</text>
    <rect x="170" y="186" width="76" height="34" rx="9" fill="#FFFFFF" stroke="{LINE}"/>
    <text x="182" y="208">GitHub</text>
    <rect x="56" y="230" width="104" height="34" rx="9" fill="#FFFFFF" stroke="{LINE}"/>
    <text x="68" y="252">arXiv cs.AI</text>
    <rect x="170" y="230" width="76" height="34" rx="9" fill="#FFFFFF" stroke="{LINE}"/>
    <text x="182" y="252">Security</text>
  </g>
  <rect x="56" y="286" width="180" height="36" rx="18" fill="{GREEN_SOFT}"/>
  <text x="146" y="309" text-anchor="middle" font-family="ui-sans-serif, system-ui" font-size="12" fill="{GREEN}">quality gate</text>
  <g stroke="{GREEN}" stroke-width="2" fill="none">
    <path d="M146 268v12"/>
    <path d="M242 304h94"/>
  </g>
  <path d="M330 298l9 6-9 6" fill="{GREEN}"/>
  {card(350, 56, 230, 300, "#0E1116", 22)}
  <rect x="366" y="72" width="198" height="26" rx="8" fill="#1A1F27"/>
  <circle cx="380" cy="85" r="4" fill="#EF4444"/><circle cx="394" cy="85" r="4" fill="#F59E0B"/><circle cx="408" cy="85" r="4" fill="#22C55E"/>
  <g font-family="ui-monospace, Menlo, monospace" font-size="12" fill="#9BE7C4">
    <text x="374" y="130">candidates 28</text>
    <text x="374" y="154">avg score 8.8</text>
    <text x="374" y="178">risk low</text>
    <text x="374" y="202">banned 23</text>
    <text x="374" y="226">overlap &lt; 50%</text>
    <text x="374" y="250">source ok</text>
  </g>
  <rect x="366" y="268" width="198" height="1" fill="#2A303A"/>
  <text x="374" y="300" font-family="ui-monospace, Menlo, monospace" font-size="13" fill="#9BE7C4">publish</text>
  <rect x="366" y="316" width="198" height="5" rx="2.5" fill="#FFFFFF" opacity=".14"/>
  <rect x="366" y="316" width="154" height="5" rx="2.5" fill="{GREEN}"/>
  {label("N8N · LLM · X API", 56, 356, 11, INK)}
"""
    )

    # ---------------------------------------------------------------- avatar
    avatar = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" role="img" aria-label="Tarun Tripuragiri monogram">
  <defs>
    <linearGradient id="ring" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#0E7C5A"/>
      <stop offset="1" stop-color="#34D399"/>
    </linearGradient>
  </defs>
  <circle cx="100" cy="100" r="98" fill="{PAPER}"/>
  <circle cx="100" cy="100" r="90" fill="none" stroke="url(#ring)" stroke-width="2" opacity=".8"/>
  <text x="100" y="122" text-anchor="middle" font-family="Georgia, serif" font-size="64" fill="{INK}" font-style="italic">T</text>
  <circle cx="150" cy="150" r="7" fill="{GREEN}"/>
</svg>"""

    # ---------------------------------------------------------------- og cover
    og = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" role="img">
  <rect width="1200" height="630" fill="{PAPER}"/>
  <g stroke="{LINE}" stroke-width="1" opacity=".5">
    <path d="M0 105h1200M0 210h1200M0 315h1200M0 420h1200M0 525h1200"/>
    <path d="M100 0v630M300 0v630M500 0v630M700 0v630M900 0v630M1100 0v630"/>
  </g>
  <circle cx="1030" cy="140" r="120" fill="{GREEN_SOFT}" opacity=".7"/>
  <text x="90" y="150" font-family="ui-monospace, Menlo, monospace" font-size="18" letter-spacing="4" fill="{GREEN}">PORTFOLIO — 2026</text>
  <text x="86" y="300" font-family="Georgia, serif" font-size="92" fill="{INK}">Tarun</text>
  <text x="86" y="392" font-family="Georgia, serif" font-size="92" fill="{INK}" font-style="italic">Tripuragiri</text>
  <text x="90" y="470" font-family="ui-sans-serif, system-ui" font-size="24" fill="{MUTED}">Developer · CS student · AI tooling &amp; automation</text>
  <text x="90" y="560" font-family="ui-monospace, Menlo, monospace" font-size="16" letter-spacing="2" fill="{INK}">github.com/Tarun450</text>
</svg>"""

    files = {
        PROJ / "scam.svg": scam,
        PROJ / "wifi.svg": wifi,
        PROJ / "limeonic.svg": limeonic,
        PROJ / "reddit.svg": reddit,
        PROJ / "n8n.svg": n8n,
        PROJ / "olive.svg": olive,
        PROJ / "hermes.svg": hermes,
        PROJ / "ai-creator.svg": ai_creator,
        IMG / "avatar.svg": avatar,
        IMG / "og-cover.svg": og,
    }

    return files


def main() -> None:
    PROJ.mkdir(parents=True, exist_ok=True)
    for path, content in build_assets().items():
        path.write_text(content, encoding="utf-8")
        print("wrote", path.relative_to(ROOT))


if __name__ == "__main__":
    main()
