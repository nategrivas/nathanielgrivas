#!/usr/bin/env python3
"""Builds nathanielgrivas.com into ../dist.

Data: src/hoods.py (neighborhoods, city rules), src/lamap.py (vector map), src/posts/*.html (LA Guide).
Each post file starts with a JSON header inside an HTML comment:
<!--{"title":"...","slug":"...","date":"2026-11-25","category":"Living in LA","description":"...","cta":"buy","hoods":["bhpo"]}-->
Run: python3 src/build.py
"""
import json, re, shutil, html, datetime, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hoods import HOODS, BY_SLUG, CITIES, REGIONS, TAGS, DEALS  # noqa: E402
import lamap  # noqa: E402
import photos  # noqa: E402
from photos import PHOTOS  # noqa: E402
import places  # noqa: E402
import v8  # noqa: E402
from v8 import aerial, reviews_band, trust_row, GBP_URL, stars, REVIEWS  # noqa: E402
import guide_build as G  # noqa: E402
GUIDES = G.load()
import history as HI  # noqa: E402
HIST = HI.load()
import pockets as PKT
POCKETS = PKT.load()
import math  # noqa: E402
from urllib.parse import quote_plus  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
SITE = "https://www.nathanielgrivas.com"
PHONE = "310-269-5541"
TEL = "+13102695541"
EMAIL = "nate.grivas@compass.com"
FORM_TO = EMAIL
# Ad tracking: paste the IDs here when the ad accounts exist (Google tag like "AW-123..." or "G-...", Meta pixel number)
GTAG_ID = "G-VFLK06QTHW"
META_PIXEL = ""


def ad_tags():
    out = ""
    if GTAG_ID:
        # Google Analytics, loaded once the page is idle so it never slows the first paint. Skipped for Global Privacy Control.
        out += (f"<script>if(navigator.globalPrivacyControl!==true){{window.dataLayer=window.dataLayer||[];window.gtag=function(){{dataLayer.push(arguments)}};"
                f"gtag('js',new Date());gtag('config','{GTAG_ID}',{{allow_google_signals:false,allow_ad_personalization_signals:false}});"
                f"addEventListener('load',function(){{(window.requestIdleCallback||function(f){{setTimeout(f,1200)}})(function(){{var s=document.createElement('script');s.async=1;"
                f"s.src='https://www.googletagmanager.com/gtag/js?id={GTAG_ID}';document.head.appendChild(s)}},{{timeout:2500}})}})}}</script>")
    if META_PIXEL:
        out += ("<script>!function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};"
                "if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];"
                f"s.parentNode.insertBefore(t,s)}}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');fbq('init','{META_PIXEL}');fbq('track','PageView');</script>")
    return out
ADDR = "9454 Wilshire Blvd, Ste 100, Beverly Hills, CA 90212"
DRE = "02410660"
CO_DRE = "01991628"
SAME_AS = [
    "https://www.compass.com/agents/nathaniel-grivas/",
    "https://orbrodskygroup.com/agents/nate-grivas",
    "https://www.linkedin.com/in/nathaniel-grivas-ab15b7234/",
    "https://www.instagram.com/nategrivas/",
    "https://www.zillow.com/profile/nate%20grivas",
    "https://www.realtor.com/realestateagents/6992bfc5702a1b78f9011763",
    "https://www.homes.com/real-estate-agents/nathaniel-grivas/zkpdjdw/",
    "https://www.google.com/search?kgmid=/g/11nr10vv1j",
]

# 3721 Evans came off the MLS on Dec 17, 2026 at $4.8M and relists in January.
# Nate, Dec 26: "put it back on the website with the old price." So it is back everywhere with $4,800,000 as "Featured", plus one line that it is
# temporarily off the MLS. It does not say "For sale" or "Active" until it is back on the MLS (or Or confirms the seller OK'd public marketing).
# When it relists: set EVANS = ("For sale", "$X.XM", "$X,XXX,XXX") with the new price and rebuild. To hide the price again: ("Off market", NOP, NOP).
NOP = "NOPRICEX"
EVANS = ("Featured", "$4.8M", "$4,800,000")
EVANS_NOTE = "Temporarily off the MLS. Ask Nathaniel about availability." if EVANS[0] == "Featured" else ""

PROPS = {
    "evans": dict(tag=EVANS[0], price=EVANS[1], addr="3721 Evans St", area="Los Feliz", spec="8 beds, 10 baths, 4,989 sq ft",
                  img="evans.jpg", url="https://www.compass.com/homedetails/3721-Evans-St-W-Los-Angeles-CA-90027/1K38M8_pid/", site="https://3721evans.com/", page="/homes/3721-evans/"),
    "zelzah": dict(tag="Coming soon", price="$599K", addr="5142 Zelzah Ave #26", area="Encino", spec="2 beds, 3 baths, 1,304 sq ft",
                   img="zelzah.jpg", url="https://www.compass.com/homedetails/5142-Zelzah-Ave-Unit-26-Encino-CA-91316/1I672I_pid/"),
    "edgecliffe": dict(tag="Leased", price="$6,995", per="/mo", addr="1436 Edgecliffe Dr #103", area="Silver Lake", spec="4 beds, 4.5 baths, 2,600 sq ft", sold=True, rep="Landlord",
                       img="edgecliffe.jpg", url="https://www.compass.com/homedetails/1436-Edgecliffe-Dr-Unit-103-Los-Angeles-CA-90026/2FWSH6_pid/", page="/homes/1436-edgecliffe/"),
    "fuller": dict(tag="Sold", price="$3.275M", addr="616 N Fuller Ave", area="Fairfax District", rep="Buyer & seller", sold=True,
                   img="fuller.jpg", url="https://www.compass.com/homedetails/616-N-Fuller-Ave-Los-Angeles-CA-90036/2072900371372293281_lid/", page="/homes/616-fuller/"),
    "lanark": dict(tag="Sold", price="$1.155M", addr="18748 Lanark St", area="Reseda", rep="Seller", sold=True,
                   img="lanark.jpg", url="https://www.compass.com/homedetails/18748-Lanark-St-Los-Angeles-CA-91335/2169982850442083505_lid/", page="/homes/18748-lanark/"),
    "hartland": dict(tag="Sold", price="$825K", addr="14757 Hartland St", area="Van Nuys", rep="Buyer", sold=True,
                     img="hartland.jpg", url="https://www.compass.com/homedetails/14757-Hartland-St-Van-Nuys-CA-91405/2115491441809620633_lid/", page="/homes/14757-hartland/"),
    "glenville": dict(tag="Leased", price="$3,400", per="/mo", addr="1127 Glenville Dr #2", area="Pico-Robertson", rep="Tenant & landlord", sold=True,
                      img="glenville.jpg", url="https://www.compass.com/homedetails/1127-Glenville-Dr-Unit-2-Los-Angeles-CA-90035/2190057374525691585_lid/"),
}
BG = "https://orbrodskygroup.com/"
ACTIVE = (["evans"] if EVANS[0] == "For sale" else []) + ["zelzah"]
OFFM = [] if EVANS[0] == "For sale" else ["evans"]
SOLD = ["edgecliffe", "fuller", "lanark", "hartland", "glenville"]

CATEGORIES = ["Overrated vs. Underrated", "Eat & Drink", "Living in LA", "Renting in LA", "Courts & Outdoors",
              "Laws & Money", "Build & Develop", "Market Reports"]
CTAS = {
    "buy": ("Thinking about buying here?", "Share what you want and your budget. Nathaniel will send what fits, including homes that aren't on the market yet."),
    "sell": ("Curious what your home would sell for?", "Nathaniel pulls the real comps for your street and gives it to you straight, no listing pitch attached."),
    "rent": ("Looking for a place?", "Share your budget, area and move-in date. Nathaniel will send what's worth seeing and what to skip."),
    "build": ("Wondering what your lot can hold?", "Send the address. Nathaniel will check the zoning and show what you could build, ADU and lot split included."),
}
TOOLS = [
    ("neighborhood-quiz", "Find your place in LA", "Buy, rent, invest or build. Get matched to the right areas.", "quiz"),
    ("transfer-tax", "Transfer tax & mansion tax calculator", "What a sale costs in transfer taxes in LA, Santa Monica, Culver City, Beverly Hills and more.", "tax"),
    ("mortgage", "What will it cost per month?", "Payment, taxes, insurance and HOA, plus the price your budget really buys.", "home"),
    ("rent-vs-buy", "Rent vs. buy", "Run your real numbers and see the year buying pulls ahead, if it does.", "scale"),
    ("compare", "Compare two neighborhoods", "Side by side: rules, schools, price level and what daily life is like.", "split"),
    ("la-rules", "LA isn't one city", "Transfer taxes, rent control and schools change at every city line. Here's the map.", "map"),
]

ICONS = {
    "build": '<svg viewBox="0 0 24 24"><path d="M4 21V4h11l4 4M4 8h15M12 8v4"/><rect x="10" y="12" width="4" height="3"/><path d="M2 21h9"/></svg>',
    "key": '<svg viewBox="0 0 24 24"><circle cx="8" cy="15" r="4"/><path d="m11 12 9-9M16 7l2 2M14 9l2 2"/></svg>',
    "sign": '<svg viewBox="0 0 24 24"><path d="M5 21V3M5 5h14v8H5M9 9h6"/></svg>',
    "up": '<svg viewBox="0 0 24 24"><path d="m3 17 6-6 4 4 8-8M15 7h6v6"/></svg>',
    "eat": '<svg viewBox="0 0 24 24"><path d="M7 3v8M4 3v5a3 3 0 0 0 6 0V3M7 11v10M17 3c-2 2-3 4.5-3 7.5h3V21"/></svg>',
    "drink": '<svg viewBox="0 0 24 24"><path d="M5 4h14l-7 8zM12 12v8M8 20h8"/></svg>',
    "golf": '<svg viewBox="0 0 24 24"><path d="M9 21V3l8 3.5L9 10"/><path d="M5 21h9"/></svg>',
    "film": '<svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 5v14M17 5v14M3 9.5h4M3 14.5h4M17 9.5h4M17 14.5h4"/></svg>',
    "show": '<svg viewBox="0 0 24 24"><path d="M4 7a2 2 0 0 0 2-2h12a2 2 0 0 0 2 2v3a2 2 0 0 0 0 4v3a2 2 0 0 0-2 2H6a2 2 0 0 0-2-2v-3a2 2 0 0 0 0-4z"/><path d="M13 7v2M13 11v2M13 15v2"/></svg>',
    "out": '<svg viewBox="0 0 24 24"><path d="m3 18 6-10 4 6 2-3 6 7z"/><path d="M3 21.5c2-1.3 4-1.3 6 0s4 1.3 6 0 4-1.3 6 0"/></svg>',
    "call": '<svg viewBox="0 0 24 24"><path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/></svg>',
    "text": '<svg viewBox="0 0 24 24"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>',
    "email": '<svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
    "in": '<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M8 10v7M8 7v.01M12 17v-4a2 2 0 0 1 4 0v4M12 10v7"/></svg>',
    "quiz": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6V14M12 17v.01"/></svg>',
    "tax": '<svg viewBox="0 0 24 24"><rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 11h2M12 11h2M16 11v.01M8 15h2M12 15h2M16 15v2"/></svg>',
    "home": '<svg viewBox="0 0 24 24"><path d="M3 11 12 4l9 7M5 10v10h14V10M10 20v-6h4v6"/></svg>',
    "scale": '<svg viewBox="0 0 24 24"><path d="M12 4v16M5 20h14M6 8h12M6 8l-3 6a3 3 0 0 0 6 0zM18 8l-3 6a3 3 0 0 0 6 0z"/></svg>',
    "split": '<svg viewBox="0 0 24 24"><rect x="3" y="4" width="8" height="16" rx="2"/><rect x="13" y="4" width="8" height="16" rx="2"/></svg>',
    "map": '<svg viewBox="0 0 24 24"><path d="m3 6 6-2 6 2 6-2v14l-6 2-6-2-6 2zM9 4v14M15 6v14"/></svg>',
    "arrow": '<svg viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    "search": '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg>',
    "pin": '<svg viewBox="0 0 24 24"><path d="M12 21s7-6.1 7-11.5A7 7 0 0 0 5 9.5C5 14.9 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>',
    "value": '<svg viewBox="0 0 24 24"><path d="M3 11 12 4l9 7M5 10v10h14V10"/><path d="M12 17v-5M9.5 13.5h4a1.5 1.5 0 0 0 0-3h-3"/></svg>',
    "list": '<svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="3"/><path d="M7 9h10M7 13h10M7 17h6"/></svg>',
    "team": '<svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M3 19a6 6 0 0 1 12 0M14 19a4.5 4.5 0 0 1 7 0"/></svg>',
    "news": '<svg viewBox="0 0 24 24"><path d="M4 5h13v14H6a2 2 0 0 1-2-2z"/><path d="M17 9h3v8a2 2 0 0 1-2 2h-1M7 9h7M7 13h7M7 16h4"/></svg>',
    "guide": '<svg viewBox="0 0 24 24"><path d="M4 5a2 2 0 0 1 2-2h12v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5M8 7h6"/></svg>',
    "tools": '<svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/></svg>',
}

e = html.escape
TIER = {1: "$", 2: "$$", 3: "$$$", 4: "$$$$"}
TIER_WORD = {1: "Most attainable", 2: "Moderate", 3: "Upper", 4: "Top of market"}
ORDER = sorted(HOODS, key=lambda h: (REGIONS.index(h["region"]), h["name"]))


# ------------------------------------------------------------------ shell
OG_SIZE = '\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">'
CO_URL = "https://www.compass.com/agents/nathaniel-grivas/"


def logos(cls="", link=False, stack=False):
    """The Brodsky Group and Compass logos, drawn in the text color of wherever they sit."""
    tbg = f'<span class="lg {"lg-tbgs" if stack else "lg-tbg"}" role="img" aria-label="The Brodsky Group"></span>'
    co = '<span class="lg lg-co" role="img" aria-label="Compass"></span>'
    if link:
        tbg = f'<a href="{BG}" target="_blank" rel="noopener">{tbg}</a>'
        co = f'<a href="{CO_URL}" target="_blank" rel="noopener">{co}</a>'
    return f'<div class="logos{(" " + cls) if cls else ""}">{tbg}<span class="lg-x" aria-hidden="true"></span>{co}</div>'



ND_URL = "https://nextdoor.com/page/nathaniel-grivas-realtor-los-angeles-ca/"
ND_STROKE = ' fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
SOC_PATHS = {
    "ig": "M7.0301.084c-1.2768.0602-2.1487.264-2.911.5634-.7888.3075-1.4575.72-2.1228 1.3877-.6652.6677-1.075 1.3368-1.3802 2.127-.2954.7638-.4956 1.6365-.552 2.914-.0564 1.2775-.0689 1.6882-.0626 4.947.0062 3.2586.0206 3.6671.0825 4.9473.061 1.2765.264 2.1482.5635 2.9107.308.7889.72 1.4573 1.388 2.1228.6679.6655 1.3365 1.0743 2.1285 1.38.7632.295 1.6361.4961 2.9134.552 1.2773.056 1.6884.069 4.9462.0627 3.2578-.0062 3.668-.0207 4.9478-.0814 1.28-.0607 2.147-.2652 2.9098-.5633.7889-.3086 1.4578-.72 2.1228-1.3881.665-.6682 1.0745-1.3378 1.3795-2.1284.2957-.7632.4966-1.636.552-2.9124.056-1.2809.0692-1.6898.063-4.948-.0063-3.2583-.021-3.6668-.0817-4.9465-.0607-1.2797-.264-2.1487-.5633-2.9117-.3084-.7889-.72-1.4568-1.3876-2.1228C21.2982 1.33 20.628.9208 19.8378.6165 19.074.321 18.2017.1197 16.9244.0645 15.6471.0093 15.236-.005 11.977.0014 8.718.0076 8.31.0215 7.0301.0839m.1402 21.6932c-1.17-.0509-1.8053-.2453-2.2287-.408-.5606-.216-.96-.4771-1.3819-.895-.422-.4178-.6811-.8186-.9-1.378-.1644-.4234-.3624-1.058-.4171-2.228-.0595-1.2645-.072-1.6442-.079-4.848-.007-3.2037.0053-3.583.0607-4.848.05-1.169.2456-1.805.408-2.2282.216-.5613.4762-.96.895-1.3816.4188-.4217.8184-.6814 1.3783-.9003.423-.1651 1.0575-.3614 2.227-.4171 1.2655-.06 1.6447-.072 4.848-.079 3.2033-.007 3.5835.005 4.8495.0608 1.169.0508 1.8053.2445 2.228.408.5608.216.96.4754 1.3816.895.4217.4194.6816.8176.9005 1.3787.1653.4217.3617 1.056.4169 2.2263.0602 1.2655.0739 1.645.0796 4.848.0058 3.203-.0055 3.5834-.061 4.848-.051 1.17-.245 1.8055-.408 2.2294-.216.5604-.4763.96-.8954 1.3814-.419.4215-.8181.6811-1.3783.9-.4224.1649-1.0577.3617-2.2262.4174-1.2656.0595-1.6448.072-4.8493.079-3.2045.007-3.5825-.006-4.848-.0608M16.953 5.5864A1.44 1.44 0 1 0 18.39 4.144a1.44 1.44 0 0 0-1.437 1.4424M5.8385 12.012c.0067 3.4032 2.7706 6.1557 6.173 6.1493 3.4026-.0065 6.157-2.7701 6.1506-6.1733-.0065-3.4032-2.771-6.1565-6.174-6.1498-3.403.0067-6.156 2.771-6.1496 6.1738M8 12.0077a4 4 0 1 1 4.008 3.9921A3.9996 3.9996 0 0 1 8 12.0077",
    "g": "M12.48 10.92v3.28h7.84c-.24 1.84-.853 3.187-1.787 4.133-1.147 1.147-2.933 2.4-6.053 2.4-4.827 0-8.6-3.893-8.6-8.72s3.773-8.72 8.6-8.72c2.6 0 4.507 1.027 5.907 2.347l2.307-2.307C18.747 1.44 16.133 0 12.48 0 5.867 0 .307 5.387.307 12s5.56 12 12.173 12c3.573 0 6.267-1.173 8.373-3.36 2.16-2.16 2.84-5.213 2.84-7.667 0-.76-.053-1.467-.173-2.053H12.48z",
    "zl": "M12.006 0L1.086 8.627v3.868c3.386-2.013 11.219-5.13 14.763-6.015.11-.024.16.005.227.078.372.427 1.586 1.899 1.916 2.301a.128.128 0 0 1-.03.195 43.607 43.607 0 0 0-6.67 6.527c-.03.037-.006.043.012.03 2.642-1.134 8.828-2.94 11.622-3.452V8.627zm-.48 11.177c-2.136.708-8.195 3.307-10.452 4.576V24h21.852v-7.936c-2.99.506-11.902 3.16-15.959 5.246a.183.183 0 0 1-.23-.036l-2.044-2.429c-.055-.061-.062-.098.011-.208 1.574-2.3 4.789-5.899 6.833-7.418.042-.03.031-.06-.012-.042Z",
    "nd": "M3.5 12.6 9.2 8 M9.2 20.5v-6.8a4.9 4.9 0 0 1 9.8 0v6.8",
    "li": "M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"
}


def soc_icons(cls=""):
    """Nathaniel's profiles as icons: on every page, in the top bar."""
    links = [("Instagram", SAME_AS[3], "ig"), ("LinkedIn", SAME_AS[2], "li"), ("Google reviews", GBP_URL, "g"),
             ("Nextdoor", ND_URL, "nd"), ("Zillow", SAME_AS[4], "zl")]
    return (f'<nav class="soc-i{(" " + cls) if cls else ""}" aria-label="Nathaniel online">'
            + "".join(f'<a href="{u}" target="_blank" rel="noopener" aria-label="{n}" title="{n}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{SOC_PATHS[k]}"{ND_STROKE if k == "nd" else ""}/></svg></a>' for n, u, k in links)
            + '</nav>')


def head(title, desc, path, extra="", og="og-card.jpg"):
    for suf in (" | Nathaniel Grivas", " | Local LA"):
        if len(title) > 60 and title.endswith(suf):
            title = title[:-len(suf)]
    canon = SITE + path
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>if(!matchMedia('(prefers-reduced-motion: reduce)').matches){{document.documentElement.classList.add('mo');setTimeout(function(){{document.documentElement.classList.add('mo-go')}},2600)}}</script>
<meta name="google-site-verification" content="v0i-yFNdiWlE7Je_p4i7otiPYUqq3cAZPWjkhuNGM1o">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Nathaniel Grivas">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{SITE}/img/{og}">{OG_SIZE if og == "og-card.jpg" else ""}
<meta property="og:image:alt" content="Nathaniel Grivas, REALTOR&reg; with The Brodsky Group at Compass">
<meta name="twitter:image" content="{SITE}/img/{og}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#f7f4ef">
<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">
<link rel="alternate" type="text/markdown" href="{md_url(path)}" title="Plain text version for AI and screen readers">
<meta name="ng-to" content="{FORM_TO}">
<link rel="icon" href="{rel(path)}assets/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<script type="speculationrules">{{"prefetch":[{{"where":{{"and":[{{"selector_matches":"a[href^='/']"}},{{"not":{{"selector_matches":"a[href$='.md'],a[href$='.txt']"}}}}]}},"eagerness":"moderate"}}]}}</script>
<link rel="preconnect" href="https://images.unsplash.com">
<link rel="preconnect" href="https://basemap.nationalmap.gov">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&family=Manrope:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{rel(path)}assets/style.css">
<link rel="stylesheet" href="{rel(path)}assets/fx.css">
{ad_tags()}{extra}
</head>
<body>"""


def rel(path):
    return "/"


def md_url(path):
    return "/index.md" if path == "/" else path.rstrip("/") + ".md"



def nav(path, active, over=False):
    """One header on every page: name with The Brodsky Group | Compass, five menu items, the phone number."""
    caret = '<svg viewBox="0 0 10 6" aria-hidden="true"><path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.4"/></svg>'
    def cur(k):
        return ' aria-current="page"' if k == active else ""
    def top(n, h, kids=None):
        if not kids:
            return f'<a href="{h}"{cur(MENU_KEYS.get(h, ""))}>{n}</a>'
        on = ' aria-current="page"' if active in {k for _, _, k in kids} else ""
        dd = "".join(f'<a href="{kh}"{cur(kk)}>{kn}</a>' for kn, kh, kk in kids)
        return f'<div class="nav-dd"><a href="{h}"{on} aria-haspopup="true">{n}{caret}</a><div class="dd">{dd}</div></div>'
    links = "".join(top(n, h, kids) for n, h, kids in MENU)
    mgroups = ""
    for n, h, kids in MENU:
        if kids:
            mgroups += f'<div class="mn-g"><p>{n}</p>' + "".join(f'<a href="{kh}"{cur(kk)}>{kn}</a>' for kn, kh, kk in kids) + '</div>'
        else:
            mgroups += f'<div class="mn-g"><a class="mn-solo" href="{h}"{cur(MENU_KEYS.get(h, ""))}>{n}</a></div>'
    cls = "top over" if over else "top"
    return f"""<header class="{cls}"><div class="wrap hd">
<a class="brand brand-lg" href="/" aria-label="Nathaniel Grivas home"><span class="sr">Nathaniel Grivas, REALTOR&reg;, </span><span class="lg lg-tbg" role="img" aria-label="The Brodsky Group"></span><span class="bk-x" aria-hidden="true"></span><span class="lg lg-co" role="img" aria-label="Compass"></span></a>
<nav class="nav" aria-label="Main">{links}</nav>
<a class="hd-tel" href="tel:{TEL}">{ICONS['call']}<span>{PHONE}</span></a>
<button class="hd-menu" type="button" aria-expanded="false" aria-controls="mnav" aria-label="Menu"><span></span><span></span></button>
</div>
<div class="mnav" id="mnav" hidden><div class="wrap mn-in">
<nav class="mn-links" aria-label="Menu">{mgroups}</nav>
<div class="mn-act"><a class="btn solid" href="tel:{TEL}">{ICONS['call']}Call {PHONE}</a><a class="btn" href="sms:{TEL}">{ICONS['text']}Text</a><button class="btn" type="button" data-cmdk>{ICONS['search']}Search</button></div>
{soc_icons("mn-soc")}
</div></div>
</header>"""


MENU = [
    ("Buy", "/buy/", [("Find a home", "/buy/", "buy"), ("Listings", "/listings/", "listings"), ("Lease a home", "/lease/", "rent")]),
    ("Sell", "/home-value/", [("What's my home worth?", "/home-value/", "value"), ("Seller financing", "/sell-with-seller-financing/", "split"), ("Sell to a builder", "/sell-to-a-builder/", "build"), ("Market Temperature", "/market-temperature/", "market")]),
    ("LA News", "/news/", None),
    ("Local LA", "/neighborhoods/", [("Neighborhoods &amp; map", "/neighborhoods/", "explore"), ("Free tools", "/tools/", "tools"), ("Moving to Los Angeles", "/moving-to-los-angeles/", "guide")]),
    ("About", "/about/", None),
]
MENU_KEYS = {"/news/": "news", "/about/": "about"}

def nl_form(cls=""):
    """Weekly newsletter signup. Goes to Nathaniel through FormSubmit; the daily CRM import tags it ALL."""
    return (f'<form class="nl {cls}" data-to="{FORM_TO}" novalidate>'
            f'<label class="nl-f"><span class="sr-only">First name</span><input name="name" type="text" autocomplete="given-name" placeholder="First name"></label>'
            f'<label class="nl-f nl-e"><span class="sr-only">Email</span><input name="email" type="email" autocomplete="email" placeholder="Email" required></label>'
            f'<button class="btn solid" type="submit">Subscribe</button>'
            f'<p class="nl-msg" role="status" aria-live="polite"></p></form>')


def nl_band():
    return (f'<section class="band nl-band"><div class="wrap nl-wrap"><div class="nl-copy"><p class="kick">The weekly newsletter</p>'
            f'<h2>One email a week</h2><p>From Nathaniel and The Brodsky Group. Unsubscribe anytime.</p></div>{nl_form()}</div></section>')


def foot(path, scripts=(), active=""):
    year = datetime.date.today().year
    cols = ""
    for reg in REGIONS:
        items = "".join(f'<li><a href="/neighborhoods/{h["slug"]}/">{e(h["name"])}</a></li>' for h in ORDER if h["region"] == reg)
        cols += f'<div><h4>{e(reg)}</h4><ul>{items}</ul></div>'
    regions = "".join(f'<li><a href="/neighborhoods/#{slug(r_)}">{e(r_)}</a></li>' for r_ in REGIONS)
    tools = "".join(f'<li><a href="/tools/{s_}/">{e(t)}</a></li>' for s_, t, _, _ in TOOLS)
    extra = "".join(f'<script src="/assets/{s_}" defer></script>' for s_ in scripts)
    def cur(k):
        return ' aria-current="page"' if k == active else ""
    strip = "" if (path in ("/", "/listings/", "/about/", "/buy/", "/lease/", "/home-value/", "/moving-to-los-angeles/", "/sell-with-seller-financing/", "/sell-before-foreclosure/") or path.startswith("/homes/") or path.startswith("/neighborhoods/") or path == "/tools/neighborhood-quiz/") else featured_strip()
    news = "" if (path == "/" or path.startswith(("/news", "/journal"))) else zipper("/news/", quiet=True)
    def col(t, links):
        return f'<div><h4>{t}</h4><ul>' + "".join(f'<li><a href="{h}">{n}</a></li>' for n, h in links) + '</ul></div>'
    cols4 = (col("Buy", [("Find a home", "/buy/"), ("Listings", "/listings/"), ("Lease a home", "/lease/")])
             + col("Sell", [("What's my home worth?", "/home-value/"), ("Seller financing", "/sell-with-seller-financing/"), ("Sell to a builder", "/sell-to-a-builder/"), ("Selling before foreclosure", "/sell-before-foreclosure/"), ("West LA agent", "/west-los-angeles-real-estate-agent/"), ("Market Temperature", "/market-temperature/")])
             + col("Local LA", [("LA News", "/news/"), ("Neighborhoods &amp; map", "/neighborhoods/"), ("Free tools", "/tools/"), ("Moving to Los Angeles", "/moving-to-los-angeles/")])
             + col("Nathaniel", [("About", "/about/"), ("Google reviews", GBP_URL), ("The Brodsky Group", BG), ("Compass profile", CO_URL), ("Privacy", "/privacy/")]))
    return f"""{strip}{news}<footer class="foot"><div class="wrap">
<div class="ft-top">
<div class="ft-id"><a class="ft-wm" href="/">Nathaniel Grivas</a>
<p>REALTOR&reg; with <a href="{BG}" rel="noopener">The Brodsky Group</a> at <a href="{CO_URL}" rel="noopener">Compass</a><br>{ADDR}<br><a href="tel:{TEL}">{PHONE}</a> &middot; <a href="mailto:{EMAIL}">{EMAIL}</a></p>
{soc_icons("ft-soc")}</div>
<div class="ft-nl"><p class="kick">The weekly newsletter</p><p>One email a week on the LA market, from Nathaniel and The Brodsky Group.</p>{nl_form("dark")}</div>
</div>
<div class="ft-cols">{cols4}</div>
<details><summary>All neighborhoods</summary><div class="foot-hoods">{cols}</div></details>
<div class="legal">Nathaniel Grivas, REALTOR&reg;, DRE #{DRE}. Compass is a licensed real estate broker, DRE #{CO_DRE}. Equal Housing Opportunity.
Neighborhood and rules information is general, simplified and subject to change; confirm details for a specific property with the city, county or a professional. Calculators give estimates, not tax or legal advice. Listing information is shown for marketing purposes and may have changed since posting. Neighborhood photos via <a href="https://unsplash.com/" rel="noopener">Unsplash</a>. &copy; {year} Nathaniel Grivas. Also on <a href="{SAME_AS[5]}" rel="noopener">Realtor.com</a>.</div>
</div></footer>
<nav class="dock" aria-label="Quick">
<a href="/home-value/"{cur("value")}>{ICONS['value']}Free Valuation</a>
<a href="/buy/"{cur("buy")}>{ICONS['home']}Buy</a>
<a href="/news/"{cur("news")}>{ICONS['news']}LA News</a>
<a href="sms:{TEL}">{ICONS['text']}Text</a>
<a class="call" href="tel:{TEL}">{ICONS['call']}Call</a>
</nav>
<div class="cmdk" id="cmdk" hidden role="dialog" aria-modal="true" aria-label="Search the site">
<div class="cmdk-box"><div class="cmdk-in">{ICONS['search']}<input id="cmdk-q" type="search" placeholder="Neighborhood, ZIP code, tool or topic" autocomplete="off" aria-controls="cmdk-list"><kbd data-close>esc</kbd></div>
<ul class="cmdk-list" id="cmdk-list" role="listbox"></ul>
<div class="cmdk-foot"><span>&uarr;&darr; move</span><span>&crarr; open</span><span>esc close</span></div></div></div>
<dialog class="ngd" id="ngd-reach" aria-labelledby="ngd-reach-t"><div class="ngd-box">
<button class="ngd-x" type="button" data-close aria-label="Close">&times;</button>
<p class="kick">Call Nathaniel</p>
<h2 id="ngd-reach-t"><a class="ngd-num" href="tel:{TEL}">{PHONE}</a></h2>
<p class="ngd-note">Your phone app should open now. Using your phone instead? Dial the number or scan the code with your camera.</p>
<div class="ngd-qr"><img src="/img/qr-call.svg" data-call="/img/qr-call.svg" data-text="/img/qr-text.svg" alt="QR code to call {PHONE}" width="168" height="168"></div>
<div class="ngd-row"><button class="btn" type="button" data-copy="{PHONE}">Copy number</button><a class="btn" data-alt href="sms:{TEL}">Text instead</a><button class="btn" type="button" data-msg>Send a message</button></div>
</div></dialog>
<dialog class="ngd ngd-msg" id="ngd-msg" aria-labelledby="ngd-msg-t"><div class="ngd-box">
<button class="ngd-x" type="button" data-close aria-label="Close">&times;</button>
<p class="kick">Message Nathaniel</p>
<h2 id="ngd-msg-t">How can Nathaniel help?</h2>
<div class="ngd-paths"><a href="/home-value/"><b>What's my home worth?</b><span>Free valuation from the sales on your street</span></a><a href="/buy/"><b>Find me a home</b><span>New, coming-soon and off-market homes</span></a><a href="/lease/"><b>Lease a home, or lease yours out</b><span>Lease search or a free lease estimate</span></a></div>
<p class="ngd-note">Something else? Send Nathaniel a note, or call or text <a href="tel:{TEL}">{PHONE}</a>.</p>
{lead_form("/", title="Message from website", need_first=True, btn="Send message", show_pills=False)}
</div></dialog>
<script src="/assets/track.js" defer></script><script src="/assets/site.js" defer></script><script src="/assets/lead.js" defer></script><script src="/assets/fx.js" defer></script><script src="/assets/motion.js" defer></script>{extra}
</body></html>"""


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def ld(obj):
    return f'<script type="application/ld+json">{json.dumps(obj)}</script>'


def crumbs_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(items)]}


# ------------------------------------------------------------------ components
def prop_card(key, r):
    p = PROPS[key]
    per = f"<small>{p['per']}</small>" if p.get("per") else ""
    sold = p.get("sold")
    live = "" if sold else " live"
    bottom = (f'<div class="meta"><b>{e(p["area"])}</b>Represented {e(p["rep"].lower())}</div>' if sold
              else f'<div class="meta"><b>{e(p["area"])}</b>{e(p["spec"])}</div>')
    card = f"""<a class="card" href="{p.get('page') or p['url']}"{'' if p.get('page') else ' rel="noopener"'}>
<div class="ph"><span class="tag{live}">{e(p['tag'])}</span><img src="{r}img/{p['img']}" alt="{e(p['addr'])}, {e(p['area'])}" loading="lazy" width="960" height="720">
<div class="info"><div class="price">{p['price']}{per}</div><div class="addr">{e(p['addr'])}</div></div></div>
{bottom}</a>"""
    if p.get("site"):
        host = p["site"].split("//")[1].strip("/")
        return f'<div class="cardwrap">{card}<a class="cardsite" href="{p["site"]}" rel="noopener">Property website: {host} &#8599;</a></div>'
    return card


EVANS_PHOTOS = [
    ("p01", "3721 Evans St W from the street"), ("p03", "Great room, kitchen and floating staircase"),
    ("p04", "Chef's kitchen with professional range and pot filler"), ("p05", "Dining area beside the kitchen"),
    ("p08", "Upstairs primary suite with sitting area and walls of glass"), ("p09", "Primary suite opening to a private balcony"),
    ("p13", "Primary bath with freestanding soaking tub"), ("p14", "Primary walk-in closet with custom built-ins"),
    ("p21", "Game room and lounge with wet bar opening to the backyard"), ("p29", "Lower-level lounge opening to the yard"),
    ("p22", "Second primary suite on the lower level"), ("p02", "Main rooftop with covered outdoor kitchen, fire pit and lounge seating"),
    ("p41", "Main rooftop at dusk with the fire pit lit"), ("p32", "ADU kitchen and living room"), ("p40", "ADU private rooftop deck"),
]

EDGE_PHOTOS = [
    ("e01", "1436 Edgecliffe Dr from the street"), ("e02", "The view toward the Hollywood Sign"),
    ("e03", "Deck with views over Silver Lake"), ("e04", "The building from Edgecliffe Dr"),
    ("e05", "Living level with wide-plank floors and an open stair"), ("e06", "Living room (virtually staged)"),
    ("e07", "Dining area (virtually staged)"), ("e08", "Living and dining with the kitchen beyond (virtually staged)"),
]
GALLERIES = {"evans": ("evans", EVANS_PHOTOS), "edgecliffe": ("edgecliffe", EDGE_PHOTOS)}

FEATURED = {
    "evans": dict(
        title="3721 Evans St W", where="Los Feliz, Los Angeles, CA 90027", status=EVANS[0], price=EVANS[2],
        stats=[("8", "Bedrooms"), ("10", "Bathrooms"), ("4,989", "Sq ft"), ("2", "Primary suites"), ("2", "Rooftop lounges")],
        line="A brand-new modern compound in Los Feliz: a five-bedroom main house and a three-bedroom ADU, each with its own rooftop lounge.",
        body=["Architectural sophistication meets warm, organic design in this brand-new modern compound in the heart of Los Feliz. A five-bedroom main residence pairs with a fully independent three-bedroom ADU, and each home is crowned by its own rooftop lounge with panoramic hillside and mountain views.",
              "The great room opens to a view balcony and a chef's kitchen built around a fluted-wood island with Thermador appliances. Upstairs, the primary suite has its own balcony, a sitting area, a custom walk-in closet and a spa-style bath with a freestanding soaking tub. Downstairs, a game room with a wet bar, a theatre and a second primary suite open to a private, hedge-lined backyard.",
              "The rooftop over the main house has a covered outdoor kitchen, a stone fire pit, built-in lounge seating and room to add a spa. The ADU has its own entrance, full kitchen, two balconies and a rooftop deck, so it works for guests, family, an office or rental income. Minutes from Los Feliz Village, Griffith Park, Sunset Junction and Silver Lake."],
        poster="/img/evans/p01.jpg", loop="/img/evans/loop-1080b.mp4", loop_poster="/img/evans/loop-1080.jpg",
        film="/img/evans/film-1080.mp4", film_len="1:22",
        site="https://3721evans.com/", compass="https://www.compass.com/homedetails/3721-Evans-St-W-Los-Angeles-CA-90027/1K38M8_pid/",
        credit="Listed by The Brodsky Group at Compass"),
    "fuller": dict(
        title="616 N Fuller Ave", where="Fairfax District, Los Angeles, CA 90036", status="Sold", price="$3,275,000",
        stats=[("7", "Bedrooms"), ("8", "Bathrooms"), ("5,257", "Sq ft"), ("7,334", "Sq ft lot"), ("2016", "Built")],
        line="A three-level modern home with a pool in the Fairfax District. Nathaniel sold it with seller financing, representing both the sellers and the buyer.",
        body=["The sellers carried the loan, so the buyer closed without a bank. Nathaniel built the structure, protected the sellers and closed it in October 2026. Complicated is fine."],
        poster="/img/fuller.jpg", vimeo="1180538967", film_len="1:00",
        compass="https://www.compass.com/homedetails/616-N-Fuller-Ave-Los-Angeles-CA-90036/2072900371372293281_lid/",
        credit="Sold by Nathaniel Grivas of The Brodsky Group at Compass"),
    "edgecliffe": dict(
        title="1436 Edgecliffe Dr, Unit 103", where="Silver Lake, Los Angeles, CA 90026", status="Leased", price="$6,995/mo",
        stats=[("4", "Bedrooms"), ("4.5", "Bathrooms"), ("2,600", "Sq ft"), ("3", "Garage spaces")],
        line="A new-construction Silver Lake townhome with four bedrooms, four and a half baths, Hollywood Sign views and three garage spaces. Leased in December 2026 at $6,995 a month.",
        body=["A brand-new townhome on Edgecliffe Drive in Silver Lake. Four bedrooms and four and a half baths sit across about 2,600 square feet, with wide-plank floors, an open stair and big windows that pull in the light.",
              "Views run across Silver Lake to the hills and the Hollywood Sign, and a deck takes them in. Three garage spaces come with the home.",
              "Minutes from Sunset Junction, the Silver Lake Reservoir and Echo Park Lake. Nathaniel leased it on December 14, 2026 at $6,995 a month."],
        poster="/img/edgecliffe/e01.jpg", ldtype="Accommodation",
        compass="https://www.compass.com/homedetails/1436-Edgecliffe-Dr-Unit-103-Los-Angeles-CA-90026/2FWSH6_pid/",
        credit="Listed and leased by Nathaniel Grivas of The Brodsky Group at Compass"),
}


def film_evans(big=False):
    f = FEATURED["evans"]
    # A short local loop plays on its own; the full film (with sound) loads only when someone asks for sound.
    return (f'<div class="film film-wide" data-film data-full="{f["film"]}">'
            f'<video data-src="{f["loop"]}" poster="{f["loop_poster"]}" muted loop playsinline autoplay preload="none" aria-label="Video tour of 3721 Evans St W"></video>'
            f'<button type="button" class="film-snd" aria-label="Turn sound on" aria-pressed="false"></button></div>')


def film_fuller():
    f = FEATURED["fuller"]
    return (f'<div class="film film-tall" data-vimeo="{f["vimeo"]}">'
            f'<img src="{f["poster"]}" alt="616 N Fuller Ave" loading="lazy"></div>')


def featured_section(heading="Featured homes", kick="Watch the films"):
    e_, f_ = FEATURED["evans"], FEATURED["fuller"]
    def cap(k, f):
        links = f'<a href="{PROPS[k]["page"]}">See the home &rarr;</a>'
        if f.get("site"):
            links += f'<a href="{f["site"]}" rel="noopener">{f["site"].split("//")[1].strip("/")} &#8599;</a>'
        return (f'<div class="fh-cap"><span class="fh-st{" live" if f["status"] != "Sold" else ""}">{e(f["status"])} &middot; {e(f["price"])}</span>'
                f'<h3><a href="{PROPS[k]["page"]}">{e(f["title"])}</a></h3><p>{e(f["where"].split(",")[0])} &middot; {" &middot; ".join(v + " " + l.lower() for v, l in f["stats"][:3])}</p>'
                f'<div class="fh-links">{links}</div></div>')
    return (f'<section class="band lux-band featured" id="featured"><div class="wrap">'
            f'<div class="lux-head"><p class="kick">{e(kick)}</p><h2>{e(heading)}</h2></div>'
            f'<div class="feat-grid"><div class="feat-a">{film_evans()}{cap("evans", e_)}</div>'
            f'<div class="feat-b">{film_fuller()}{cap("fuller", f_)}</div></div></div></section>')


def featured_strip():
    cards = ""
    for k in ("evans", "fuller"):
        f = FEATURED[k]
        cards += (f'<a class="fs-card" href="{PROPS[k]["page"]}"><span class="fs-ph"><img src="{f["poster"]}" alt="" loading="lazy"><span class="fs-play" aria-hidden="true"></span></span>'
                  f'<span class="fs-t"><small>{e(f["status"])} &middot; {e(f["price"])}</small><b>{e(f["title"])}</b><span>{e(f["where"].split(",")[0])} &middot; Watch the film</span></span></a>')
    return f'<section class="fstrip" aria-label="Featured homes"><div class="wrap"><p class="kick">Featured homes</p><div class="fs-row">{cards}</div></div></section>'


def use_base():
    return f'<use href="#la" x="0" y="0" width="{lamap.W:g}" height="{lamap.HH:g}"/>'


def mini_map(h, width=170, aspect=0.56, r=1.0):
    lat, lng = h["ll"]
    x, y, w, hh = lamap.view_around(lat, lng, width=width, aspect=aspect)
    cx, cy = lamap.proj(lat, lng)
    return (f'<svg class="mini" viewBox="{x:.1f} {y:.1f} {w:.1f} {hh:.1f}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
            f'{use_base()}<circle class="halo" cx="{cx}" cy="{cy}" r="{9 * r:g}"/><circle class="pt" cx="{cx}" cy="{cy}" r="{3.6 * r:g}"/></svg>')


def hood_card(h, r, extra_cls="", eager=False):
    c = CITIES[h["city"]]
    chips = f'<span>{e(c["short"])}</span><span title="{TIER_WORD[h["tier"]]}">{TIER[h["tier"]]}</span>'
    ph = PHOTOS.get(h["slug"])
    media = (ph_img(ph[0][0], ph[0][1], 520, 0.56, "(max-width:700px) 92vw, 300px", cls="hc-img", eager=eager) if ph
             else aerial(*h["ll"], z=15, cols=3, rows=3, ts=180, cls="hc-aer"))
    return f"""<a class="hcard{extra_cls}" href="{r}neighborhoods/{h['slug']}/" data-slug="{h['slug']}" data-region="{slug(h['region'])}" data-tags="{' '.join(h['tags'])}" data-name="{e(h['name'].lower())}" data-zips="{h['zips']}">
<div class="hc-media">{media}</div>
<div class="hc-body"><span class="hc-reg">{e(h['region'])}</span><h3>{e(h['name'])}</h3><p>{e(h['line'])}</p>
<div class="hc-chips">{chips}</div></div></a>"""


def big_map(r, active=None, interactive=True):
    dots = []
    for h in ORDER:
        cx, cy = lamap.proj(*h["ll"])
        on = " on" if active == h["slug"] else ""
        dots.append(f'<a class="dot{on}" href="{r}neighborhoods/{h["slug"]}/" data-slug="{h["slug"]}" data-region="{slug(h["region"])}" data-tags="{" ".join(h["tags"])}" data-zips="{h["zips"]}" data-line="{e(h["line"])}" aria-label="{e(h["name"])}">'
                    f'<g transform="translate({cx} {cy})"><g class="s"><circle class="hit" r="12"/><circle class="ring" r="9"/><circle class="pt" r="4.6"/><text x="9" y="4">{e(h["name"])}</text></g></g></a>')
    return (f'<svg class="lamap{" live" if interactive else ""}" viewBox="0 0 {lamap.W:g} {lamap.HH:g}" role="img" aria-label="Map of Los Angeles neighborhoods">'
            f'{use_base()}<g class="places">{lamap.labels()}</g><g class="dots">{"".join(dots)}</g></svg>')


def hero_map(h):
    lat, lng = h["ll"]
    x, y, w, hh = lamap.view_around(lat, lng, width=330, aspect=0.5, fx=0.62)
    k = w / 1000
    dots = []
    for o in HOODS:
        cx, cy = lamap.proj(*o["ll"])
        if not (x - 30 < cx < x + w + 30 and y - 30 < cy < y + hh + 30):
            continue
        me = o["slug"] == h["slug"]
        if not me and cx < x + 0.5 * w:
            dots.append(f'<a class="dot" href="/neighborhoods/{o["slug"]}/" aria-label="{e(o["name"])}"><circle class="pt" cx="{cx}" cy="{cy}" r="1.5"/></a>')
            continue
        cls = "dot on" if me else "dot"
        fs = 7.4 if me else 3.9
        dots.append(f'<a class="{cls}" href="/neighborhoods/{o["slug"]}/"><circle class="ring" cx="{cx}" cy="{cy}" r="{6.5 if me else 3}"/><circle class="pt" cx="{cx}" cy="{cy}" r="{2.6 if me else 1.5}"/>'
                    f'<text x="{cx + (5 if me else 3):.1f}" y="{cy + (2.6 if me else 1.4):.1f}" font-size="{fs}">{e(o["name"])}</text></a>')
    hx, hy = lamap.proj(lat, lng)
    return (f'<svg class="heromap" viewBox="{x:.1f} {y:.1f} {w:.1f} {hh:.1f}" data-cx="{hx}" data-cy="{hy}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
            f'{use_base()}<g class="places">{lamap.labels(scale=k * 1.6)}</g><g class="dots">{"".join(dots)}</g></svg>')


def lead_form(r, preset="", msg="", title="", need_first=False, btn="Send to Nathaniel", show_pills=True):
    opts = ["Buy", "Sell", "Rent", "Invest", "Build"]
    pills = "".join(
        f'<label><input type="checkbox" name="looking" value="{o}"{" checked" if o.lower() == preset else ""}> {o}</label>'
        for o in opts)
    who = """<div class="f"><label>Name<input name="name" autocomplete="name" required></label></div>
<div class="f"><label>Phone<input name="phone" type="tel" autocomplete="tel"></label></div>
<div class="f full"><label>Email<input name="email" type="email" autocomplete="email" required></label></div>"""
    need = (f"""<div class="f full"><span class="lbl">I'm looking to</span><div class="pills">{pills}</div></div>""" if show_pills else "") + f"""
<div class="f full"><label>{"Your message" if need_first else "Anything Nathaniel should know?"}<textarea name="message" placeholder="{"What you're looking to buy, sell or rent, the area, timing, an address" if need_first else "Area, budget, timing, an address you're curious about"}">{e(msg)}</textarea></label></div>"""
    body = need + "\n" + who if need_first else who + "\n" + need
    return f"""<form class="lead" data-to="{FORM_TO}" data-subject="{e(title or 'New website lead')}" novalidate>
{body}
<div class="f full"><button class="btn solid" type="submit">{e(btn)}</button></div>
<p class="formmsg" role="status" aria-live="polite"></p>
<p class="formnote">Goes straight to Nathaniel. He replies within a day, usually sooner. By sending, you agree Nathaniel can contact you by call, text or email about real estate, including his weekly newsletter. Reply STOP to opt out of texts. <a href="/privacy/">Privacy</a></p>
</form>"""


INTAKE = "/tools/neighborhood-quiz/"


def intake_url(goal="", area=""):
    q = []
    if goal:
        q.append(f"goal={goal}")
    if area:
        q.append(f"area={area}")
    return INTAKE + ("?" + "&amp;".join(q) if q else "")


def contact_band(r, heading="Tell Nathaniel what you're after", sub="Buying, selling, renting, investing or building. Start here.", preset="", msg="", title="", form=False, area=""):
    if not form:
        btn = {"sell": "Get my home's value", "rent": "Start my rental search", "build": "Tell me about the project", "invest": "Start my search"}.get(preset, "Start my search")
        return f"""<section class="band" id="contact"><div class="wrap"><div class="ctaband glass">
<img src="/img/nate-sm.jpg" alt="Nathaniel Grivas" width="88" height="110" loading="lazy">
<div class="cb-t"><h2>{e(heading)}</h2><p>{e(sub)}</p></div>
<div class="cb-b"><a class="btn solid big" href="{intake_url(preset, area)}">{btn}</a><a class="btn big" href="sms:{TEL}">{ICONS['text']}Text</a><a class="btn big" href="tel:{TEL}">{ICONS['call']}Call</a></div>
</div></div></section>"""
    q = ICONS
    return f"""<section class="band" id="contact"><div class="wrap contact">
<div><p class="eyebrow">Contact</p><h2>{e(heading)}</h2>
<p class="lede" style="margin-top:8px;font-size:15.5px">{e(sub)}</p>
<div class="quickc">
<a href="tel:{TEL}">{q['call']}<div><b>Call {PHONE}</b><span>Talk it through</span></div></a>
<a href="sms:{TEL}">{q['text']}<div><b>Text</b><span>{PHONE}</span></div></a>
<a href="mailto:{EMAIL}">{q['email']}<div><b>Email</b><span>{EMAIL}</span></div></a>
<a href="{BG}" rel="noopener">{q['team']}<div><b class="ext">The Brodsky Group</b><span>His team at Compass Beverly Hills</span></div></a>
</div></div>
{lead_form(r, preset, msg, title)}
</div></section>"""


def team_band(img, title, line):
    return team_section(img)


def team_section(img="team.jpg", bio=None):
    bio = bio or ("Nathaniel represents buyers, sellers, landlords and developers with The Brodsky Group at Compass Beverly Hills. "
                  "Pricing, competitive offers, leasing, new construction, teardown and lot analysis, ADU feasibility and off-market sourcing.")
    return f"""<section class="band"><div class="wrap teamwrap">
<figure class="teamband"><img src="/img/{img}" alt="The Brodsky Group team at Compass" width="2000" height="1333" loading="lazy">
<figcaption>The Brodsky Group &middot; Compass Beverly Hills</figcaption></figure>
<div class="mecard glass">
<div class="who"><img src="/img/nate.jpg" alt="Nathaniel Grivas" width="84" height="84" loading="lazy"><div><h2>Nathaniel Grivas</h2><span>REALTOR&reg; &middot; DRE #{DRE}</span></div></div>
<p>{e(bio)}</p>
<div class="cta-row" style="margin-top:0"><a class="btn solid" href="/#contact">Work with Nathaniel</a><a class="btn ext" href="{BG}" rel="noopener">The Brodsky Group</a><a class="btn" href="/about/">About Nathaniel</a></div>
</div></div></section>"""


def ph_img(pid, alt, w=800, ratio=None, sizes="(max-width:700px) 92vw, 33vw", eager=False, cls=""):
    h = int(w * ratio) if ratio else None
    ld_ = 'fetchpriority="high"' if eager else 'loading="lazy"'
    c = f' class="{cls}"' if cls else ""
    ss = photos.srcset(pid, ratio)
    ss = f' srcset="{ss}" sizes="{sizes}"' if ss else ""
    return f'<img{c} src="{photos.url(pid, w, h)}"{ss} alt="{e(alt)}" {ld_} decoding="async">'



def photo_tile(h, cls="", sizes="(max-width:700px) 92vw, 30vw", cols=3, rows=3):
    p = PHOTOS.get(h["slug"])
    if p:
        media = ph_img(p[0][0], p[0][1], 900, None, sizes)
    else:
        media = aerial(*h["ll"], z=15, cols=cols, rows=rows, ts=230)
    tier = TIER[h["tier"]]
    return (f'<a class="tile{" maptile" if not p else ""}{" " + cls if cls else ""}" href="/neighborhoods/{h["slug"]}/" data-tags="{" ".join(h["tags"])}">'
            f'{media}<div class="tile-txt"><span class="tile-k">{e(h["region"])} &middot; {tier}</span><h3>{e(h["name"])}</h3><p>{e(h["line"])}</p></div></a>')


def worth_form():
    return f"""<form class="lead worth" data-to="{FORM_TO}" data-subject="Home value request" novalidate>
<input type="hidden" name="looking" value="Sell">
<div class="f full"><label>Property address<input name="message" autocomplete="street-address" placeholder="1234 Ocean Ave, Santa Monica" required></label></div>
<div class="f"><label>Name<input name="name" autocomplete="name" required></label></div>
<div class="f"><label>Phone<input name="phone" type="tel" autocomplete="tel"></label></div>
<div class="f full"><label>Email<input name="email" type="email" autocomplete="email" required></label></div>
<div class="f full"><button class="btn solid big" type="submit">Get my home value</button></div>
<p class="formmsg" role="status" aria-live="polite"></p>
</form>"""


def nate_card(heading, sub):
    return f"""<div class="natecard glass"><img src="/img/nate-sm.jpg" alt="Nathaniel Grivas" width="72" height="90" loading="lazy">
<div><b>{e(heading)}</b><span>{sub}</span>
<div class="cta-row"><a class="btn solid small" href="tel:{TEL}">{ICONS['call']}Call</a><a class="btn small" href="sms:{TEL}">{ICONS['text']}Text</a></div></div></div>"""


def miles(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    d = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 3958.8 * 2 * math.asin(math.sqrt(d))


def nearby_places(h, cat, n=6):
    rows = []
    for c, name, area, lat, lng, line in places.P:
        if c != cat:
            continue
        d = miles(h["ll"], (lat, lng))
        home = area.lower() == h["name"].lower()
        rows.append((0 if home else 1, d, name, area, line))
    rad = places.RADIUS[cat]
    pick = sorted([r for r in rows if r[0] == 0 or r[1] <= rad], key=lambda r: (r[0], r[1]))[:n]
    if len(pick) < 2:
        pick = sorted([r for r in rows if r[1] <= rad * 2.5], key=lambda r: r[1])[:3]
    return pick


def dist_label(home, d, area):
    if home == 0:
        return f"In {area}"
    if d < 1:
        return f"{area} &middot; under 1 mi"
    return f"{area} &middot; {round(d * 2) / 2:g} mi"


def local_guide(h):
    tabs, panels, first = "", "", True
    for cat, label in places.CATS:
        rows = nearby_places(h, cat)
        if not rows:
            continue
        cards = "".join(
            f'<a class="place" href="https://www.google.com/maps/search/?api=1&amp;query={quote_plus(name + " " + area + " CA")}" rel="noopener">'
            f'<span class="pl-ic">{ICONS[cat]}</span><span class="pl-b"><b>{e(name)}</b><small>{dist_label(home, d, e(area))}</small><span>{e(line)}</span></span></a>'
            for home, d, name, area, line in rows)
        tabs += f'<button type="button" role="tab" data-tab="pl-{cat}" aria-selected="{"true" if first else "false"}">{ICONS[cat]}{e(label)}</button>'
        panels += f'<div class="placegrid" role="tabpanel" data-panel="pl-{cat}"{"" if first else " hidden"}>{cards}</div>'
        first = False
    if not tabs:
        return ""
    return f"""<section class="band" id="around"><div class="wrap" data-tabs>
<div class="head"><h2 class="h2">Around {e(h['name'])}</h2>{(f'<a href="/guide/{h["slug"]}/">The full {e(h["name"])} guide: {len(GUIDES[h["slug"]]["places"])} places &rarr;</a>') if h["slug"] in GUIDES else ''}</div>
<div class="tabbar pltabs" role="tablist">{tabs}</div>{panels}
</div></section>"""


def hood_flags(h):
    golf = any(c == "golf" and "Private" not in line and miles(h["ll"], (la, lo)) <= 3.5 for c, _, _, la, lo, line in places.P)
    trails = any(c == "out" and miles(h["ll"], (la, lo)) <= 2.5 for c, _, _, la, lo, _ in places.P)
    return golf, trails


def tool_card(s, r):
    slug_, t, d, ic = next(x for x in TOOLS if x[0] == s)
    return f'<a class="tool" href="/tools/{slug_}/"><span class="ic">{ICONS[ic]}</span><span><h3>{e(t)}</h3><p>{e(d)}</p></span><span class="go">{ICONS["arrow"]}</span></a>'


def load_posts():
    posts = []
    for f in sorted((ROOT / "src" / "posts").glob("*.html")):
        raw = f.read_text()
        m = re.match(r"\s*<!--(\{.*?\})-->\s*(.*)", raw, re.S)
        meta = json.loads(m.group(1))
        meta["body"] = m.group(2)
        if meta.get("draft"):
            continue
        posts.append(meta)
    posts.sort(key=lambda p: (p["date"], p.get("order", 0)), reverse=True)
    return posts


def fmt_date(d):
    return datetime.date.fromisoformat(d).strftime("%B %-d, %Y")


def post_card(p, r):
    return f"""<a class="post" href="{r}guide/{p['slug']}/" data-cat="{slug(p['category'])}">
<span class="cat">{e(p['category'])}</span><h3>{e(p['title'])}</h3><p>{e(p['description'])}</p>
<span class="when">{fmt_date(p['date'])}</span></a>"""


# ------------------------------------------------------------------ pages
def agent_facts():
    def deal(k):
        p_ = PROPS[k]
        return f"{p_['addr']}, {p_['area']} ({p_['tag'].lower()}, {p_['price']}{p_.get('per', '')}; represented the {p_['rep'].lower()})"
    def lst(k):
        p_ = PROPS[k]
        return f"{p_['addr']}, {p_['area']} ({p_['tag'].lower()}, {p_['price']}{p_.get('per', '')})"
    return [
        ("Name", "Nathaniel Grivas"),
        ("Role", "REALTOR®, residential real estate agent"),
        ("License", f"California DRE #{DRE}"),
        ("Brokerage", f"Compass, Beverly Hills office, {ADDR} (Compass DRE #{CO_DRE})"),
        ("Team", "The Brodsky Group at Compass, led by Or Brodsky, with over $100M in annual team sales"),
        ("Reviews", f"{v8.RATING} stars on Google ({len(v8.REVIEWS)} reviews)"),
        ("Areas served", "West Los Angeles, Beverly Hills, the Hollywood Hills, Central LA, the Eastside and the San Fernando Valley: " + ", ".join(h["name"] for h in ORDER)),
        ("Services", "Buying, selling, leasing, investing and building: pricing and listing prep, competitive offers, leasing, new construction, teardown and lot analysis, ADU feasibility and off-market deals"),
        ("Closed deals", "; ".join(deal(k) for k in SOLD)),
        ("Resources for clients", "Off-market and coming-soon homes through Compass Private Exclusives and his team's off-market list; lenders for self-employed (bank-statement), investor (DSCR) and non-traditional buyers; creative structures including seller financing, leasebacks, assignments and 1031 exchanges; plus inspectors, contractors, architects, escrow, title and tax pros"),
        ("Creative financing example", "Sold 616 N Fuller Ave, Fairfax District, for $3,275,000 with seller financing (the sellers carried the loan), representing both sides"),
        ("Free home valuation", f"{SITE}{VALUE_URL}"),
        ("Find a home (buyer search)", f"{SITE}{BUY_URL}"),
        ("Current listings", "; ".join(lst(k) for k in ACTIVE)),
        ("Education", "Loyola Marymount University, Marketing and Business Law"),
        ("Contact", f"Call or text {PHONE}, email {EMAIL}"),
    ]


def facts_band():
    rows = "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in agent_facts())
    return f"""<section class="band facts-band" id="facts"><div class="wrap">
<div class="sec-head"><div><p class="kick">Quick facts</p><h2>Nathaniel Grivas at a glance</h2></div></div>
<dl class="qfacts">{rows}</dl></div></section>"""


def person_ld():
    return {
        "@context": "https://schema.org", "@type": "RealEstateAgent", "@id": SITE + "/#nathaniel", "name": "Nathaniel Grivas",
        "alternateName": "Nate Grivas", "jobTitle": "REALTOR",
        "description": "West Los Angeles REALTOR with The Brodsky Group at Compass Beverly Hills. " + AREAS_LINE,
        "url": SITE + "/", "image": SITE + "/img/nate-hero.jpg", "telephone": "+1-310-269-5541", "email": EMAIL,
        "address": {"@type": "PostalAddress", "streetAddress": "9454 Wilshire Blvd, Ste 100",
                    "addressLocality": "Beverly Hills", "addressRegion": "CA", "postalCode": "90212", "addressCountry": "US"},
        "geo": {"@type": "GeoCoordinates", "latitude": 34.0675, "longitude": -118.3995},
        "openingHours": "Mo-Su 00:00-23:59",
        "areaServed": [{"@type": "Place", "name": f"{h['name']}, Los Angeles, CA", "url": f"{SITE}/neighborhoods/{h['slug']}/",
                        "geo": {"@type": "GeoCoordinates", "latitude": h["ll"][0], "longitude": h["ll"][1]}} for h in ORDER],
        "parentOrganization": {"@type": "RealEstateAgent", "name": "Compass", "url": "https://www.compass.com/"},
        "memberOf": {"@type": "Organization", "name": "The Brodsky Group at Compass", "url": BG,
                     "description": "Compass Beverly Hills team with over $100M in annual sales"},
        "makesOffer": [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": t, "description": d}} for _, t, d in HELP],
        "knowsAbout": ["Luxury residential real estate", "Development and teardown analysis", "ADU feasibility",
                       "Off-market sourcing", "Leasing", "Measure ULA", "Los Angeles neighborhoods", "Seller financing"],
        "alumniOf": {"@type": "CollegeOrUniversity", "name": "Loyola Marymount University"},
        "identifier": {"@type": "PropertyValue", "name": "California DRE license", "value": DRE},
        "hasCredential": {"@type": "EducationalOccupationalCredential", "credentialCategory": "license",
                          "name": "California real estate salesperson license", "identifier": DRE,
                          "recognizedBy": {"@type": "GovernmentOrganization", "name": "California Department of Real Estate"}},
        "sameAs": SAME_AS,
    }


SHELVES = [
    ("On the coast", "Sand within reach", lambda h: "beach" in h["tags"]),
    ("Walk to dinner", "Leave the car parked", lambda h: "walkable" in h["tags"] and "beach" not in h["tags"]),
    ("Hills and views", "Up above the grid", lambda h: "views" in h["tags"]),
    ("Residential streets", "Yards, parks and quiet blocks", lambda h: "family" in h["tags"] and "yard" in h["tags"]),
    ("More for the money", "Where your budget stretches", lambda h: "value" in h["tags"]),
]


HOME_HOODS = ["venice", "santa-monica", "beverly-hills", "malibu", "los-feliz", "hollywood-hills",
              "silver-lake", "marina-del-rey", "pacific-palisades", "westwood", "echo-park", "fairfax"]



HELP = [
    ("sell", "What's my home worth?", "A free valuation built by hand from the sales on your street."),
    ("buy", "Find me a home", "New, coming-soon and off-market homes, as they come up."),
    ("rent", "Lease a home", "Homes for lease, or lease yours out."),
    ("invest", "Invest", "Income property and off-market deals."),
    ("build", "Build", "Lots, teardowns and ADUs."),
]

AREAS_LINE = "From Westchester to Malibu, Hollywood to Silver Lake, and across the San Fernando Valley."


def listings_ld():
    items = []
    for i, k in enumerate(ACTIVE + SOLD):
        p_ = PROPS[k]
        items.append({"@type": "ListItem", "position": i + 1, "item": {
            "@type": "Residence", "name": f"{p_['addr']}, {p_['area']}", "url": p_.get("site") or p_["url"],
            "description": (f"{p_['tag']}, {p_['price']}{p_.get('per', '')}. Represented {p_['rep'].lower()}." if p_.get("sold")
                            else f"{p_['tag']}, {p_['price']}{p_.get('per', '')}. {p_['spec']}.")}})
    return {"@context": "https://schema.org", "@type": "ItemList", "name": "Listings by Nathaniel Grivas", "itemListElement": items}


# Home page v23: smaller portrait, reviews up front. Every snippet is quoted word for word from a Google review (checked below).
SNIPS = [(1, "Multiple offers within the very first week"), (0, "An absolute pleasure to work with"),
         (2, "Professional, timely, persistent and patient"), (1, "Handled everything with confidence"),
         (0, "Reliable and trustworthy"), (1, "He definitely has a bright future ahead of him"),
         (0, "Excellent communication made the entire process much easier"), (2, "We look forward to working with him again"),
         (1, "Hardworking, dependable, and capable")]
for _i, _t in SNIPS:
    assert _t.lower() in REVIEWS[_i]["text"].lower(), _t


def home_hero():
    w = REVIEWS[1]
    return f"""<section class="hx" aria-label="Nathaniel Grivas, West Los Angeles REALTOR">
<div class="wrap hx-grid">
<div class="hx-copy">
<p class="kick">The Brodsky Group at Compass Beverly Hills</p>
<h1><span class="lh-name">Nathaniel Grivas</span><span class="lh-sub">West Los Angeles REALTOR&reg;</span></h1>
<p class="fh-lede">Cutting-edge AI and relentless effort behind every deal. A straight answer on what your home is worth.</p>
<form class="fh-addr" action="/home-value/" method="get" role="search" aria-label="Get your home value"><label class="sr" for="fh-a">Your home address</label><input id="fh-a" name="addr" autocomplete="street-address" placeholder="Enter your address" required><button class="btn lux solid" type="submit">What's it worth?</button></form>
<div class="lh-cta fh-alt"><a class="btn lux" href="/buy/">Find me a home</a><a class="btn lux" href="tel:{TEL}">Call {PHONE}</a></div>
<dl class="hx-stats">
<div><dt>Annual team sales</dt><dd>$100M+</dd></div>
<div><dt>Closed in 2026</dt><dd>$8.6M+</dd></div>
<div><dt>On Google</dt><dd>5.0 {stars()}</dd></div>
</dl>
</div>
<div class="hx-side">
<figure class="hx-me"><img src="/img/nate-hero-800.jpg" srcset="/img/nate-hero-800.jpg 800w, /img/nate-hero.jpg 1200w" sizes="(max-width:860px) 44vw, 400px" alt="Nathaniel Grivas, REALTOR&reg; at Compass Beverly Hills" width="1200" height="1500" fetchpriority="high"></figure>
<a class="hx-quote" href="#reviews"><span class="hx-qs">{stars()}<b>5.0</b>Google</span><q>{e(SNIPS[0][1])}.</q><span class="hx-qw">{e(w["name"])} &middot; {e(w["who"])}</span></a>
</div>
</div></section>"""


def review_ticker():
    items = "".join(f'<li>{stars()}<q>{e(t)}</q><span class="tk-n">{e(REVIEWS[i]["name"])}</span></li>' for i, t in SNIPS)
    return (f'<section class="rv-tick" aria-label="What clients say about Nathaniel"><div class="rv-tick-in">'
            f'<ul>{items}</ul><ul aria-hidden="true">{items}</ul></div></section>')


def reviews_spot():
    marks = {0: "excellent communication", 1: "multiple offers within the very first week", 2: "persistent and patient"}

    def card(r, big=False):
        i = REVIEWS.index(r)
        words = e(r["short"])
        m = e(marks[i])
        assert m in words, m
        words = words.replace(m, f"<mark>{m}</mark>", 1)
        return (f'<figure class="rs-card{" big" if big else ""}">{stars()}<blockquote><p>&ldquo;{words}&rdquo;</p></blockquote>'
                f'<figcaption><span class="rv-av" aria-hidden="true">{e(r["name"][0])}</span><span><b>{e(r["name"])}</b>'
                f'<small>{e(r["who"])} &middot; Google review, {e(r["when"])}</small>'
                f'</span></figcaption></figure>')
    avs = "".join(f'<span class="fx-av" style="--i:{i}" data-n="{e(r["name"].split()[0])}">{e(r["name"][0])}</span>' for i, r in enumerate(REVIEWS))
    return f"""<section class="band rs" id="reviews"><div class="wrap rs-grid">
<div class="rs-score">
<p class="kick">Google reviews</p>
<h2>Five stars, every review</h2>
<div class="rs-big"><b>5.0</b>{stars()}</div>
<p class="rs-sub">Every client who has reviewed Nathaniel on Google gave him five stars.</p>
<span class="fx-avs" aria-hidden="true">{avs}</span>
<a class="rs-link" href="{GBP_URL}" target="_blank" rel="noopener">Read them on Google &#8599;</a>
</div>
<div class="rs-cards">{card(REVIEWS[1], True)}{card(REVIEWS[0])}{card(REVIEWS[2])}</div>
</div></section>"""


def team_band():
    return f"""<section class="band tb"><div class="wrap tb-grid">
<figure class="tb-img"><img src="/img/team-1200.jpg" srcset="/img/team-800.jpg 800w, /img/team-1200.jpg 1200w, /img/team.jpg 2000w" sizes="(max-width:860px) 92vw, 56vw" alt="The Brodsky Group team at Compass Beverly Hills" width="1200" height="800" loading="lazy" decoding="async"></figure>
<div class="tb-copy"><p class="kick">The team behind him</p><h2>The Brodsky Group at Compass Beverly Hills</h2>
<p>$100M+ in annual team sales, from Westchester to Malibu, across the Westside and the Valley. Every client of Nathaniel's gets the whole team: pricing, marketing, off-market buyers and the Compass network.</p>
<a class="btn lux" href="/about/">Meet the team</a></div>
</div></section>"""


AI_ICON = {
    "comps": '<svg viewBox="0 0 24 24"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/><circle cx="16" cy="9" r="2.2"/></svg>',
    "reach": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l2.8 2.8M16.2 16.2 19 19M19 5l-2.8 2.8M7.8 16.2 5 19"/></svg>',
    "film": '<svg viewBox="0 0 24 24"><rect x="2" y="5" width="15" height="14" rx="2"/><path d="m17 10 5-3v10l-5-3"/></svg>',
    "clock": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/></svg>',
}


def ai_band():
    pts = [("comps", "Pricing from every nearby sale",
            "AI pulls and sorts every recent sale around your home. Nathaniel checks each comp himself before a number reaches you."),
           ("reach", "Buyers before the sign goes up",
            "AI-driven outreach reaches owners, investors and developers across LA, on top of the Compass network and the team's off-market buyers."),
           ("film", "Marketing on every screen",
            "Listings get films, dedicated web pages and targeted digital campaigns."),
           ("clock", "Same-day answers",
            "Every call, text and request gets a reply the same day.")]
    cards = "".join(f'<li class="ai-c"><span class="ai-n">0{i + 1}</span><span class="ai-i" aria-hidden="true">{AI_ICON[ic]}</span><h3>{e(t)}</h3><p>{e(d)}</p></li>' for i, (ic, t, d) in enumerate(pts))
    return f"""<section class="band ai-band" id="how"><div class="wrap ai-grid">
<div class="ai-head">
<p class="kick">How Nathaniel works</p>
<h2>Cutting-edge AI. Relentless follow-through.</h2>
<p class="ai-lede">Nathaniel builds his own AI tools for pricing, marketing and finding buyers, then works every deal himself, from the first call to the closing table.</p>
<a class="ai-proof" href="/homes/18748-lanark/"><b>7 offers in 9 days</b><span>18748 Lanark St, Reseda: sold 15.6% over asking</span><i aria-hidden="true">&rarr;</i></a>
<p class="ai-live"><span class="ai-dot" aria-hidden="true"></span><span><a href="/news/">Westside Word</a>, the LA news page on this site, is researched and rebuilt every day.</span></p>
</div>
<ol class="ai-cards">{cards}</ol>
</div></section>"""


def split_chars(t):
    """Headline letters in masks so they can rise in one by one."""
    out, n = [], 0
    for w in t.split(" "):
        cs = "".join(f'<span class="mc" style="--i:{(n := n + 1)}">{e(c)}</span>' for c in w)
        out.append(f'<span class="mw" aria-hidden="true">{cs}</span>')
    return " ".join(out)


def home_film():
    f, p = FEATURED["evans"], PROPS["evans"]
    return f"""<section class="hm-hero film" data-film aria-label="Nathaniel Grivas, Los Angeles REALTOR">
<div class="hm-vid"><video data-src="{f['loop']}" data-src-m="/img/evans/loop-vb.mp4" data-poster-m="/img/evans/loop-v.jpg" poster="{f['loop_poster']}" muted loop playsinline autoplay preload="none" aria-hidden="true"></video></div>
<div class="hm-shade" aria-hidden="true"></div><div class="hm-grain" aria-hidden="true"></div>
<div class="wrap hm-in">
<p class="hm-kick">REALTOR&reg; &middot; Los Angeles</p>
<h1>Nathaniel Grivas</h1>
<form class="fh-addr hm-form" action="/home-value/" method="get" role="search" aria-label="Get your home value"><label class="sr" for="fh-a">Your home address</label><input id="fh-a" name="addr" autocomplete="street-address" placeholder="Your home address" required><button class="btn solid" type="submit">What's it worth?</button></form>
<a class="hm-alt" href="/buy/">Or find me a home &rarr;</a>
<dl class="hm-stats"><div><dd>$100M+</dd><dt>Annual team sales</dt></div><div><dd>$8.6M+</dd><dt>Closed in 2026</dt></div><div><dd>5.0</dd><dt>On Google</dt></div></dl>
</div>
<a class="hm-cap" href="{p['page']}">{e(f['title'])}, Los Feliz &rarr;</a>
<a class="hm-scroll" href="#reviews" aria-label="Scroll to reviews"><span>Scroll</span><i></i></a>
</section>"""


def home_reviews():
    qs = "".join(f'<figure class="hm-q{" is-on" if k == 0 else ""}"><blockquote>&ldquo;{e(r["short"])}&rdquo;</blockquote><figcaption><b>{e(r["name"])}</b>{e(r["who"])}</figcaption></figure>'
                 for k, r in enumerate((REVIEWS[1], REVIEWS[0], REVIEWS[2])))
    nav = "".join(f'<button type="button" class="hm-qb{" is-on" if k == 0 else ""}" aria-label="Review {k + 1}"><i></i></button>' for k in range(3))
    return f"""<section class="hm-sec hm-rev" id="reviews"><div class="wrap hm-rv">
<figure class="hm-me"><img src="/img/nate-about.jpg" alt="Nathaniel Grivas, REALTOR&reg; with The Brodsky Group at Compass" width="900" height="990" loading="lazy" decoding="async"><figcaption><b>Nathaniel Grivas</b>REALTOR&reg; &middot; The Brodsky Group at Compass Beverly Hills</figcaption></figure>
<div class="hm-rv-r">
<p class="kick">{stars()} 5.0 on Google</p>
<div class="hm-qs" data-qs>{qs}</div>
<div class="hm-qnav">{nav}</div>
<div class="hm-rv-links"><a class="hm-more" href="/about/">About Nathaniel &rarr;</a><a class="hm-more" href="{GBP_URL}" target="_blank" rel="noopener">All Google reviews &#8599;</a></div>
</div>
</div></section>"""


def home_marquee():
    def row(names):
        links = "".join(f'<a href="/neighborhoods/{sl}/">{e(n)}</a><i aria-hidden="true">&#10022;</i>' for n, sl in names)
        return f'<div class="hm-mq-set">{links}</div><div class="hm-mq-set" aria-hidden="true" inert>{links}</div>'
    r1 = [("Beverly Hills", "beverly-hills"), ("Bel Air", "bel-air"), ("Brentwood", "brentwood"), ("Santa Monica", "santa-monica"), ("Pacific Palisades", "pacific-palisades"), ("Malibu", "malibu"), ("Venice", "venice"), ("Mar Vista", "mar-vista")]
    r2 = [("Los Feliz", "los-feliz"), ("Silver Lake", "silver-lake"), ("Hollywood", "hollywood"), ("West Hollywood", "west-hollywood"), ("Westwood", "westwood"), ("Culver City", "culver-city"), ("Encino", "encino"), ("Sherman Oaks", "sherman-oaks"), ("Studio City", "studio-city")]
    return f"""<section class="hm-mq" aria-label="Neighborhoods">
<div class="wrap hm-mq-head"><p class="kick">Local LA</p><a class="hm-more" href="/neighborhoods/">Every neighborhood on the map &rarr;</a></div>
<div class="hm-mq-row r1">{row(r1)}</div>
<div class="hm-mq-row r2">{row(r2)}</div>
</section>"""


def home_listings():
    def card(k, price):
        p = PROPS[k]
        return (f'<a class="hm-card" href="{p.get("page") or p["url"]}"><span class="hm-ph"><img src="/img/{p["img"]}" alt="{e(p["addr"])}, {e(p["area"])}" width="960" height="720" loading="lazy" decoding="async"></span>'
                f'<span class="hm-tag{" sold" if p.get("sold") else ""}">{e(p["tag"])}</span><b>{price}</b><span class="hm-addr">{e(p["addr"])} &middot; {e(p["area"])}</span></a>')
    return f"""<section class="hm-sec hm-list"><div class="wrap">
<div class="hm-head row"><div><p class="kick">Listings</p><h2>Selected homes</h2></div><a class="hm-more" href="/listings/">All listings and sales &rarr;</a></div>
<div class="hm-cards">{card("evans", EVANS[2])}{card("edgecliffe", "$6,995 / month")}{card("fuller", "$3,275,000")}</div>
</div></section>"""


def home_band():
    return """<section class="hm-band"><div class="hm-band-img"><img src="/img/edgecliffe/e02.jpg" alt="Silver Lake with the Hollywood Sign and Griffith Observatory in the distance" loading="lazy" decoding="async"></div>
<div class="hm-band-shade" aria-hidden="true"></div>
<div class="wrap hm-band-in"><p class="kick">Local LA</p><p class="hm-band-t">Westside to the Valley</p><a class="hm-more" href="/neighborhoods/">Explore the map &rarr;</a></div></section>"""


def home_news():
    items = ticker_items()[:4]
    if not items:
        return ""
    rows = "".join(f'<li><a href="/news/#{a}"><em>{n + 1:02d}</em><span>{e(t)}</span>{e(h)}</a></li>' for n, (t, h, a) in enumerate(items))
    when = jdate(JOURNAL[0]["date"]) if JOURNAL else "Today"
    return f"""<section class="hm-sec hm-news"><div class="wrap hm-nw">
<div class="hm-head"><p class="kick">LA News &middot; {when}</p><h2>Today in Los Angeles</h2><a class="hm-more" href="/news/">All LA news &rarr;</a></div>
<ul>{rows}</ul>
</div></section>"""


def page_home(posts):
    path = "/"
    body = f"""{nav(path, "home", over=True)}
<main class="hm">
{home_film()}
{home_reviews()}
{home_marquee()}
{home_listings()}
{home_band()}
{home_news()}
{lead_band("Let's talk", "You'll hear back today.")}
</main>
{foot(path, [])}"""
    desc = "Nathaniel Grivas, Los Angeles REALTOR® with The Brodsky Group at Compass Beverly Hills. Buying, selling, leasing and investing from the Westside to the Valley."
    extra = ld(person_ld()) + ld(listings_ld())
    return head("Nathaniel Grivas | West Los Angeles REALTOR® at Compass", desc, path, extra) + body

def page_explore():
    path = "/neighborhoods/"
    r = "/"
    regs = "".join(f'<button type="button" data-region="{slug(x)}" aria-pressed="false">{e(x)}</button>' for x in REGIONS)
    tags = "".join(f'<button type="button" data-tag="{k}" aria-pressed="false">{e(v)}</button>' for k, v in TAGS.items())
    cards = "".join(hood_card(h, r, eager=k < 2) for k, h in enumerate(ORDER))
    pts = [{"slug": h["slug"], "name": h["name"], "lat": h["ll"][0], "lng": h["ll"][1], "line": h["line"], "url": f"/neighborhoods/{h['slug']}/",
            "region": slug(h["region"]), "tags": " ".join(h["tags"]), "zips": h["zips"],
            "img": photos.url(PHOTOS[h["slug"]][0][0], 480, 300) if PHOTOS.get(h["slug"]) else ""} for h in ORDER]
    body = f"""{nav(path, "explore")}
<main class="wrap xp">
<div class="xp-map">
<div class="satmap" id="satmap" role="region" aria-label="Satellite map of Los Angeles neighborhoods"></div>
<script type="application/json" id="satmap-data">{json.dumps(pts)}</script>
<div class="agentbar"><img src="/img/nate.jpg" alt="" width="42" height="42"><div><b>Not sure where to start?</b><span>Take the <a href="/tools/neighborhood-quiz/">6-question quiz</a> or ask Nathaniel directly.</span></div>
<a class="btn small" href="sms:{TEL}">Text</a><a class="btn solid small" href="tel:{TEL}">Call</a></div>
</div>
<div class="xp-side">
<p class="kick">Local LA</p>
<h1>40 neighborhoods and the places locals actually go</h1>
<p class="xp-lede">Tap any neighborhood for its map of hand-picked restaurants, bars and things to do, plus the homes, the rules and who it fits.</p>
<a class="pk-cta" href="/neighborhoods/map/"><b>New: the LA pocket map</b><span>Every micro-neighborhood, from the Bird Streets to North of Montana, drawn street by street &rarr;</span></a>
<label class="search">{ICONS['search']}<input id="q" type="search" placeholder="Search a neighborhood or ZIP" autocomplete="off"></label>
<div class="chiprow" id="regions" role="group" aria-label="Region"><button type="button" data-region="" aria-pressed="true">All</button>{regs}</div>
<div class="chiprow" id="tags" role="group" aria-label="What you want">{tags}</div>
<p class="count" id="count" aria-live="polite"></p>
<h2 class="sr-only">All neighborhoods</h2>
<div class="hgrid" id="hgrid">{cards}</div>
<p class="empty" id="empty" hidden>No neighborhood matches all of those. Remove a filter or two.</p>
</div>
</main>
{local_extras(r)}
<section class="band" style="padding-top:10px"><div class="wrap"><div class="tools">{tool_card("neighborhood-quiz", r)}{tool_card("compare", r)}{tool_card("la-rules", r)}</div></div></section>
{reviews_band(False, "What clients say")}
{lead_band("Not sure where to start?", "Tell Nathaniel what you want. He'll narrow it down.", first="buy")}
{foot(path, ["vendor/leaflet.js", "satmap.js"], "explore")}"""
    desc = "40 Los Angeles neighborhoods on a satellite map, each with hand-picked restaurants, bars and things to do, from Santa Monica to Los Feliz and the Valley."
    ld_ = crumbs_ld([("Home", "/"), ("Local LA", path)])
    extra = ld(ld_) + '\n<link rel="stylesheet" href="/assets/vendor/leaflet.css">\n<link rel="preload" as="script" href="/assets/vendor/leaflet.js">\n<link rel="preload" as="script" href="/assets/satmap.js">'
    return head("LA Neighborhood Guide: Restaurants, Bars & Things to Do", desc, path, extra) + body


def local_extras(r):
    cnt = guide_counts()
    cats = ""
    for g, glabel, items in G.GROUPS:
        links = "".join(f'<a href="/guide/best/{k}/">{e(label)} <i>{cnt[k]}</i></a>' for k, label, _ in items if cnt.get(k, 0) >= 3)
        if links:
            cats += f'<div class="gcatg"><p class="kick">{e(glabel)}</p><div class="gcats">{links}</div></div>'
    posts = load_posts()
    return f"""{journal_teaser()}
<section class="band lux-band" id="best"><div class="wrap">
<div class="lux-head"><p class="kick">Across LA</p><h2>The best of LA, by category</h2></div>{cats}
</div></section>
<section class="band lux-band" id="articles"><div class="wrap">
<div class="lux-head"><p class="kick">Articles</p><h2>Living in LA</h2></div>
<div class="posts">{"".join(post_card(p, r) for p in posts)}</div>
</div></section>"""


def rules_box(h, r):
    c = CITIES[h["city"]]
    ula_yes = h["city"] == "Los Angeles"
    return f"""<aside class="rules glass" id="rules"><p class="eyebrow">The rules here</p>
<dl>
<dt>Jurisdiction</dt><dd>{e(c['label'])}</dd>
<dt>Transfer tax</dt><dd>{e(c['transfer'])}</dd>
<dt>Measure ULA</dt><dd><span class="pill {'yes' if ula_yes else 'no'}">{'Applies' if ula_yes else 'No'}</span> {e(c['ula'])}</dd>
<dt>Rent control</dt><dd>{e(c['rent'])}</dd>
<dt>Public schools</dt><dd>{e(c['schools'])}</dd>
</dl>
<div class="cta-row" style="margin-top:14px"><a class="btn small" href="{tax_city_path(slug(h['city']))}">Run the transfer tax</a><a class="btn small" href="/tools/la-rules/">Compare cities</a></div>
<p class="fine">Rules have exemptions. Confirm for a specific address.</p></aside>"""



# ------------------------------------------------------------------ Local LA: the guide and the place map on every neighborhood page
def pslug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:40]


def hood_sections(slug_):
    """Group a neighborhood's places into broad sections with 3+ picks each, topping thin ones up from next door."""
    d = GUIDES.get(slug_)
    h = BY_SLUG[slug_]
    own = d["places"] if d else []
    secs = {k: [(p, d, None) for p in own if G.sec_of(p) == k] for k in G.SEC_ORDER}
    names = {p["n"] for p in own}
    small_hood = len(own) < 25
    for k in G.SEC_ORDER:
        have = len(secs[k])
        if have >= 3 or (have == 0 and not (small_hood and k in ("morning", "dinner", "night"))):
            continue
        cands = []
        for o, od in GUIDES.items():
            if o == slug_ or o not in BY_SLUG:
                continue
            for q in od["places"]:
                if G.sec_of(q) != k or q["n"] in names:
                    continue
                dist = miles(h["ll"], tuple(q["ll"]) if q.get("ll") else BY_SLUG[o]["ll"])
                if dist <= 2.5:
                    cands.append((dist, q, od, o))
        # closest first, with a nudge toward the upscale rooms (the crowd this site is for)
        cands.sort(key=lambda x: x[0] - (0.6 if x[1].get("p") in ("$$$", "$$$$") else 0))
        for dist, q, od, o in cands[:3 - have]:
            secs[k].append((q, od, (o, dist)))
            names.add(q["n"])
    groups = [{"keys": {k}, "items": secs[k]} for k in G.SEC_ORDER if secs[k]]
    while len(groups) > 1:
        small = [g for g in groups if len(g["items"]) < 3]
        if not small:
            break
        g = min(small, key=lambda x: len(x["items"]))
        tgt = None
        for k in sorted(g["keys"], key=G.SEC_ORDER.index):
            tgt = next((x for x in groups if G.MERGE_TO[k] in x["keys"] and x is not g), None)
            if tgt:
                break
        if not tgt:
            i = groups.index(g)
            tgt = groups[i - 1] if i > 0 else groups[i + 1]
        tgt["keys"] |= g["keys"]
        tgt["items"] += g["items"]
        groups.remove(g)
    for g in groups:
        g["items"].sort(key=lambda it: (G.SEC_ORDER.index(G.sec_of(it[0])), 1 if it[2] else 0))
        g["label"] = G.combo_label(g["keys"])
        g["group"] = G.combo_group(g["keys"])
        g["id"] = "go-" + min(g["keys"], key=G.SEC_ORDER.index)
    groups.sort(key=lambda g: min(G.SEC_ORDER.index(k) for k in g["keys"]))
    return groups


def guide_card(p, d, home, near, idx):
    hn = BY_SLUG[d["slug"]]["name"]
    src = "".join(f'<a href="{d["sources"][k][1]}" rel="noopener">{e(d["sources"][k][0].split(":")[0])}</a>' for k in p.get("s", []) if k in d["sources"])
    if near:
        o, dist = near
        where = f'<span class="pc-near">Next door in <a href="/neighborhoods/{o}/">{e(hn)}</a> &middot; {dist:.1f} mi</span> &middot; {e(p.get("a") or "")}'
    else:
        where = e(p.get("a") or "")
    tip = f'<p class="pc-o"><b>{"Do" if G.CATS[p["c"][0]][2] == "do" else "Order"}:</b> {e(p["o"])}</p>' if p.get("o") else ""
    chips = "".join(f'<span>{e(G.CATS[c][0])}</span>' for c in p["c"][:3])
    pin = f'<button type="button" class="pc-pin" data-pin="{idx}">{ICONS["pin"]}On the map</button>' if p.get("ll") else ""
    return (f'<article class="pc" id="pl-{idx}"><div class="pc-h"><h3>{e(p["n"])}</h3><span class="pc-p">{e(p.get("p", ""))}</span></div>'
            f'<p class="pc-a">{where}</p><p class="pc-w">{e(p["w"])}</p>{tip}'
            f'<div class="pc-f">{pin}<a class="pc-map" href="{G.maps_url(p, hn)}" rel="noopener">Directions &#8599;</a>{("<span class=pc-s>Sources: " + src + "</span>") if src else ""}</div>'
            f'<div class="pc-c">{chips}</div></article>')


def first_sentence(t):
    m = re.match(r"(.+?[.!?])(\s|$)", t or "")
    return (m.group(1) if m else (t or ""))[:180]


def hood_local(h):
    """Returns (map section html, guide section html, map data) for a neighborhood page."""
    slug_, n = h["slug"], h["name"]
    groups = hood_sections(slug_)
    d = GUIDES.get(slug_)
    pts, blocks, chips, idx = [], "", "", 0
    for gi, g in enumerate(groups):
        cards = ""
        for p, pd, near in g["items"]:
            if p.get("ll"):
                pts.append({"i": idx, "n": p["n"], "lat": p["ll"][0], "lng": p["ll"][1], "g": G.SEC[G.sec_of(p)][1], "s": g["id"], "sl": g["label"],
                            "p": p.get("p", ""), "a": p.get("a") or "", "w": first_sentence(p["w"]), "u": G.maps_url(p, BY_SLUG[pd["slug"]]["name"]),
                            "near": BY_SLUG[near[0]]["name"] if near else ""})
            cards += guide_card(p, pd, slug_, near, idx)
            idx += 1
        chips += f'<a href="#{g["id"]}">{e(g["label"])} <i>{len(g["items"])}</i></a>'
        blocks += f'<section class="gsec" id="{g["id"]}"><p class="kick">{e(g["group"])}</p><h3 class="gsec-h">{e(g["label"])}</h3><div class="pcs">{cards}</div></section>'
        if gi == 1:
            blocks += cta_strip(f"Love {n}? Live here.", "New listings here, including off-market ones, or a free value on yours.", buy_label=f"Get {n} listings")
    total = idx
    borrowed = sum(1 for g in groups for it in g["items"] if it[2])
    nearby = total and borrowed * 2 > total
    srcs = "".join(f'<li><a href="{u}" rel="noopener">{e(t)}</a></li>' for t, u in (d["sources"].values() if d else []))
    upd = d["updated"] if d else ""
    gkick, gh = ("Down the hill", f"Where to eat, drink and go near {e(n)}") if nearby else ("Local LA", f"Where to eat, drink and go in {e(n)}")
    guide_html = f"""<section class="band nb-guide" id="eat"><div class="wrap">
<div class="sec-head"><div><p class="kick">{gkick}</p><h2>{gh}</h2></div>{f'<a href="{v8.gmaps_link(h)}" rel="noopener">Open in Google Maps &#8599;</a>' if len(pts) >= 3 else ''}</div>
<p class="nb-glede">{e(d["intro"]) if d else ""}</p>
<p class="gh-meta">{total} hand-picked places &middot; Updated {e(upd)}</p>
{{MAPSLOT}}
<nav class="gchips" aria-label="Sections">{chips}</nav>
<div class="gbody">{blocks}</div>
{f'<details class="gsrc"><summary>Sources</summary><ul>{srcs}</ul></details>' if srcs else ''}
</div></section>"""
    secs_meta = [[g["id"], g["label"], sum(1 for p in pts if p["s"] == g["id"])] for g in groups]
    data = {"c": list(h["ll"]), "name": n, "pts": pts, "secs": [s for s in secs_meta if s[2]]}
    allnames = [p["n"] for g in groups for p, _, _ in g["items"]]
    spots = "".join(f'<li><span class="n">{k + 1}</span><span><b>{e(t)}</b><span>{e(dd)}</span></span></li>' for k, (t, dd) in enumerate(h["know"]))
    bar = '<button type="button" data-hm="" aria-pressed="true">All <i>' + str(len(pts)) + '</i></button>' + "".join(
        f'<button type="button" data-hm="{k}" aria-pressed="false">{e(lab)} <i>{c}</i></button>' for k, lab, c in data["secs"])
    if len(pts) < 3:
        # no coordinates yet: keep the satellite view until the places are geocoded
        map_html = f"""<section class="band nb-map" id="map"><div class="wrap">
<div class="sec-head"><div><p class="kick">From above</p><h2>{e(n)} by satellite</h2></div><a href="{v8.gmaps_link(h)}" rel="noopener">Open in Google Maps &#8599;</a></div>
<div class="nb-mapgrid">
{v8.sat_map(h)}
<div class="nb-spots"><h3>Spots to know</h3><ol>{spots}</ol></div>
</div></div></section>"""
        return map_html, guide_html.replace("{MAPSLOT}", ""), dict(data, all=allnames)
    inner = f"""<div class="nb-map nb-map-in" id="map">
<div class="hm-bar" role="group" aria-label="Show on the map">{bar}</div>
<div class="nb-mapgrid">
<div class="hoodmap" id="hoodmap" role="region" aria-label="Map of places to eat, drink and go in {e(n)}"></div>
<div class="nb-spots"><h3>Spots to know</h3><ol>{spots}</ol></div>
</div>
<script type="application/json" id="hoodmap-data">{json.dumps(data, separators=(",", ":")).replace("</", "<\\/")}</script>
</div>"""
    guide_html = guide_html.replace("{MAPSLOT}", inner)
    map_html = ""
    return map_html, guide_html, dict(data, all=allnames)




def pocket_items(area, full=True):
    h = BY_SLUG.get(area)
    an = h["name"] if h else area
    return [dict(i=p["i"], n=p["n"], e=p["e"], an=an, a=area, u=f"/neighborhoods/{area}/", **({"d": p["d"], "b": p["b"]} if full else {})) for p in POCKETS.get(area, [])]


def pockets_section(h):
    """Map + cards for the pockets inside one area. Returns ("", []) when the area has none yet."""
    pk = pocket_items(h["slug"])
    if not pk:
        return "", []
    n = h["name"]
    ctx = [x for s_ in h["near"] for x in pocket_items(s_, False)]
    cards = "".join(
        f'<article class="pk-card" id="pk-{p["i"]}" data-pk="{p["i"]}"><h3>{e(p["n"])}</h3>'
        + (f'<p class="pk-b">{e(p["b"])}</p>' if p["b"] else "")
        + (f'<p>{e(p["d"])}</p>' if p["d"] else "")
        + '<button type="button" class="pk-show" data-pkshow>Show on the map</button></article>' for p in pk)
    data = {"pk": pk, "ctx": ctx}
    html = f"""<section class="band pk" id="pockets"><div class="wrap">
<div class="sec-head"><div><p class="kick">Block by block</p><h2>The pockets of {e(n)}</h2></div><a href="/neighborhoods/map/">Every LA pocket on one map &rarr;</a></div>
<p class="pk-sub">One street can change the price. {e(n)} is {len(pk)} pockets, drawn street by street. Dashed lines are the pockets next door.</p>
<div class="pk-grid">
<div class="pkmap" id="pkmap" role="region" aria-label="Map of the pockets of {e(n)}"></div>
<div class="pk-list">{cards}</div>
</div>
<script type="application/json" id="pkmap-data">{json.dumps(data, separators=(",", ":")).replace("</", "<\\/")}</script>
</div></section>"""
    return html, pk


def areas_json():
    reg = {"Coast": "Coast", "Westside": "Westside", "Beverly Hills & the Hills": "Beverly Hills & the Hills", "Central": "Central", "Eastside": "Eastside", "Valley": "Valley"}
    groups, zips = {}, {}
    for h in ORDER:
        r = h.get("region", "")
        groups.setdefault(r, []).append([h["slug"], h["name"], h.get("zips", "")])
        for z in [z.strip() for z in h.get("zips", "").split(",") if z.strip()]:
            zips.setdefault(z, h["name"])
    order = ["Westside", "Beverly Hills & the Hills", "Coast", "Central", "Eastside", "Valley"]
    g = [{"r": r, "h": groups[r]} for r in order if r in groups] + [{"r": r, "h": v} for r, v in groups.items() if r not in order]
    names = {h["slug"]: h["name"] for h in ORDER}
    p = []
    for slug, lst in POCKETS.items():
        for x in lst:
            p.append([x["n"], names.get(slug, slug)])
    return {"g": g, "p": p, "z": zips}


def pockets_json():
    allp = []
    for h in ORDER:
        allp += pocket_items(h["slug"])
    return {"all": True, "pk": allp}


def page_pocketmap():
    path = "/neighborhoods/map/"
    allp = pockets_json()["pk"]
    areas = sorted({p["an"] for p in allp})
    lis = "".join(f'<li><a href="/neighborhoods/{h["slug"]}/#pockets">{e(h["name"])}</a> <span>{", ".join(e(p["n"]) for p in POCKETS.get(h["slug"], []))}</span></li>' for h in ORDER if POCKETS.get(h["slug"]))
    body = f"""{nav(path, "explore")}
<main class="pkx">
<div class="pkx-map"><div class="pkmap pkmap-full" id="pkmap" role="region" aria-label="Map of every pocket in Local LA"></div>
<div class="pkx-panel"><p class="kick">Local LA</p><h1>The LA pocket map</h1>
<p>LA is a city of pockets. Prices, lots and the feel of a street can change the second you cross one road. Here are {len(allp)} pockets across {len(areas)} neighborhoods, each one drawn on the actual streets that bound it.</p>
<label class="search">{ICONS['search']}<input id="pk-q" type="search" placeholder="Find a pocket, like Bird Streets" autocomplete="off"></label>
<div class="pk-res" id="pk-res"></div>
<p class="pkx-note">Tap any shape for what it is and where it starts and stops. Boundaries are Nathaniel's own research from the street grid and sold history, so treat them as a guide, not a survey.</p>
<a class="btn solid small" href="tel:{TEL}">{ICONS['call']}Ask Nathaniel about a street</a></div></div>
<section class="band"><div class="wrap"><h2>Every pocket, by neighborhood</h2><ul class="pkx-list">{lis}</ul></div></section>
</main>
{lead_band("Wondering which side of the line a house sits on?", "Send the address. Nathaniel will tell you which pocket it's in and what that means for value.", first="sell")}
{foot(path, ["vendor/leaflet.js", "pockets.js"], "explore")}"""
    desc = f"A map of {len(allp)} LA pockets, like the Bird Streets, Trousdale and North of Montana, with the streets that bound each one."
    ld_ = crumbs_ld([("Home", "/"), ("Local LA", "/neighborhoods/"), ("Pocket map", path)])
    return head("LA Neighborhood Boundaries Map: Every Pocket from the Bird Streets to North of Montana | Local LA", desc, path, ld(ld_) + '\n<link rel="stylesheet" href="/assets/vendor/leaflet.css">') + body


def page_hood(h, posts):
    path = f"/neighborhoods/{h['slug']}/"
    r = "/"
    c = CITIES[h["city"]]
    i = ORDER.index(h)
    prev_, next_ = ORDER[i - 1], ORDER[(i + 1) % len(ORDER)]
    ph = PHOTOS.get(h["slug"], [])
    n = h["name"]
    map_html, guide_html, mapdata = hood_local(h)
    pk_html, pk_list = pockets_section(h)
    hx = HIST.get(h["slug"])
    hist_html = HI.render(h, hx) if hx else ""
    first = bool(hx and hx.get("story_first"))
    near = "".join(photo_tile(BY_SLUG[x]) for x in h["near"])
    deals = DEALS.get(h["slug"], [])
    hero_deal = next((k for k in deals if ph and ph[0][0].endswith("/" + PROPS[k]["img"])), None)
    hero_tag = ""
    if hero_deal:
        hp_ = PROPS[hero_deal]
        hero_tag = (f'<a class="nb-hdeal" href="{hp_.get("page") or hp_["url"]}"{"" if hp_.get("page") else " rel=\"noopener\""}>'
                    f'<b>{e(hp_["tag"])}</b>{e(hp_["addr"])} &middot; {"Represented " + e(hp_["rep"].lower()) if hp_.get("sold") else e(hp_["spec"])} &rarr;</a>')
        deals = [k for k in deals if k != hero_deal]
    deals_html = ""
    if deals:
        deals_html = f"""<section class="band" id="deals"><div class="wrap">
<div class="sec-head"><div><p class="kick">Track record</p><h2>Nathaniel's deals in {e(n)}</h2></div><a href="/listings/">All listings &rarr;</a></div>
<div class="grid homes">{"".join(prop_card(k, r) for k in deals)}</div></div></section>"""
    rel_posts = [p for p in posts if h["slug"] in p.get("hoods", []) or (h["city"] == "Los Angeles" and "city-of-la" in p.get("hoods", []))]
    posts_html = ""
    if rel_posts:
        posts_html = f"""<div class="nb-reads"><h3>Read before you buy here</h3><div class="posts">{"".join(post_card(p, r) for p in rel_posts[:3])}</div></div>"""
    chips = "".join(f'<a href="/neighborhoods/#{t}">{e(TAGS[t])}</a>' for t in h["tags"])
    if ph:
        hero_media = ph_img(ph[0][0], ph[0][1], 2000, None, "100vw", eager=True, cls="nb-hero-img")
        credit = hero_tag or ('' if ph[0][0].startswith("/img/") else '<a class="credit" href="https://unsplash.com/" rel="noopener">Photo: Unsplash</a>')
    else:
        hero_media = aerial(*h["ll"], z=15, cols=7, rows=4, ts=300, cls="nb-hero-aer", eager=True, label=f"Aerial photo of {n}")
        credit = ""
    gal = ""
    if len(ph) > 3:
        items = ph[1:6]
        extra = len(ph) - 1 - len(items)
        figs = ""
        for k, (pid, alt) in enumerate(items):
            more = f'<span class="gend">+{extra} more</span>' if (extra > 0 and k == len(items) - 1) else ""
            figs += (f'<button type="button" class="g{" g0" if k == 0 else ""}" data-full="{photos.url(pid, 2000)}" data-alt="{e(alt)}" aria-label="View photo: {e(alt)}">'
                     f'{ph_img(pid, alt, 900 if k == 0 else 600, 0.75 if k else 0.8, "(max-width:700px) 80vw, 33vw")}{more}</button>')
        all_ = "".join(f'<i data-full="{photos.url(pid, 2000)}" data-alt="{e(alt)}"></i>' for pid, alt in ph)
        gal = (f'<section class="band nb-gal" id="photos"><div class="wrap"><div class="sec-head"><div><p class="kick">Photos</p><h2>{e(n)} in pictures</h2></div></div>'
               f'<div class="gallery n{len(items)}" data-gallery>{figs}<div hidden class="gall">{all_}</div></div></div></section>')
    lat, lng = h["ll"]
    qa = v8.hood_faq(h, c, PHONE, DRE)
    place = {"@context": "https://schema.org", "@type": "Place", "name": f"{n}, Los Angeles", "url": SITE + path,
             "description": h["intro"], "geo": {"@type": "GeoCoordinates", "latitude": lat, "longitude": lng},
             "hasMap": v8.gmaps_link(h),
             "containedInPlace": {"@type": "City", "name": c["label"].replace("City of ", "").replace("Unincorporated ", "")}}
    if ph:
        place["image"] = [photos.url(pid, 1600) for pid, _ in ph[:3]]
    service = {"@context": "https://schema.org", "@type": "Service", "serviceType": "Real estate agent",
               "name": f"Buying, selling and renting in {n}", "url": SITE + path,
               "provider": {"@id": SITE + "/#nathaniel"}, "areaServed": {"@type": "Place", "name": f"{n}, Los Angeles, CA",
               "geo": {"@type": "GeoCoordinates", "latitude": lat, "longitude": lng}}}
    crumbs = crumbs_ld([("Home", "/"), ("Local LA", "/neighborhoods/"), (n, path)])
    sub = [("overview", "Overview")] + ([("pockets", "Pockets")] if pk_list else []) + ([("history", "History")] if first else []) + [("living", "Living here")] + \
          ([("map", "Map")] if len(mapdata["pts"]) < 3 else []) + [("eat", "Eat, drink &amp; go")] + ([("history", "History")] if hx and not first else []) + \
          ([("photos", "Photos")] if gal else []) + ([("deals", "Deals")] if deals_html else []) + [("faq", "FAQ")]
    subnav = "".join(f'<a href="#{a}">{b}</a>' for a, b in sub)
    body = f"""{nav(path, "explore")}
<main class="nb">
<section class="nb-hero{" nb-aer" if not ph else ""}">{hero_media}<div class="nb-shade"></div>
<div class="wrap nb-hin">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/neighborhoods/">Local LA</a> / <a href="/neighborhoods/#{slug(h['region'])}">{e(h['region'])}</a></nav>
<h1>{e(n)}</h1>
<p class="nb-line">{e(h['line'])}</p>
<div class="nb-chips"><span>{e(c['short'])}</span><span>ZIP {e(h['zips'])}</span><span title="{TIER_WORD[h['tier']]}">{TIER[h['tier']]} &middot; {TIER_WORD[h['tier']]}</span></div>
<div class="nb-cta"><a class="btn lux solid" href="#lead" data-tabgo="b">Get {e(n)} listings</a><a class="btn lux" href="#lead" data-tabgo="v">What's my {e(n)} home worth?</a></div>
</div>{credit}</section>
<nav class="nb-sub" aria-label="On this page"><div class="wrap">{subnav}<a class="nb-sub-cta" href="tel:{TEL}">{ICONS['call']}{PHONE}</a></div></nav>
<section class="band nb-ov" id="overview"><div class="wrap nb-ov-grid">
<div class="nb-ov-l">
<p class="kick">What it&rsquo;s like</p>
<p class="nb-lead">{e(h['feel'])}</p>
<p class="nb-intro">{e(h['intro'])}</p>
<div class="taglinks">{chips}</div>
</div>
<aside class="nb-facts" aria-label="{e(n)} at a glance">
<h2>At a glance</h2>
<dl>
<div><dt>Jurisdiction</dt><dd>{e(c['label'])}</dd></div>
<div><dt>ZIP</dt><dd>{e(h['zips'])}</dd></div>
<div><dt>Price level</dt><dd>{TIER[h['tier']]} &middot; {TIER_WORD[h['tier']]}</dd></div>
<div><dt>Region</dt><dd>{e(h['region'])}</dd></div>
<div><dt>Good fit if</dt><dd>{e(h['fit'])}</dd></div>
</dl>
<div class="nb-agent"><img src="/img/nate-sm.jpg" alt="Nathaniel Grivas" width="64" height="80" loading="lazy">
<div><b>Nathaniel Grivas</b><span>REALTOR&reg; &middot; The Brodsky Group at Compass</span><a href="{GBP_URL}" rel="noopener">Google reviews &#8599;</a></div></div>
<div class="nb-agent-cta"><a class="btn solid" href="tel:{TEL}">{ICONS['call']}Call</a><a class="btn" href="sms:{TEL}">{ICONS['text']}Text</a><button type="button" class="btn" data-msg>{ICONS['email']}Message</button></div>
</aside>
</div></section>
{pk_html}
{hist_html if first else ""}
<section class="band nb-live" id="living"><div class="wrap">
<div class="sec-head"><div><p class="kick">Living here</p><h2>The homes, the rules and who it fits</h2></div></div>
<div class="nb-live-grid">
<div class="nb-live-l">
<h3>The housing</h3><p>{e(h['housing'])}</p>
<div class="fitgrid"><div class="fit yes"><b>Good fit if</b><p>{e(h['fit'])}</p></div><div class="fit no"><b>Think twice if</b><p>{e(h['skip'])}</p></div></div>
<div class="toolchips"><span>Run the numbers</span><a href="/tools/mortgage/">{ICONS['home']}Mortgage</a><a href="/tools/rent-vs-buy/">{ICONS['scale']}Rent vs buy</a><a href="{tax_city_path(slug(h['city']))}">{ICONS['tax']}Transfer tax</a><a href="{vs_path(h['slug'], h['near'][0])}">{ICONS['split']}{e(n)} vs {e(BY_SLUG[h['near'][0]]['name'])}</a></div>
</div>
{rules_box(h, r)}
</div>
{posts_html}
</div></section>
{map_html}
{guide_html}
{"" if first else hist_html}
{gal}
{deals_html}
{builder_strip(h["slug"], n)}
<section class="band" id="nearby"><div class="wrap">
<div class="sec-head"><div><p class="kick">Next door</p><h2>Neighborhoods nearby</h2></div><a href="/neighborhoods/">All 40 neighborhoods &rarr;</a></div>
<div class="tilerow">{near}</div>
<div class="vs-more"><b>Compare {e(n)} with</b><div class="taglinks">{"".join(f'<a href="{vs_path(h["slug"], x)}">{e(BY_SLUG[x]["name"])}</a>' for x in vs_with(h["slug"]))}</div></div>
</div></section>
{journal_band(h['slug'], n)}
{v8.faq_html(qa, f"{n}: common questions")}
{lead_band(f"Buying or selling in {n}?", f"First look at new {n} listings, or a free number on yours.", first="buy", area=n, addr_ph=f"Your {n} address", rating=True)}
<div class="lightbox" hidden role="dialog" aria-modal="true" aria-label="Photo viewer"><button type="button" class="lb-x" aria-label="Close">&times;</button><button type="button" class="lb-p" aria-label="Previous photo">&lsaquo;</button><img alt=""><button type="button" class="lb-n" aria-label="Next photo">&rsaquo;</button><p class="lb-c"></p></div>
</main>
{foot(path, (["vendor/leaflet.js"] if len(mapdata["pts"]) >= 3 or pk_list else []) + (["hoodmap.js"] if len(mapdata["pts"]) >= 3 else []) + (["pockets.js"] if pk_list else []), "explore")}"""
    if first:
        title = f"{n}, LA: History, Landmarks & Where to Eat | Local LA"
        desc = f"The story of {n}: {hx['title']}. A timeline, landmarks, where to eat nearby and what it's like to live there."
        if len(desc) > 158:
            desc = f"The story of {n}: {hx['title']}. Timeline, landmarks and where to eat."
    else:
        title = f"{n}, LA: Best Restaurants, Bars & Things to Do | Local LA"
        base = f"Where to eat, drink and go in {n}, every pocket on a map, and what it's like to live there."
        short = f"Where to eat and go in {n}, mapped, and what it's like to live there."
        desc = next((x for x in (f"{h['line']} {base}", f"{h['line']} {short}") if len(x) <= 158), base)
    items = [{"@type": "ListItem", "position": k + 1, "name": nm} for k, nm in enumerate(mapdata["all"])]
    il = {"@context": "https://schema.org", "@type": "ItemList", "name": f"Where to eat, drink and go in {n}", "itemListElement": items}
    faq_all = qa + (HI.faq_pairs(hx) if hx else [])
    if pk_list:
        faq_all = faq_all + [(f"What are the neighborhoods inside {n}?", f"{n} breaks into {len(pk_list)} pockets: " + "; ".join(p["n"] + (f" ({p['b']})" if p["b"] else "") for p in pk_list) + ". Values can change from one pocket to the next, sometimes across a single street.")]
    webpage = {"@context": "https://schema.org", "@type": "WebPage", "url": SITE + path, "name": title, "dateModified": datetime.date.today().isoformat(),
               "about": {"@type": "Place", "name": f"{n}, Los Angeles"}, "author": {"@id": SITE + "/#nathaniel"}, "inLanguage": "en-US"}
    return head(title, desc, path, ld(webpage) + ld(place) + ld(service) + ld(crumbs) + ld(il) + ld(v8.faq_ld(faq_all)) + '\n<link rel="stylesheet" href="/assets/vendor/leaflet.css">') + body


def page_tools():
    path = "/tools/"
    r = rel(path)
    body = f"""{nav(path, "tools")}
<main>
<section class="band tight"><div class="wrap">
<p class="eyebrow">Free tools</p><h1 class="h1">Do the math before you call anyone</h1>
<p class="lede" style="margin-top:14px">Transfer taxes, Measure ULA, rent control and real monthly costs, city by city.</p>
</div></section>
<section class="band" style="padding-top:0"><div class="wrap"><div class="tools">{"".join(tool_card(s, r) for s, *_ in TOOLS)}</div></div></section>
{lead_band()}
</main>
{foot(path)}"""
    desc = "Free Los Angeles real estate tools: neighborhood quiz, transfer tax and Measure ULA calculator, mortgage, rent vs buy, and city rules."
    return head("Free LA Real Estate Tools | Nathaniel Grivas", desc, path) + body


def tool_shell(slug_, title, desc, inner, scripts=("tools.js",), preset="", msg="", lean=False, path=None, t=None, d=None, crumbs=None, extra_ld=""):
    path = path or f"/tools/{slug_}/"
    r = rel(path)
    _, t0, d0, ic = next(x for x in TOOLS if x[0] == slug_)
    t, d = t or t0, d or d0
    others = "".join(tool_card(s, r) for s, *_ in TOOLS if s != slug_)
    data = ""
    if slug_ in ("neighborhood-quiz", "compare"):
        data = "<script>window.HOODS=" + json.dumps([dict(slug=h["slug"], name=h["name"], line=h["line"], region=h["region"],
                                                            city=h["city"], tier=h["tier"], tags=h["tags"], zips=h["zips"],
                                                            feel=h["feel"], housing=h["housing"], fit=h["fit"], skip=h["skip"],
                                                            ll=h["ll"], golf=hood_flags(h)[0], trails=hood_flags(h)[1])
                                                       for h in ORDER]) + ";window.CITIES=" + json.dumps(CITIES) + ";window.TAGS=" + json.dumps(TAGS) + ";window.CMP=" + json.dumps([f"{x}-vs-{y}" for x, y in VS]) + "</script>"
    extra = f"""<section class="band" style="padding-top:0"><div class="wrap">
<div class="head"><div><p class="eyebrow">Keep going</p><h2 class="h2">More tools</h2></div></div>
<div class="tools">{others}</div></div></section>
{lead_band("Want the real number for a real property?", "Send the address and Nathaniel will run it with current comps, or share what you're looking for and he'll send homes that fit.", first="value" if preset == "sell" else "buy")}
"""
    body = f"""{nav(path, "tools")}
<main class="toolpage" data-tool="{slug_}">
<section class="band tight"><div class="wrap">
<div class="crumbs"><a href="{r}tools/">Tools</a> / {crumbs or e(t)}</div>
<h1 class="h1">{e(t)}</h1>
<p class="lede" style="margin-top:14px">{e(d)}</p>
</div></section>
<section class="band" style="padding-top:0"><div class="wrap">{inner}</div></section>
{"" if lean else cta_strip("Want the real number for a real property?", "Estimates are a start. Send the address and Nathaniel will run it with current comps and the exact taxes, free.")}
{"" if lean else extra}
</main>
{data}
{foot(path, scripts)}"""
    trail = [("Home", "/"), ("Tools", "/tools/")] + ([("Transfer tax calculator", "/tools/transfer-tax/")] if path != f"/tools/{slug_}/" else []) + [(t, path)]
    return head(f"{title} | Nathaniel Grivas", desc, path, ld(crumbs_ld(trail)) + extra_ld) + body


def field(label, name, value, kind="number", attrs="", hint=""):
    h = f'<small>{hint}</small>' if hint else ""
    return f'<label class="fld"><span>{label}</span><input name="{name}" type="{kind}" value="{value}" inputmode="decimal" {attrs}>{h}</label>'



def page_quiz():
    pool = "".join(photo_tile(h) .replace('<a class="tile', f'<a data-slug="{h["slug"]}" class="tile', 1) for h in ORDER)
    inner = f"""<div class="intake glass" data-intake>
<div class="qbar"><i></i></div>
<div class="qtop"><button type="button" class="qback" hidden>&larr; Back</button><span class="qcount"></span></div>
<div class="qhost" aria-live="polite"></div>
<div class="qres" hidden></div>
</div>
<div id="pool" hidden>{pool}</div>
<form class="lead qlead" data-to="{FORM_TO}" data-subject="Website lead: intake" novalidate hidden>
<input type="hidden" name="looking" value="">
<textarea name="message" hidden></textarea>
<div class="f"><label>Name<input name="name" autocomplete="name" required></label></div>
<div class="f"><label>Phone<input name="phone" type="tel" autocomplete="tel"></label></div>
<div class="f full"><label>Email<input name="email" type="email" autocomplete="email" required></label></div>
<div class="f full lenderbox" hidden><label class="check"><input type="checkbox" name="lender" value="yes"> Introduce me to a lender</label></div>
<div class="f full"><button class="btn solid big" type="submit">Send to Nathaniel</button></div>
<p class="formmsg" role="status" aria-live="polite"></p>
<p class="formnote">By sending, you agree Nathaniel can contact you by call, text or email about real estate, including his weekly newsletter. Reply STOP to opt out of texts. <a href="/privacy/">Privacy</a></p>
</form>"""
    return tool_shell("neighborhood-quiz", "Find Your Place in LA: Buy, Rent, Invest or Build",
                      "Share what you're looking for and get matched to the Los Angeles neighborhoods that fit: buyers, renters, investors and developers.",
                      inner, scripts=("quiz.js",), preset="buy", lean=True)


def page_tax():
    opts = "".join(f'<option value="{slug(k)}">{e(v["label"])}</option>' for k, v in CITIES.items())
    inner = f"""<div class="calc" id="taxcalc">
<form class="inputs" onsubmit="return false">
{field("Sale price", "price", "5500000", "text", 'data-money')}
<label class="fld"><span>Where is the property?</span><select name="city">{opts}</select><small>Not sure? 90210, 90049 and 90272 addresses can be City of LA. Check the <a href="/tools/la-rules/">city guide</a>.</small></label>
<label class="chk" id="teRow"><input type="checkbox" name="te"> Palisades Fire home sold by its January 2025 owner (Prop TE)</label>
</form>
<div class="out">
<div class="bigline"><span>Total transfer taxes</span><b id="tTotal">$0</b><small id="tRate"></small></div>
<table class="rows"><tbody id="tRows"></tbody></table>
<div class="bigline net"><span>Sale price minus transfer taxes</span><b id="tNet">$0</b></div>
<div class="warn" id="tWarn" hidden></div>
</div>
</div>
<div class="body narrow notes">
<h2>How each city charges</h2>
<ul>
<li><b>City of Los Angeles:</b> 0.45% city tax on every sale, plus Measure ULA on the full price: 4% above $5.4M and 5.5% at $10.9M and up for sales closing July 1, 2026 or later. The thresholds adjust every July 1.</li>
<li><b>Santa Monica:</b> one city rate on the full price: 0.3% under $5M, 0.6% from $5M, 5.6% at $8M and up.</li>
<li><b>Culver City:</b> Measure RE brackets that work like income tax, each rate applying only to the slice of price inside it: 0.45% up to $1.5M, 1.5% to $3M, 3% to $10M, 4% above. The city can adjust the bracket lines for inflation, so confirm with Culver City.</li>
<li><b>Beverly Hills, West Hollywood, Malibu and unincorporated areas like Marina del Rey:</b> no city transfer tax. Only the county's 0.11%.</li>
<li><b>Everyone:</b> LA County charges $1.10 per $1,000 (0.11%).</li>
</ul>
<h2>Calculator by city</h2>
<div class="toolchips">{"".join(f'<a href="{tax_city_path(x)}">{ICONS["tax"]}{e(TAX_CITY[x]["short"])}</a>' for x in TAX_CITY)}</div>
<p>Who pays is negotiable. In LA the seller customarily pays transfer taxes, but it's a term in the contract. This calculator estimates taxes only. It skips exemptions, escrow, title and commission. Read more in <a href="/guide/measure-ula-mansion-tax-2026/">Measure ULA in 2026</a>.</p>
<p class="sources">Sources: <a href="https://finance.lacity.gov/faq/measure-ula">LA Office of Finance</a>, <a href="https://santamonica.gov/documentary-transfer-tax-real-property-transfer-tax">City of Santa Monica</a>, <a href="https://www.culvercity.gov/Services/Make-a-Payment/Real-Property-Transfer-Tax">City of Culver City</a>, <a href="https://weho.org/city-government/city-departments/finance-and-technology-services/taxes/property-taxes">City of West Hollywood</a>, <a href="https://www.lavote.gov/home/records/property-document-recording/documentary-transfer-taxes">LA County Registrar-Recorder</a>.</p>
</div>"""
    return tool_shell("transfer-tax", "LA Transfer Tax & Measure ULA Calculator (2026)",
                      "Estimate transfer taxes on a sale in the City of LA, Santa Monica, Culver City, Beverly Hills, WeHo or Malibu, including the Measure ULA mansion tax cliff.",
                      inner, preset="sell", msg="Can you run my net proceeds for a sale at ")


# ------------------------------------------------------------------ transfer tax, one page per city
def tax_calc(p, c):
    """Mirror of the calculator in assets/tools.js. Returns (county, city, ula, total)."""
    county = math.ceil(p / 500) * 0.55
    city = ula = 0.0
    if c == "los-angeles":
        city = math.ceil(p / 500) * 2.25
        ula = p * 0.055 if p >= 10900000 else p * 0.04 if p > 5400000 else 0
    elif c == "santa-monica":
        city = p * (0.056 if p >= 8000000 else 0.006 if p >= 5000000 else 0.003)
    elif c == "culver-city":
        lo = 0
        for hi, r in [(1500000, 0.0045), (3000000, 0.015), (10000000, 0.03), (float("inf"), 0.04)]:
            if p > lo:
                city += (min(p, hi) - lo) * r
            lo = hi
    return county, city, ula, county + city + ula


TAX_CITY = {
    "los-angeles": dict(
        lede="What a sale in the City of LA pays: 0.45% city tax, 0.11% county tax, and Measure ULA of 4% or 5.5% above $5.4 million.",
        h1="City of Los Angeles Transfer Tax & Measure ULA Calculator (2026)",
        name="the City of Los Angeles", short="City of LA", price="3500000",
        examples=[1500000, 3000000, 5400000, 5500000, 10900000],
        rule="The City of Los Angeles charges 0.45% on every sale. On top of that, Measure ULA charges 4% of the full price on sales above $5.4 million and 5.5% at $10.9 million and up, for sales closing July 1, 2026 or later. The thresholds adjust every July 1. LA County adds 0.11%.",
        cliff="Because Measure ULA applies to the whole price, a sale just over $5.4 million can net the seller less than a sale just under it. The calculator flags that zone.",
        extra="Pacific Palisades homes lost in the January 2025 fire can be exempt from Measure ULA when the owner at the time of the fire sells (Prop TE). Check the box in the calculator to see the difference.",
        ula_a="Yes. Measure ULA applies to sales in the City of Los Angeles: 4% of the full price above $5.4 million and 5.5% at $10.9 million and up (thresholds for sales closing July 1, 2026 or later).",
        where="Brentwood, Bel Air, Pacific Palisades, Venice, Westwood, Mar Vista, Hollywood, the Hollywood Hills, Silver Lake and most of the San Fernando Valley are all inside the City of Los Angeles, even where the mailing address says something else.",
        src=[("LA Office of Finance", "https://finance.lacity.gov/faq/measure-ula")],
    ),
    "santa-monica": dict(
        lede="What a sale in Santa Monica pays: a city tax of 0.3%, 0.6% or 5.6% of the full price, plus 0.11% county tax.",
        h1="Santa Monica Transfer Tax Calculator (2026)",
        name="Santa Monica", short="Santa Monica", price="3000000",
        examples=[2000000, 4900000, 5200000, 7900000, 8500000],
        rule="Santa Monica charges one city rate on the full sale price: 0.3% under $5 million, 0.6% from $5 million, and 5.6% at $8 million and up. LA County adds 0.11%.",
        cliff="Because each rate applies to the whole price, crossing $5 million or $8 million raises the tax on every dollar. A sale just over $8 million can net the seller less than one just under it. The calculator flags that zone.",
        extra="",
        ula_a="No. Measure ULA is a City of Los Angeles tax. Santa Monica has its own top tier instead: 5.6% of the full price at $8 million and up.",
        where="Santa Monica is its own city with its own transfer tax, rent control and school district (Santa Monica-Malibu Unified). Brentwood and Pacific Palisades next door are in the City of LA.",
        src=[("City of Santa Monica", "https://santamonica.gov/documentary-transfer-tax-real-property-transfer-tax")],
    ),
    "culver-city": dict(
        lede="What a sale in Culver City pays under Measure RE's brackets, from 0.45% to 4%, plus 0.11% county tax.",
        h1="Culver City Transfer Tax Calculator (Measure RE, 2026)",
        name="Culver City", short="Culver City", price="2000000",
        examples=[1200000, 2000000, 3000000, 5000000, 12000000],
        rule="Culver City's Measure RE works in brackets, like income tax. Each rate applies only to the part of the price inside its bracket: 0.45% up to $1.5 million, 1.5% from $1.5 to $3 million, 3% from $3 to $10 million, and 4% above $10 million. LA County adds 0.11%.",
        cliff="Brackets mean there is no cliff in Culver City. Crossing a bracket line only raises the rate on the dollars above it. The city can adjust the bracket lines for inflation, so confirm the current lines with Culver City before closing.",
        extra="",
        ula_a="No. Measure ULA is a City of Los Angeles tax. Culver City has its own bracketed tax, Measure RE.",
        where="Culver City is its own city. Neighbors like Mar Vista, Palms and the Fox Hills area around it are partly City of LA, so check the exact address.",
        src=[("City of Culver City", "https://www.culvercity.gov/Services/Make-a-Payment/Real-Property-Transfer-Tax")],
    ),
    "beverly-hills": dict(
        lede="What a sale in the City of Beverly Hills pays: no city transfer tax and no Measure ULA, only the county's 0.11%.",
        h1="Beverly Hills Transfer Tax Calculator (2026)",
        name="Beverly Hills", short="Beverly Hills", price="6000000",
        examples=[3000000, 6000000, 12000000, 25000000],
        rule="The City of Beverly Hills has no city transfer tax and no Measure ULA. A sale pays only LA County's tax of $1.10 per $1,000 (0.11%).",
        cliff="",
        extra="Many 90210 addresses above Sunset, in the Beverly Hills Post Office area, are in the City of Los Angeles, not the City of Beverly Hills. Those sales pay the City of LA's 0.45% plus Measure ULA. On a $10 million sale that difference is more than $500,000, so confirm the city before pricing.",
        ula_a="No. Measure ULA only applies inside the City of Los Angeles. Homes in the City of Beverly Hills pay only the county's 0.11%. Beverly Hills Post Office addresses with a 90210 ZIP are often City of LA and do pay it.",
        where="The City of Beverly Hills covers the flats and the area just north of Sunset. The hills above it with 90210 addresses (Beverly Hills Post Office) are mostly City of Los Angeles.",
        src=[("LA County Registrar-Recorder", "https://www.lavote.gov/home/records/property-document-recording/documentary-transfer-taxes")],
    ),
    "west-hollywood": dict(
        lede="What a sale in West Hollywood pays: no city transfer tax and no Measure ULA, only the county's 0.11%.",
        h1="West Hollywood Transfer Tax Calculator (2026)",
        name="West Hollywood", short="West Hollywood", price="2000000",
        examples=[1200000, 2000000, 4000000, 8000000],
        rule="West Hollywood has no city transfer tax and no Measure ULA. A sale pays only LA County's tax of $1.10 per $1,000 (0.11%).",
        cliff="",
        extra="The Hollywood Hills above West Hollywood and the streets on its edges are City of Los Angeles, which charges 0.45% plus Measure ULA. Confirm the city for the exact address.",
        ula_a="No. Measure ULA only applies inside the City of Los Angeles. West Hollywood sales pay only the county's 0.11%.",
        where="West Hollywood is its own city with its own rent stabilization. The Hollywood Hills, Hollywood and Beverly Grove around it are City of LA.",
        src=[("City of West Hollywood", "https://weho.org/city-government/city-departments/finance-and-technology-services/taxes/property-taxes"), ("LA County Registrar-Recorder", "https://www.lavote.gov/home/records/property-document-recording/documentary-transfer-taxes")],
    ),
    "malibu": dict(
        lede="What a sale in Malibu pays: no city transfer tax and no Measure ULA, only the county's 0.11%.",
        h1="Malibu Transfer Tax Calculator (2026)",
        name="Malibu", short="Malibu", price="5000000",
        examples=[3000000, 6000000, 12000000, 30000000],
        rule="The City of Malibu has no city transfer tax and no Measure ULA. A sale pays only LA County's tax of $1.10 per $1,000 (0.11%).",
        cliff="",
        extra="Pacific Palisades, next door, is in the City of Los Angeles and pays 0.45% plus Measure ULA. Some areas outside Malibu's city limits are unincorporated LA County, which also pays only the 0.11%.",
        ula_a="No. Measure ULA only applies inside the City of Los Angeles. Malibu sales pay only the county's 0.11%.",
        where="Malibu is its own city. Pacific Palisades and Topanga are not: the Palisades is City of LA and most of Topanga is unincorporated county.",
        src=[("LA County Registrar-Recorder", "https://www.lavote.gov/home/records/property-document-recording/documentary-transfer-taxes")],
    ),
    "la-county": dict(
        lede="What a sale in unincorporated LA County pays, from Marina del Rey to Topanga: only the county's 0.11%.",
        h1="Unincorporated LA County Transfer Tax Calculator (2026)",
        name="unincorporated Los Angeles County", short="Unincorporated LA County", price="2500000",
        examples=[1500000, 3000000, 6000000],
        rule="Areas that belong to no city, like Marina del Rey, Ladera Heights and most of Topanga, pay only LA County's transfer tax of $1.10 per $1,000 (0.11%). No city tax and no Measure ULA.",
        cliff="",
        extra="",
        ula_a="No. Measure ULA only applies inside the City of Los Angeles.",
        where="Marina del Rey sits between Venice and Playa del Rey but belongs to no city. The county runs it directly.",
        src=[("LA County Registrar-Recorder", "https://www.lavote.gov/home/records/property-document-recording/documentary-transfer-taxes")],
    ),
}
TAX_KEY = {slug(k): k for k in CITIES}


def tax_city_path(c):
    return f"/tools/transfer-tax/{c}/"


def page_tax_city(c):
    k, T = TAX_KEY[c], TAX_CITY[c]
    path = tax_city_path(c)
    opts = "".join(f'<option value="{slug(x)}"{" selected" if slug(x) == c else ""}>{e(v["label"])}</option>' for x, v in CITIES.items())
    money = lambda n: f"${n:,.0f}"
    rows = ""
    for p in T["examples"]:
        co, ci, u, tot = tax_calc(p, c)
        rows += f"<tr><th>{money(p)}</th><td>{money(co + ci)}</td>" + (f"<td>{money(u) if u else 'None'}</td>" if c == "los-angeles" else "") + f"<td><b>{money(tot)}</b></td><td>{tot / p * 100:.2f}%</td></tr>"
    ula_h = "<th>Measure ULA</th>" if c == "los-angeles" else ""
    table = f'<div class="cmp-table"><table><thead><tr><th>Sale price</th><th>City and county tax</th>{ula_h}<th>Total</th><th>Share of price</th></tr></thead><tbody>{rows}</tbody></table></div>'
    hoods = [h for h in ORDER if h["city"] == k]
    chips = "".join(f'<a href="/neighborhoods/{h["slug"]}/">{e(h["name"])}</a>' for h in hoods)
    others = "".join(f'<a href="{tax_city_path(x)}">{ICONS["tax"]}{e(TAX_CITY[x]["short"])}</a>' for x in TAX_CITY if x != c)
    ex = T["examples"][len(T["examples"]) // 2]
    exco, exci, exu, extot = tax_calc(ex, c)
    qa = [
        (f"What is the transfer tax in {T['short']}?", T["rule"]),
        (f"How much is the transfer tax on a {money(ex)} sale in {T['short']}?", f"About {money(extot)} in total, or {extot / ex * 100:.2f}% of the price" + (f", including {money(exu)} of Measure ULA" if exu else "") + ". It's an estimate before any exemptions."),
        (f"Does Measure ULA apply in {T['short']}?", T["ula_a"]),
        (f"Who pays the transfer tax in {T['short']}?", "In LA County the seller customarily pays the city and county transfer taxes, but who pays is a term in the purchase contract and can be negotiated."),
        (f"Who can run the exact numbers for my sale in {T['short']}?", f"Nathaniel Grivas, REALTOR® (DRE #02410660) with The Brodsky Group at Compass Beverly Hills runs a free net sheet for any address: transfer taxes, Measure ULA where it applies, and typical selling costs. Call or text 310-269-5541."),
    ]
    srcs = ", ".join(f'<a href="{u}">{e(n)}</a>' for n, u in T["src"] + ([("LA County Registrar-Recorder", "https://www.lavote.gov/home/records/property-document-recording/documentary-transfer-taxes")] if not any("lavote" in u for _, u in T["src"]) else []))
    paras = "".join(f"<p>{e(x)}</p>" for x in (T["rule"], T["cliff"], T["extra"], T["where"]) if x)
    hood_block = f'<h2>Neighborhoods in {e(T["short"])}</h2><div class="taglinks">{chips}</div>' if chips else ""
    inner = f"""<div class="calc" id="taxcalc" data-city="{c}">
<form class="inputs" onsubmit="return false">
{field("Sale price", "price", T["price"], "text", 'data-money')}
<label class="fld"><span>Where is the property?</span><select name="city">{opts}</select><small>Not sure which city an address is in? Check the <a href="/tools/la-rules/">city guide</a>.</small></label>
<label class="chk" id="teRow"><input type="checkbox" name="te"> Palisades Fire home sold by its January 2025 owner (Prop TE)</label>
</form>
<div class="out">
<div class="bigline"><span>Total transfer taxes</span><b id="tTotal">$0</b><small id="tRate"></small></div>
<table class="rows"><tbody id="tRows"></tbody></table>
<div class="bigline net"><span>Sale price minus transfer taxes</span><b id="tNet">$0</b></div>
<div class="warn" id="tWarn" hidden></div>
</div>
</div>
<div class="body narrow notes">
<h2>How the transfer tax works in {e(T["short"])}</h2>
{paras}
<h2>What a sale costs at common prices</h2>
{table}
<p class="fine">Estimates of transfer taxes only, before exemptions. Escrow, title and commission are separate.</p>
{hood_block}
<h2>Other cities</h2>
<div class="toolchips"><a href="/tools/transfer-tax/">{ICONS["tax"]}All cities</a>{others}</div>
<p class="sources">Sources: {srcs}.</p>
</div>"""
    desc = f"Free {T['short']} transfer tax calculator for 2026: what a sale pays in city and county transfer tax" + (" and Measure ULA" if c == "los-angeles" else "") + ", with examples at common prices."
    return tool_shell("transfer-tax", T["h1"], desc, inner, preset="sell", msg="Can you run my net proceeds for a sale at ",
                      path=path, t=T["h1"], d=T["lede"],
                      crumbs=f'<a href="/tools/transfer-tax/">Transfer tax calculator</a> / {e(T["short"])}',
                      extra_ld=ld(v8.faq_ld(qa))).replace("</main>", v8.faq_html(qa, f"{T['short']} transfer tax: common questions") + "\n</main>", 1)


def page_mortgage():
    inner = f"""<div class="tabs" role="tablist"><button type="button" role="tab" aria-selected="true" data-tab="pay">Monthly cost of a price</button><button type="button" role="tab" aria-selected="false" data-tab="afford">Price for a monthly budget</button></div>
<div class="calc" id="mortcalc">
<form class="inputs" onsubmit="return false">
<div data-pane="pay">{field("Home price", "price", "1500000", "text", 'data-money')}</div>
<div data-pane="afford" hidden>{field("Monthly budget, all in", "budget", "9000", "text", 'data-money')}</div>
<label class="fld"><span>Down payment <output id="dpOut">20%</output></span><input name="down" type="range" min="3" max="60" step="1" value="20"></label>
{field("Interest rate (%)", "rate", "6.5", "number", 'step="0.05" min="0"', "Example rate. Use your lender's quote.")}
<label class="fld"><span>Loan term</span><select name="term"><option value="30">30 years</option><option value="15">15 years</option></select></label>
{field("Property tax rate (%)", "ptax", "1.2", "number", 'step="0.05" min="0"', "Prop 13 base is 1% plus local bonds and assessments. Check the actual bill.")}
{field("Insurance per year", "ins", "4000", "text", 'data-money', "Fire zones and hillsides can run much higher.")}
{field("HOA per month", "hoa", "0", "text", 'data-money')}
</form>
<div class="out">
<div class="bigline"><span id="mHead">Monthly payment</span><b id="mBig">$0</b><small id="mSub"></small></div>
<div class="stack" id="mStack"></div>
<table class="rows"><tbody id="mRows"></tbody></table>
<p class="fine">Estimate only. Excludes PMI, Mello-Roos and special assessments, and closing costs. Loan programs, limits and qualifying rules vary by lender.</p>
</div>
</div>"""
    return tool_shell("mortgage", "LA Mortgage & Affordability Calculator",
                      "See the full monthly cost of a Los Angeles home with taxes, insurance and HOA, or find the price a monthly budget buys.",
                      inner, preset="buy")


def page_rvb():
    inner = f"""<div class="calc" id="rvbcalc">
<form class="inputs" onsubmit="return false">
<p class="grp">Renting</p>
{field("Monthly rent", "rent", "6000", "text", 'data-money')}
{field("Rent increase per year (%)", "rentg", "3", "number", 'step="0.5"')}
<p class="grp">Buying</p>
{field("Home price", "price", "1400000", "text", 'data-money')}
<label class="fld"><span>Down payment <output id="rdpOut">20%</output></span><input name="down" type="range" min="3" max="60" step="1" value="20"></label>
{field("Interest rate (%)", "rate", "6.5", "number", 'step="0.05"', "Example rate. Use your lender's quote.")}
{field("Property tax rate (%)", "ptax", "1.2", "number", 'step="0.05"')}
{field("Insurance, maintenance and HOA per month", "own", "1200", "text", 'data-money')}
<p class="grp">Assumptions</p>
{field("Years you'll stay", "years", "7", "number", 'min="1" max="30"')}
{field("Home value growth per year (%)", "appr", "3", "number", 'step="0.5"')}
{field("Return on money you don't put into a house (%)", "inv", "5", "number", 'step="0.5"')}
{field("Buying costs (% of price)", "buyc", "2", "number", 'step="0.5"')}
{field("Selling costs (% of price)", "sellc", "6", "number", 'step="0.5"', "Transfer taxes, escrow, title and commission.")}
</form>
<div class="out">
<div class="bigline"><span id="rHead">After 7 years</span><b id="rBig">$0</b><small id="rSub"></small></div>
<svg class="chart" id="rChart" viewBox="0 0 600 240" role="img" aria-label="Buying minus renting, by year"></svg>
<table class="rows"><tbody id="rRows"></tbody></table>
<p class="fine">Compares where your money ends up: home equity after a sale versus the down payment and monthly savings invested. Skips income tax effects and assumes the renter invests every dollar the owner spends above rent. All assumptions are yours to change.</p>
</div>
</div>"""
    return tool_shell("rent-vs-buy", "Rent vs. Buy Calculator for Los Angeles",
                      "Compare renting and buying in LA with your own numbers. See the year buying pulls ahead, if it does.",
                      inner, preset="buy")


def page_compare():
    opts = "".join(f'<option value="{h["slug"]}">{e(h["name"])}</option>' for h in sorted(HOODS, key=lambda x: x["name"]))
    inner = f"""<div class="cmp">
<div class="cmp-pick"><label class="fld"><span>Neighborhood A</span><select id="ca">{opts}</select></label><span class="vs">vs</span><label class="fld"><span>Neighborhood B</span><select id="cb">{opts}</select></label></div>
<div class="cmp-table" id="ctable"></div>
<p class="cmp-full" id="cfull" hidden></p>
<div class="vs-more"><b>Popular matchups</b><div class="taglinks">{"".join(f'<a href="{vs_path(x, y)}">{e(BY_SLUG[x]["name"])} vs {e(BY_SLUG[y]["name"])}</a>' for x, y in VS_POPULAR)}<a href="/compare/">All {len(VS)} &rarr;</a></div></div>
</div><div id="pool" hidden>{"".join(hood_card(h, "/") for h in ORDER)}</div>"""
    return tool_shell("compare", "Compare Two LA Neighborhoods Side by Side",
                      "Compare two Los Angeles neighborhoods side by side: city rules, schools, Measure ULA, rent control, price level and daily life.",
                      inner, preset="buy")


# ------------------------------------------------------------------ Neighborhood vs neighborhood pages (/compare/a-vs-b/)
# Every "near" pair from hoods.py, plus a few cross-town matchups people search for.
VS_EXTRA = [("culver-city", "santa-monica"), ("beverly-hills", "brentwood"), ("malibu", "santa-monica"), ("silver-lake", "west-hollywood")]
VS = sorted({tuple(sorted((h["slug"], x))) for h in HOODS for x in h["near"] if x in BY_SLUG} |
            {tuple(sorted(p)) for p in VS_EXTRA if p[0] in BY_SLUG and p[1] in BY_SLUG})
VS_SET = set(VS)
VS_POPULAR = [p for p in [("santa-monica", "venice"), ("sherman-oaks", "studio-city"), ("beverly-hills", "west-hollywood"), ("brentwood", "pacific-palisades"),
                          ("los-feliz", "silver-lake"), ("culver-city", "mar-vista"), ("encino", "tarzana"), ("bel-air", "beverly-hills"),
                          ("culver-city", "santa-monica"), ("hollywood-hills", "studio-city"), ("echo-park", "silver-lake"), ("brentwood", "westwood")] if p in VS_SET]


def vs_path(a, b):
    a, b = sorted((a, b))
    return f"/compare/{a}-vs-{b}/"


def vs_with(s_):
    """Every comparison page that includes this neighborhood, other side first in map order."""
    others = [b if a == s_ else a for a, b in VS if s_ in (a, b)]
    return sorted(others, key=lambda x: ORDER.index(BY_SLUG[x]))


def where(c):
    return ("the " + c["label"]) if c["label"].startswith(("City", "Unincorporated")) else c["label"]


def and_list(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


TAG_NOUN = {"beach": "the beach", "walkable": "walkability", "views": "hills and views", "family": "residential streets", "nightlife": "nightlife",
            "value": "more home for the money", "luxury": "luxury homes", "creative": "an arts and design scene", "transit": "Metro rail access",
            "yard": "yards and space", "condo": "condo options", "quiet": "a quiet pace"}


def tag_word(t):
    return TAG_NOUN.get(t) or TAGS[t].lower().replace(" & ", " and ")


def vs_facts(A, B):
    """Plain-language comparison sentences built only from the neighborhood data."""
    ca, cb = CITIES[A["city"]], CITIES[B["city"]]
    a, b = A["name"], B["name"]
    d = miles(A["ll"], B["ll"])
    dist = f"about {d:.1f} miles" if d < 3 else f"about {round(d)} miles"
    if A["city"] == B["city"]:
        rules = f"{a} and {b} are both in {where(ca)}, so the transfer tax, rent control and public school district are the same in each."
    else:
        rules = f"{a} is in {where(ca)} and {b} is in {where(cb)}, so the transfer tax, rent control and public schools change when you cross from one to the other."
    if A["tier"] == B["tier"]:
        price = f"Both sit at the same price level for a typical single-family home."
    else:
        hi, lo = (A, B) if A["tier"] > B["tier"] else (B, A)
        price = f"{hi['name']} usually costs {'a lot ' if abs(A['tier'] - B['tier']) >= 2 else ''}more than {lo['name']} for a typical single-family home."
    shared = [t for t in A["tags"] if t in B["tags"]]
    oa = [t for t in A["tags"] if t not in B["tags"]]
    ob = [t for t in B["tags"] if t not in A["tags"]]
    tags = []
    if shared:
        tags.append(f"Both are known for {and_list(tag_word(t) for t in shared)}.")
    if oa and ob:
        tags.append(f"{a} adds {and_list(tag_word(t) for t in oa)}, while {b} adds {and_list(tag_word(t) for t in ob)}.")
    elif oa or ob:
        x, o = (a, oa) if oa else (b, ob)
        tags.append(f"{x} also adds {and_list(tag_word(t) for t in o)}.")
    return dict(rules=rules, price=price, tags=" ".join(tags), dist=dist, shared=shared, oa=oa, ob=ob)


def vs_faq(A, B, f):
    a, b = A["name"], B["name"]
    qa = [(f"What is the difference between {a} and {b}?", f"{f['rules']} {f['price']} {a}: {A['line']} {b}: {B['line']}"),
          (f"Is {a} or {b} more expensive?",
           f"{f['price']} Prices still change street by street, so for a specific home Nathaniel Grivas runs current sales in both. Call or text {PHONE}."),
          (f"Are {a} and {b} in the same city?", f["rules"]),
          (f"How far apart are {a} and {b}?", f"Their centers are {f['dist']} apart.")]
    for t, word in (("walkable", "more walkable"), ("beach", "closer to the beach"), ("quiet", "quieter"), ("yard", "better for a yard and space")):
        if (t in A["tags"]) != (t in B["tags"]):
            x, y = (A, B) if t in A["tags"] else (B, A)
            qa.append((f"Is {a} or {b} {word}?", f"{x['name']} is the one known for {tag_word(t)}. {x['feel']}"))
            break
    qa.append((f"Who is a real estate agent who works in both {a} and {b}?",
               f"Nathaniel Grivas, REALTOR® (DRE #{DRE}) with The Brodsky Group at Compass Beverly Hills, helps people buy, sell, lease and invest in {a}, {b} "
               f"and across West LA, Beverly Hills and the San Fernando Valley. Call or text {PHONE}."))
    return qa


def page_vs(sa, sb):
    A, B = BY_SLUG[sa], BY_SLUG[sb]
    a, b = A["name"], B["name"]
    ca, cb = CITIES[A["city"]], CITIES[B["city"]]
    path = vs_path(sa, sb)
    f = vs_facts(A, B)
    same = A["city"] == B["city"]

    def row(label, fn, raw=False):
        return f"<tr><th>{label}</th><td>{fn(A) if raw else e(fn(A))}</td><td>{fn(B) if raw else e(fn(B))}</td></tr>"

    head_row = f'<tr><th></th><td><a href="/neighborhoods/{sa}/"><b>{e(a)}</b></a></td><td><a href="/neighborhoods/{sb}/"><b>{e(b)}</b></a></td></tr>'
    tags = lambda h: " ".join(f'<span class="tg">{e(TAGS[t])}</span>' for t in h["tags"])
    side = (head_row + row("Region", lambda h: h["region"]) + row("ZIP codes", lambda h: h["zips"]) +
            row("Price level", lambda h: f"{TIER[h['tier']]} · {TIER_WORD[h['tier']]}") + row("Known for", tags, raw=True) +
            row("What it&rsquo;s like", lambda h: h["feel"]) + row("The housing", lambda h: h["housing"]))
    if same:
        rules = f"""<div class="vs-same"><p>One city, one set of rules for both:</p>
<dl><dt>Jurisdiction</dt><dd>{e(ca['label'])}</dd><dt>Transfer tax</dt><dd>{e(ca['transfer'])}</dd><dt>Measure ULA</dt><dd>{e(ca['ula'])}</dd>
<dt>Rent control</dt><dd>{e(ca['rent'])}</dd><dt>Public schools</dt><dd>{e(ca['schools'])}</dd></dl></div>"""
    else:
        cr = lambda label, k: f"<tr><th>{label}</th><td>{e(ca[k])}</td><td>{e(cb[k])}</td></tr>"
        rules = (f'<p class="vs-note">Two cities, two sets of rules:</p><div class="cmp-table"><table><tbody>'
                 f'<tr><th></th><td><b>{e(a)}</b></td><td><b>{e(b)}</b></td></tr>'
                 + cr("Jurisdiction", "label") + cr("Transfer tax", "transfer") + cr("Measure ULA", "ula") + cr("Rent control", "rent") + cr("Public schools", "schools")
                 + "</tbody></table></div>")
    taxlinks = "".join(f'<a href="{tax_city_path(slug(c))}">{ICONS["tax"]}Transfer tax in {e(CITIES[c]["short"])}</a>' for c in dict.fromkeys([A["city"], B["city"]]))
    fit = "".join(f"""<div><h3><a href="/neighborhoods/{h['slug']}/">{e(h['name'])}</a></h3><div class="fitgrid">
<div class="fit yes"><b>Good fit if</b><p>{e(h['fit'])}</p></div><div class="fit no"><b>Think twice if</b><p>{e(h['skip'])}</p></div></div></div>""" for h in (A, B))
    know = "".join(f"""<div><h3>In {e(h['name'])}</h3><dl>{"".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in h['know'][:4])}</dl></div>""" for h in (A, B))
    more = []
    for h in (A, B):
        o = [x for x in vs_with(h["slug"]) if x not in (sa, sb)]
        if o:
            more.append(f'<div class="vs-more"><b>Compare {e(h["name"])} with</b><div class="taglinks">'
                        + "".join(f'<a href="{vs_path(h["slug"], x)}">{e(BY_SLUG[x]["name"])}</a>' for x in o) + "</div></div>")
    qa = vs_faq(A, B, f)
    lede = f"{f['rules']} {f['price']} {f['tags']}".strip()
    body = f"""{nav(path, "explore")}
<main class="vs">
<section class="band tight"><div class="wrap">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/neighborhoods/">Local LA</a> / <a href="/compare/">Compare neighborhoods</a></nav>
<h1 class="h1">{e(a)} vs {e(b)}</h1>
<p class="lede vs-lede">{e(lede)}</p>
<div class="vs-tiles">{photo_tile(A, sizes="(max-width:700px) 92vw, 45vw", cols=5, rows=3)}{photo_tile(B, sizes="(max-width:700px) 92vw, 45vw", cols=5, rows=3)}</div>
<p class="vs-dist">Center to center, they are {e(f['dist'])} apart.</p>
</div></section>
<section class="band" id="fit"><div class="wrap">
<div class="sec-head"><div><p class="kick">The short answer</p><h2>Which one fits you</h2></div></div>
<div class="vs-fit">{fit}</div>
</div></section>
<section class="band" id="side"><div class="wrap">
<div class="sec-head"><div><p class="kick">Side by side</p><h2>The streets, the homes and the price</h2></div><a href="/tools/compare/?a={sa}&amp;b={sb}">Swap in another neighborhood &rarr;</a></div>
<div class="cmp-table"><table><tbody>{side}</tbody></table></div>
</div></section>
{cta_strip(f"Deciding between {a} and {b}?", "Nathaniel works in both. Tell him what you want and he'll show you the streets that fit, with current sales.")}
<section class="band" id="rules"><div class="wrap">
<div class="sec-head"><div><p class="kick">The rules</p><h2>Taxes, rent control and schools</h2></div><a href="/tools/la-rules/">Every city's rules &rarr;</a></div>
{rules}
<div class="toolchips"><span>Run the numbers</span>{taxlinks}<a href="/tools/mortgage/">{ICONS['home']}Mortgage</a><a href="/tools/rent-vs-buy/">{ICONS['scale']}Rent vs buy</a></div>
<p class="fine">Rules have exemptions. Confirm for a specific address.</p>
</div></section>
<section class="band" id="know"><div class="wrap">
<div class="sec-head"><div><p class="kick">Before you tour</p><h2>What to know in each</h2></div></div>
<div class="vs-know">{know}</div>
</div></section>
<section class="band" id="more"><div class="wrap">
<div class="sec-head"><div><p class="kick">Keep comparing</p><h2>More matchups</h2></div><a href="/compare/">All {len(VS)} comparisons &rarr;</a></div>
{"".join(more)}
</div></section>
{v8.faq_html(qa, f"{a} vs {b}: common questions")}
{lead_band(f"Buying or selling in {a} or {b}?", "First look at new listings in both, or a free number on your home.", first="buy", area=f"{a} or {b}", addr_ph="Your address", rating=True)}
</main>
{foot(path, (), "explore")}"""
    title = next((t for t in (f"{a} vs {b}: Which LA Neighborhood Fits You? | Nathaniel Grivas", f"{a} vs {b}: Which LA Neighborhood Fits You?",
                              f"{a} vs {b}: LA Neighborhoods Compared") if len(t) <= 72), f"{a} vs {b}")
    desc = next((x for x in (f"{a} vs {b} side by side: price level, transfer tax, rent control, schools, the housing and what daily life is like in each.",
                             f"{a} vs {b}: price level, city rules, schools, the housing and daily life, side by side.",
                             f"{a} vs {b}, side by side: price, rules, schools and daily life.") if len(x) <= 158), f"{a} vs {b}, side by side.")
    place = lambda h: {"@type": "Place", "name": f"{h['name']}, Los Angeles", "url": f"{SITE}/neighborhoods/{h['slug']}/",
                       "geo": {"@type": "GeoCoordinates", "latitude": h["ll"][0], "longitude": h["ll"][1]}}
    webpage = {"@context": "https://schema.org", "@type": "WebPage", "url": SITE + path, "name": title, "description": desc,
               "dateModified": datetime.date.today().isoformat(), "about": [place(A), place(B)],
               "author": {"@id": SITE + "/#nathaniel"}, "inLanguage": "en-US"}
    crumbs = crumbs_ld([("Home", "/"), ("Local LA", "/neighborhoods/"), ("Compare neighborhoods", "/compare/"), (f"{a} vs {b}", path)])
    return head(title, desc, path, ld(webpage) + ld(crumbs) + ld(v8.faq_ld(qa))) + body


def page_vs_index():
    path = "/compare/"
    groups = ""
    for reg in REGIONS:
        rows = ""
        for h in [x for x in ORDER if x["region"] == reg]:
            o = vs_with(h["slug"])
            if o:
                rows += (f'<div class="vs-row"><a class="vs-row-h" href="/neighborhoods/{h["slug"]}/">{e(h["name"])}</a><div class="taglinks">'
                         + "".join(f'<a href="{vs_path(h["slug"], x)}">vs {e(BY_SLUG[x]["name"])}</a>' for x in o) + "</div></div>")
        if rows:
            groups += f'<section class="band" id="{slug(reg)}"><div class="wrap"><div class="sec-head"><div><p class="kick">Region</p><h2>{e(reg)}</h2></div></div>{rows}</div></section>'
    body = f"""{nav(path, "explore")}
<main class="vs">
<section class="band tight"><div class="wrap">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/neighborhoods/">Local LA</a> / Compare neighborhoods</nav>
<h1 class="h1">Compare LA neighborhoods</h1>
<p class="lede" style="margin-top:14px">{len(VS)} side-by-side matchups between neighbors and the places people weigh against each other. Each one covers price level, city rules, schools, the housing and what daily life is like.</p>
<div class="toolchips"><span>Or pick any two</span><a href="/tools/compare/">{ICONS['split']}Compare tool</a><a href="/tools/neighborhood-quiz/">{ICONS['home']}Neighborhood quiz</a></div>
</div></section>
{groups}
{lead_band("Still deciding?", "Tell Nathaniel what you want. He'll narrow it down to the streets that fit.", first="buy")}
</main>
{foot(path, (), "explore")}"""
    desc = f"{len(VS)} Los Angeles neighborhood matchups side by side, from Santa Monica vs Venice to Studio City vs Sherman Oaks: price, city rules, schools and daily life."
    items = [{"@type": "ListItem", "position": k + 1, "name": f"{BY_SLUG[x]['name']} vs {BY_SLUG[y]['name']}", "url": SITE + vs_path(x, y)} for k, (x, y) in enumerate(VS)]
    il = {"@context": "https://schema.org", "@type": "ItemList", "name": "Los Angeles neighborhood comparisons", "itemListElement": items}
    return head("Compare LA Neighborhoods Side by Side | Nathaniel Grivas", desc, path,
                ld(crumbs_ld([("Home", "/"), ("Local LA", "/neighborhoods/"), ("Compare neighborhoods", path)])) + ld(il)) + body


def page_rules():
    r = "/"
    rows = [("Transfer tax", "transfer"), ("Measure ULA", "ula"), ("Rent control", "rent"), ("Public schools", "schools")]
    cards = ""
    for k, c in CITIES.items():
        hs = [h for h in ORDER if h["city"] == k]
        links = "".join(f'<a href="{r}neighborhoods/{h["slug"]}/">{e(h["name"])}</a>' for h in hs)
        dl = "".join(f'<dt>{n}</dt><dd>{e(c[f])}</dd>' for n, f in rows)
        cards += f'<div class="citycard"><h3>{e(c["label"])}</h3><dl>{dl}</dl><div class="chips">{links}</div><a class="btn small" href="{tax_city_path(slug(k))}">Run a sale here</a></div>'
    inner = f"""<div class="body narrow" style="margin-bottom:28px">
<p>Los Angeles County has 88 cities, and the Westside alone has five of them sitting next to each other. Beverly Hills, Santa Monica, Culver City, West Hollywood and Malibu each set their own transfer taxes, rent control and schools. Brentwood, Bel Air, Venice, Pacific Palisades and the Valley are all inside the City of LA. Marina del Rey belongs to no city at all.</p>
<p>That's how two homes a block apart can owe very different taxes at sale, follow different rent rules and feed into different school districts. A few that catch people:</p>
<ul>
<li><b>90210 isn't always Beverly Hills.</b> The hills above it, Beverly Hills Post Office, use 90210 but are in the City of LA. <a href="{r}neighborhoods/bhpo/">See BHPO</a>.</li>
<li><b>Measure ULA stops at the city line.</b> A $6M sale in Brentwood pays it. The same sale in Santa Monica pays Santa Monica's tier instead.</li>
<li><b>Culver City taxes by bracket.</b> Only the slice of price inside each bracket pays that bracket's rate.</li>
</ul>
<p>To check an exact address, LA's <a href="https://zimas.lacity.org/" rel="noopener">ZIMAS</a> shows whether a parcel is in the City of LA. The county's assessor portal shows the rest.</p>
</div>
<div class="citygrid">{cards}</div>
<p class="sources body narrow">Sources: <a href="https://finance.lacity.gov/faq/measure-ula">LA Office of Finance</a>, <a href="https://santamonica.gov/documentary-transfer-tax-real-property-transfer-tax">City of Santa Monica</a>, <a href="https://www.culvercity.gov/City-Hall/General-Info-Finance/Local-Voter-Approved-Tax-Measures">City of Culver City</a>, <a href="https://weho.org/city-government/city-departments/finance-and-technology-services/taxes/property-taxes">City of West Hollywood</a>, <a href="https://www.lavote.gov/home/records/property-document-recording/documentary-transfer-taxes">LA County Registrar-Recorder</a>, <a href="https://www.malibucity.org/MUSD">City of Malibu</a>. Rent control summaries are simplified and every ordinance has exemptions.</p>"""
    return tool_shell("la-rules", "LA Isn't One City: Transfer Tax, Rent Control & Schools by City",
                      "How transfer taxes, Measure ULA, rent control and schools change between the City of LA, Santa Monica, Beverly Hills, Culver City, WeHo and Malibu.",
                      inner, scripts=(), preset="sell")


# ------------------------------------------------------------------ conversion: two lead flows, resources, proof
VALUE_URL = "/home-value/"
BUY_URL = "/buy/"
RENT_URL = "/lease/"

RESOURCES = [
    ("key", "Off-market and coming-soon homes", "Compass Private Exclusives and The Brodsky Group's off-market list, where many of the best homes trade first."),
    ("value", "Lenders for every kind of buyer", "Jumbo, bank-statement and DSCR loans. Lenders who approve buyers the big banks pass on."),
    ("split", "Creative deal structures", "Seller financing, leasebacks, assignments and 1031 exchanges, structured so every side is protected."),
    ("build", "Developers and builders", "Land plays, teardowns and ADUs, priced on what can be built."),
    ("team", "The right people for every step", "Inspectors, contractors, architects, escrow, title and tax pros, brought in with one call."),
    ("sign", "Complicated is fine", "Trusts, estates, tenants, six owners on one title, additions without permits."),
]

PROOF = [
    ("fuller", "fuller.jpg", "616 N Fuller Ave, Fairfax", "Both sides, seller financed", "The sellers carried the loan, and Nathaniel represented the buyer and the sellers."),
    ("lanark", "lanark.jpg", "18748 Lanark St, Reseda", "15.6% over asking", "7 offers in 9 days after Nathaniel marketed it to builders as a land play. Sold for $1,155,000."),
    ("hartland", "hartland.jpg", "14757 Hartland St, Van Nuys", "Won in multiple offers", "Then Nathaniel priced every inspection item and took $31,000 off in escrow, on a contract that said no credits."),
]


def resources_band(heading="One call. The whole network.", sub="Every resource it takes to close, behind one phone number."):
    cards = "".join(f'<div class="res-c"><span class="res-i" aria-hidden="true">{ICONS[ic]}</span><h3>{e(t)}</h3><p>{e(d)}</p></div>' for ic, t, d in RESOURCES)
    return f"""<section class="band res-band"><div class="wrap">
<div class="lux-head"><p class="kick">What you get</p><h2>{e(heading)}</h2><p class="res-sub">{e(sub)}</p></div>
<div class="res-grid">{cards}</div>
<div class="res-cta"><a class="btn lux solid" href="{VALUE_URL}">What's my home worth?</a><a class="btn lux" href="{BUY_URL}">Find me a home</a><a class="btn lux" href="tel:{TEL}">Call {PHONE}</a></div>
</div></section>"""


def proof_band(heading="Recent results", kick="Track record", skip=()):
    cards = "".join(f'<a class="pf-c" href="{PROPS[k]["page"]}"><img src="/img/{img}" alt="{e(addr)}" loading="lazy" width="960" height="720">'
                    f'<span class="pf-t"><small>{e(addr)}</small><b>{e(big)}</b><span>{e(line)}</span><i>See how &rarr;</i></span></a>' for k, img, addr, big, line in PROOF if k not in skip)
    return f"""<section class="band pf-band"><div class="wrap">
<div class="lux-head"><p class="kick">{e(kick)}</p><h2>{e(heading)}</h2></div>
<div class="pf-grid">{cards}</div></div></section>"""


def lead_band(heading="Let's get you a number, or a home", sub="You'll hear back today.", first="value", area="", addr_ph="", kick="Free, no obligation", rating=False):
    tabs = [("v", "What's my home worth?"), ("b", "Find me a home")]
    if first == "buy":
        tabs = tabs[::-1]
    sel = tabs[0][0]
    btns = "".join(f'<button type="button" role="tab" data-tab="{k}" aria-selected="{str(k == sel).lower()}">{e(t)}</button>' for k, t in tabs)
    a_ = f' data-area="{e(area)}"' if area else ""
    ph = f' data-addrph="{e(addr_ph)}"' if addr_ph else ""
    panels = (f'<div data-panel="v"{"" if sel == "v" else " hidden"}><div class="lflow" data-flow="value"{ph}></div></div>'
              f'<div data-panel="b"{"" if sel == "b" else " hidden"}><div class="lflow" data-flow="buy"{a_}></div></div>')
    gets = "".join(f"<li>{x}</li>" for x in (
        "What your home would sell for, and what you'd keep",
        "Homes before they go public",
        "Financing that fits how you earn"))
    return f"""<section class="band lead-band" id="contact"><div class="wrap lb-grid">
<div class="lb-copy lb-head">
<p class="kick">{e(kick)}</p><h2>{e(heading)}</h2><p class="lb-sub">{e(sub)}</p>
</div>
<div class="lb-copy lb-more">
<ul class="lb-get">{gets}</ul>
<div class="lb-me"><span class="lb-stack"><img src="/img/nate-sm3.jpg" alt="" width="64" height="80" loading="lazy"><img src="/img/nate-sm2.jpg" alt="" width="64" height="80" loading="lazy"><img src="/img/nate-sm.jpg" alt="Nathaniel Grivas" width="64" height="80" loading="lazy"></span><div><b>Nathaniel Grivas</b><span>REALTOR&reg; &middot; The Brodsky Group at Compass</span>{(f'<a href="{GBP_URL}" target="_blank" rel="noopener">{stars()} 5.0 on Google</a>') if rating else ''}</div></div>
<div class="lb-quick"><a class="btn" href="tel:{TEL}">{ICONS['call']}Call {PHONE}</a><a class="btn" href="sms:{TEL}">{ICONS['text']}Text Nathaniel</a></div>
</div>
<div class="lb-card" data-tabs id="lead">
<div class="lb-tabs" role="tablist">{btns}</div>
{panels}
<noscript><p>Call or text {PHONE}, or email {EMAIL}.</p></noscript>
</div></div></section>"""


def cta_strip(t, s_, area="", sell_label="What's my home worth?", buy_label="Find me a home"):
    return (f'<aside class="cta-strip"><div class="wrap cs-in"><div><b>{e(t)}</b><span>{e(s_)}</span></div>'
            f'<div class="cs-b"><a class="btn solid" href="#lead" data-tabgo="v">{e(sell_label)}</a><a class="btn" href="#lead" data-tabgo="b">{e(buy_label)}</a></div></div></aside>')


VALUE_FAQ = [
    ("How is this different from a Zestimate?", "Nathaniel builds your number by hand from the most recent sales near you, then adjusts for what algorithms can't see: your upgrades, your condition, your lot and your street. You get a range and the sales behind it."),
    ("Does it cost anything?", "No. The valuation is free, and you're under no obligation to list with him."),
    ("How fast will I get it?", "Within 24 hours, usually the same day. Call or text 310-269-5541 if you need it sooner."),
    ("Will the valuation show what I'd walk away with?", "Yes. Nathaniel includes an estimate of your net after transfer taxes, Measure ULA where it applies, and typical selling costs."),
    ("My home needs work, has tenants or has additions without permits. Can it still be valued?", "Yes. Share what's going on and Nathaniel will price it as it stands, plus what it could sell for if you fixed the few things that pay off."),
    ("Can I sell without putting my home on the open market?", "Yes. Compass Private Exclusives and The Brodsky Group's buyer network let you sell quietly to qualified buyers first, and still test the open market later if you want."),
    ("Which areas do you value?", "West LA, Beverly Hills, the coast from Westchester to Malibu, Hollywood, Silver Lake, Los Feliz and the San Fernando Valley."),
]

BUY_FAQ = [
    ("Can Nathaniel really get me off-market homes?", "Yes. Compass Private Exclusives and coming-soon listings, plus The Brodsky Group's off-market list, go to Nathaniel's buyers before the public. Many of the best homes trade there first."),
    ("I'm self-employed. Can I still get pre-approved?", "Yes. Nathaniel works with lenders who use bank statements instead of tax returns, DSCR loans for investors and other non-traditional programs."),
    ("What is seller financing, and can I use it?", "The seller carries the loan instead of a bank. Nathaniel closed 616 N Fuller Ave this way. It works on the right property with the right seller, and he knows how to ask."),
    ("Does it cost me anything to work with Nathaniel as a buyer?", "His compensation is set in a written buyer agreement before any tour, and it's often paid by the seller. He'll walk you through it before anything is signed."),
    ("How fast will I hear back?", "Today. Call or text 310-269-5541 if you want to talk now."),
]


def lp_shell(path, active, kick, h1, lede, checks, flow, proof_k, faq, faq_t, title, desc, after_hero=""):
    li = "".join(f"<li>{e(c)}</li>" for c in checks)
    body = f"""{nav(path, active)}
<main class="lp">
<section class="lp-hero"><div class="wrap lp-grid">
<div class="lp-head">
<p class="kick">{e(kick)}</p>
<h1>{e(h1)}</h1>
<p class="lp-lede">{e(lede)}</p>
</div>
<div class="lp-card" id="lead"><div class="lflow" data-flow="{flow}"></div></div>
<div class="lp-more">
<ul class="lp-checks">{li}</ul>
{trust_row("lp-trust")}
</div>
</div></section>
{after_hero}
{proof_band("Recent results", "Track record")}
{reviews_band(True, "What clients say")}
{v8.faq_html(faq, faq_t)}
<section class="band lp-end"><div class="wrap lp-end-in"><h2>Ready when you are</h2><p>One minute here, or one call to {PHONE}.</p>
<div class="lh-cta"><a class="btn lux solid" href="#lead">{"Get my home value" if flow == "value" else "Start my search"}</a><a class="btn lux" href="tel:{TEL}">Call {PHONE}</a></div></div></section>
</main>
{foot(path)}"""
    svc = {"@context": "https://schema.org", "@type": "Service", "name": title.split(" | ")[0], "provider": {"@id": SITE + "/#nathaniel"},
           "areaServed": "Los Angeles, CA", "description": desc, "url": SITE + path, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
    return head(title, desc, path, ld(svc) + ld(v8.faq_ld(faq)) + ld(crumbs_ld([("Home", "/"), (h1, path)]))) + body


HOW_VALUE = [("Confirm your home", "Type the address. Nathaniel pulls the county record for beds, baths, square feet and lot, and you just confirm it."),
             ("He pulls the sales by hand", "Recent sales and pendings on your street, adjusted for your upgrades and lot."),
             ("You get your number and a plan", "A value range, your estimated net, and what to fix or skip. Within 24 hours.")]


def method_band():
    pts = [("value", "Every recent sale, adjusted by hand",
            "Each sale, pending and listing near you, adjusted for size, lot, condition, upgrades and the exact block."),
           ("pin", "Measured block by block",
            "In LA, one street can change the price. Your home is compared to the pocket it sits in."),
           ("build", "The land counts too",
            "Lot size, zoning and ADU room. On some lots the land is the value, and that changes who you sell to."),
           ("up", "The market sets the strategy",
            "Days on market, sale-to-list and new supply decide the list price and how to launch.")]
    cards = "".join(f'<div class="mth-c"><span class="mth-i" aria-hidden="true">{ICONS.get(ic, ICONS["home"])}</span><h3>{e(t)}</h3><p>{e(d)}</p></div>' for ic, t, d in pts)
    return f"""<section class="band mth-band"><div class="wrap">
<div class="lux-head"><p class="kick">The method</p><h2>A data-driven price, checked by a local</h2><p class="res-sub">The data does the heavy lifting. A local reads what the data misses.</p></div>
<div class="mth-grid">{cards}</div>
<p class="mth-mk"><a class="btn lux" href="/market-temperature/">See this week's Market Temperature &rarr;</a></p>
</div></section>"""


def how_band(steps, heading):
    items = "".join(f'<li><span>{i + 1}</span><b>{e(t)}</b><p>{e(d)}</p></li>' for i, (t, d) in enumerate(steps))
    return f'<section class="band how-band"><div class="wrap"><div class="lux-head"><p class="kick">How it works</p><h2>{e(heading)}</h2></div><ol class="how">{items}</ol></div></section>'


MARKET_URL = "/market-temperature/"


def page_market():
    path = MARKET_URL
    M = json.loads((pathlib.Path(__file__).parent / "market" / "latest.json").read_text())
    H = json.loads((pathlib.Path(__file__).parent / "market" / "history.json").read_text())
    wk = datetime.date.fromisoformat(M["week"])
    wtxt = wk.strftime("%B %-d, %Y")
    rg = M["regions"]
    tot_a = sum(r["active"] for r in rg); tot_c = sum(r["cut"] for r in rg)
    share = lambda r: 100.0 * r["cut"] / r["active"] if r["active"] else 0
    R = M["rate"]; C = M["county"]
    d_rate = R["v"] - R["prev"]
    def card(k, v, s_):
        return f'<div class="mt-k"><span>{e(k)}</span><b>{v}</b><small>{s_}</small></div>'
    cards = (card("30-year fixed rate", f'{R["v"]:.2f}%', f'{"Up" if d_rate > 0 else "Down" if d_rate < 0 else "Flat"} {abs(d_rate):.2f} pts on the week &middot; {R["yago"]:.2f}% a year ago')
             + card("Homes for sale", f'{tot_a:,}', "Across the 40 neighborhoods covered here")
             + card("Listings with a price cut", f'{100.0 * tot_c / tot_a:.1f}%', f'{tot_c:,} of {tot_a:,} active listings')
             + card(f'LA County price, {C["month"].split()[0]}', f'${C["price"]:,}', f'{C["price_yoy"]:+.1f}% year over year')
             + card(f'LA County sales, {C["month"].split()[0]}', f'{C["sales_yoy"]:+.1f}%', "Closed sales, year over year"))
    mx = max(share(r) for r in rg) or 1
    rows = "".join(
        f'<tr><th scope="row"><a href="/neighborhoods/#{slug(r["r"])}">{e(r["r"])}</a></th><td>{r["active"]:,}</td><td>{r["cut"]:,}</td>'
        f'<td class="mt-bar"><span style="width:{100 * share(r) / mx:.0f}%"></span><b>{share(r):.1f}%</b></td></tr>'
        for r in sorted(rg, key=share))
    prev = H[-2] if len(H) > 1 else None
    wow = ""
    if prev:
        pa = sum(r["active"] for r in prev["regions"])
        wow = f'<p class="mt-note">Week over week: homes for sale {"up" if tot_a >= pa else "down"} {abs(tot_a - pa):,} from {pa:,} on {e(prev["week"])}.</p>'
    take = "".join(f"<li>{e(x)}</li>" for x in M["take"])
    hist = "".join(f'<tr><td>{e(h["week"])}</td><td>{h["rate"]:.2f}%</td><td>{sum(r["active"] for r in h["regions"]):,}</td><td>{100.0 * sum(r["cut"] for r in h["regions"]) / max(1, sum(r["active"] for r in h["regions"])):.1f}%</td></tr>' for h in reversed(H[:-1]))
    histbox = (f'<div><p class="kick">Week by week</p><h2>Earlier weeks</h2>'
               f'<table class="mt-t mt-h"><thead><tr><th>Week</th><th>30-year rate</th><th>For sale</th><th>Share reduced</th></tr></thead><tbody>{hist}</tbody></table></div>') if hist else ""
    howcls = "mt-two" if hist else "mt-one"
    body = f"""{nav(path, "market")}
<main>
<section class="band mt-hero"><div class="wrap">
<p class="eyebrow">Week of {e(wtxt)} &middot; Updated weekly</p>
<h1 class="h1">Market Temperature</h1>
<p class="lede">The Los Angeles market, measured every week. Just the numbers.</p>
<div class="mt-cards">{cards}</div>
</div></section>
<section class="band" style="padding-top:0"><div class="wrap mt-two">
<div class="mt-take"><p class="kick">This week</p><h2>What the data shows</h2><ul>{take}</ul>{wow}</div>
<div class="mt-reg"><p class="kick">By area</p><h2>Price cuts by region</h2>
<p class="mt-sub">Active listings and the share showing a price reduction. A lower share means sellers are holding price; a higher share means more of them are adjusting.</p>
<table class="mt-t"><thead><tr><th>Region</th><th>For sale</th><th>Reduced</th><th>Share reduced</th></tr></thead><tbody>{rows}</tbody></table></div>
</div></section>
<section class="band" style="padding-top:0"><div class="wrap {"mt-two" if hist else "mt-one"}">
{histbox}
<div class="mt-how"><p class="kick">How it is measured</p><h2>Sources and method</h2>
<p><b>Listings:</b> {e(M["listings_src"])}, counted by region across the 40 neighborhoods on this site. "Reduced" counts active listings Zillow flags as price reduced.</p>
<p><b>Mortgage rates:</b> <a href="{R["url"]}" rel="noopener">{e(R["src"])}</a>, latest weekly survey as of {e(R["asof"])}.</p>
<p><b>County prices and sales:</b> <a href="{C["url"]}" rel="noopener">{e(C["src"])}</a>, {e(C["month"])}, existing single-family homes.</p>
<p>Region counts use public listing data, so they can differ from MLS totals. Nathaniel can run any single neighborhood, pocket or price band from the MLS on request.</p></div>
</div></section>
{nl_band()}
<section class="band mt-cta"><div class="wrap"><div class="lux-head"><p class="kick">What it means for you</p><h2>The market sets the strategy</h2><p class="res-sub">Get a number built on this week's data.</p></div>
<div class="cta-row" style="justify-content:center"><a class="btn lux solid" href="{VALUE_URL}">Get a free home valuation</a><a class="btn lux" href="{BUY_URL}">Start a home search</a><a class="btn lux" href="tel:{TEL}">Call {PHONE}</a></div></div></section>
</main>
{foot(path)}"""
    desc = (f"The LA housing market, week of {wtxt}: {tot_a:,} homes for sale, {100.0 * tot_c / tot_a:.1f}% with a price cut, "
            f"30-year rate {R['v']:.2f}%. Updated weekly by Nathaniel Grivas.")
    data_ld = {"@context": "https://schema.org", "@type": "Dataset", "name": "Los Angeles Market Temperature", "description": desc,
               "url": SITE + path, "temporalCoverage": M["week"], "creator": {"@id": SITE + "/#nathaniel"},
               "variableMeasured": ["Active listings by region", "Share of listings with a price reduction", "30-year fixed mortgage rate", "Los Angeles County median price"],
               "dateModified": M["week"], "isAccessibleForFree": True, "spatialCoverage": {"@type": "Place", "name": "Los Angeles, CA"},
               "license": SITE + "/privacy/", "publisher": {"@id": SITE + "/#nathaniel"}}
    return head(f"Market Temperature: LA Housing Market, {wtxt}", desc, path, ld(data_ld)) + body


def market_teaser():
    try:
        M = json.loads((pathlib.Path(__file__).parent / "market" / "latest.json").read_text())
    except Exception:
        return ""
    rg = M["regions"]; a = sum(x["active"] for x in rg); c = sum(x["cut"] for x in rg)
    wk = datetime.date.fromisoformat(M["week"]).strftime("%b %-d")
    return f"""<section class="band mt-tease"><div class="wrap"><div class="mt-tease-in">
<div><p class="kick">Market Temperature &middot; {e(wk)}</p><h2>The LA market this week</h2></div>
<dl><div><dt>30-year rate</dt><dd>{M["rate"]["v"]:.2f}%</dd></div><div><dt>Homes for sale</dt><dd>{a:,}</dd></div><div><dt>With a price cut</dt><dd>{100.0 * c / a:.1f}%</dd></div></dl>
<a class="btn lux" href="{MARKET_URL}">See the full read &rarr;</a></div></div></section>"""


def page_value():
    return lp_shell(VALUE_URL, "value", "Los Angeles", "Free Home Valuation",
                    "Your number within 24 hours, built from the sales on your street and this week's market.",
                    ["A value range, with the sales behind it", "What you'd keep after taxes and costs",
                     "The option to sell quietly, off-market"],
                    "value", "lanark", VALUE_FAQ, "Home value questions",
                    "Free Home Valuation in Los Angeles | Nathaniel Grivas",
                    "A free home valuation built by hand from recent sales on your street, plus what you would net. Nathaniel Grivas, The Brodsky Group at Compass Beverly Hills.",
                    method_band() + how_band(HOW_VALUE, "Your number in three steps"))


def page_buy():
    return lp_shell(BUY_URL, "buy", "Buying in Los Angeles", "See it before it hits Zillow",
                    "Tell Nathaniel what you want. He'll send what fits, including homes that never go public, and the lender who can get you there.",
                    ["New matches the day they list", "Private and off-market homes", "Lenders for every kind of income"],
                    "buy", "hartland", BUY_FAQ, "Buying questions",
                    "Buy a Home in Los Angeles: Off-Market & Creative Financing",
                    "Off-market and coming-soon homes in West LA, Beverly Hills and the Valley, with lenders for self-employed buyers and creative financing. Nathaniel Grivas.")



# ---------------------------------------------------------------- ad landing pages
# One page per Google Search ad group, so every click lands on exactly what the ad promised.
# The lead card sits right under the headline on phones and asks two or three taps before contact.
def lp2(path, active, kick, h1, lede, checks, flow, faq, faq_t, title, desc, after_hero="", proof=(), end_btn="Get started", mid=""):
    li = "".join(f"<li>{e(c)}</li>" for c in checks)
    skip = tuple(k for k, *_ in PROOF if k not in proof)
    pb = proof_band("Recent results", "Track record", skip=skip) if proof else ""
    body = f"""{nav(path, active)}
<main class="lp">
<section class="lp-hero"><div class="wrap lp-grid">
<div class="lp-head">
<p class="kick">{e(kick)}</p>
<h1>{e(h1)}</h1>
<p class="lp-lede">{e(lede)}</p>
</div>
<div class="lp-card" id="lead"><div class="lflow" data-flow="{flow}"></div></div>
<div class="lp-more">
<ul class="lp-checks">{li}</ul>
{trust_row("lp-trust")}
</div>
</div></section>
{after_hero}
{pb}
{mid}
{reviews_band(True, "What clients say")}
{v8.faq_html(faq, faq_t)}
<section class="band lp-end"><div class="wrap lp-end-in"><h2>Ready when you are</h2><p>One minute here, or one call to {PHONE}.</p>
<div class="lh-cta"><a class="btn lux solid" href="#lead">{e(end_btn)}</a><a class="btn lux" href="tel:{TEL}">Call {PHONE}</a></div></div></section>
</main>
{foot(path)}"""
    svc = {"@context": "https://schema.org", "@type": "Service", "name": title.split(" | ")[0], "provider": {"@id": SITE + "/#nathaniel"},
           "areaServed": "Los Angeles, CA", "description": desc, "url": SITE + path, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
    return head(title, desc, path, ld(svc) + ld(v8.faq_ld(faq)) + ld(crumbs_ld([("Home", "/"), (h1, path)]))) + body


def film_band(kick, heading, sub):
    f = FEATURED["evans"]
    return (f'<section class="band lux-band featured"><div class="wrap"><div class="lux-head"><p class="kick">{e(kick)}</p><h2>{e(heading)}</h2><p class="res-sub">{e(sub)}</p></div>'
            f'<div class="feat-grid" style="grid-template-columns:minmax(0,1fr);max-width:980px;margin:0 auto"><div class="feat-a">{film_evans()}<div class="fh-cap"><span class="fh-st live">{e(f["status"])} &middot; {e(f["price"])}</span>'
            f'<h3><a href="{PROPS["evans"]["page"]}">{e(f["title"])}</a></h3><p>Los Feliz, with Or Brodsky</p><div class="fh-links"><a href="{PROPS["evans"]["page"]}">See the home &rarr;</a></div></div></div></div></div></section>')


def links_band(kick, heading, items):
    cards = "".join(f'<a class="res-c" href="{h}" style="text-decoration:none;color:inherit"><span class="res-i" aria-hidden="true">{ICONS.get(ic, ICONS["home"])}</span><h3>{e(t)}</h3><p>{e(d)}</p></a>' for ic, t, d, h in items)
    return f'<section class="band res-band"><div class="wrap"><div class="lux-head"><p class="kick">{e(kick)}</p><h2>{e(heading)}</h2></div><div class="res-grid">{cards}</div></div></section>'


AD_LPS = {
    "/sell-to-a-builder/": dict(
        active="value", flow="lot", kick="Sell to a builder", h1="What's your lot worth to a builder?",
        lede="Your property priced as land: lot size, zoning and ADU room, from what builders are paying now. Free, within 24 hours.",
        checks=["Priced as land, from recent builder purchases", "Zoning, lot size and ADU room checked", "Marketed to the builders who pay the most"],
        proof=("lanark",), end_btn="Get my lot value",
        how=[("Send the address", "The county record fills in lot size and zoning."),
             ("He prices it as land", "From what builders paid for similar lots nearby, and what can be built."),
             ("You get a number and a buyer list", "Your lot value, what you would keep, and the builders likely to pay most. Within 24 hours.")],
        faq=[("Why would a builder pay more than a regular buyer?", "When the house is dated or small for its lot, the land is the value. A builder prices what can be built, not what is there now, so the right lot can sell for more to a builder than to a buyer who wants to move in."),
             ("Do I need to fix anything before selling to a builder?", "Usually not. Builders buy as is. Nathaniel will tell you if a small step, like clearing the lot or ordering a survey, would raise what you get."),
             ("How does Nathaniel reach the builders?", "He markets the property to builders and developers directly as a land play, alongside The Brodsky Group's buyer network at Compass. On 18748 Lanark St in Reseda, that brought 7 offers in 9 days and a sale 15.6% over asking."),
             ("Does it cost anything to get my lot value?", "No. The lot value is free, with no obligation to list.")],
        faq_t="Selling to a builder",
        links_k="By neighborhood", links_h="Selling to a builder, neighborhood by neighborhood",
        links=[("home", "Mar Vista", "R1 Variation Zone rules on post-war flat lots.", "/sell-to-a-builder/mar-vista/"),
               ("home", "Cheviot Hills", "1930s and 1940s houses on larger lots.", "/sell-to-a-builder/cheviot-hills/"),
               ("split", "Beverly Grove", "Duplexes and single-family streets with their own size limits.", "/sell-to-a-builder/beverly-grove/"),
               ("build", "Sherman Oaks", "Flat lots north of Ventura, hillside rules south of it.", "/sell-to-a-builder/sherman-oaks/"),
               ("build", "Encino", "Large flat lots, hillside estates and the Mulholland plan.", "/sell-to-a-builder/encino/"),
               ("map", "Venice", "Small lots and Coastal Zone permits.", "/sell-to-a-builder/venice/"),
               ("map", "Pacific Palisades", "Fire lots: selling and rebuilding side by side.", "/palisades-lot-value/")],
        title="Sell Your Lot or Teardown to a Builder in Los Angeles",
        desc="Find out what your lot or teardown is worth to a builder. Priced as land from recent builder sales, with zoning and ADU room checked. Free, within 24 hours."),
    "/inherited-home/": dict(
        active="value", flow="estate", kick="Inherited, trust and probate homes", h1="Selling an inherited home in LA",
        lede="A clear value, what each owner would keep, and one person who keeps every heir informed. Free, within 24 hours.",
        checks=["A value from the sales on that street", "What each owner would keep after costs", "Attorneys and tax pros brought in when you need them"],
        proof=("lanark",), end_btn="Get the value and a plan",
        how=[("Send the address", "Tell Nathaniel whether it is inherited, in a trust or in probate."),
             ("He builds the numbers", "A value from the sales on that street, and what each owner would keep."),
             ("Everyone gets the same plan", "Sell as is or prepare it first, with timing that fits the trust or the court.")],
        faq=[("Can we sell before probate is finished?", "It depends on how the property is held. A home in a living trust can usually be sold by the trustee without probate. A home in probate is sold with the court process in mind. Nathaniel works alongside your attorney so the timing lines up."),
             ("What if the heirs don't agree?", "Nathaniel gives every owner the same numbers: the value, the costs and what each person keeps. Clear numbers settle most of it. If one heir wants to buy out the others, he can price that too."),
             ("Do we need to clear out or fix up the house first?", "No. You can sell as is, or fix only what pays off. He'll show you both numbers."),
             ("How are taxes handled on an inherited home?", "Inherited property often gets a stepped-up tax basis, which can change what you owe when you sell. Nathaniel is not a tax advisor, so he'll connect you with a CPA to confirm it for your situation.")],
        faq_t="Inherited home questions",
        title="Sell an Inherited, Trust or Probate Home in Los Angeles | Nathaniel Grivas",
        desc="Selling an inherited, trust or probate home in Los Angeles. A free value, what each owner would keep, and a clear plan. Nathaniel Grivas at Compass."),
    "/palisades-lot-value/": dict(
        active="value", flow="palisades", kick="Pacific Palisades", h1="What's your Palisades lot worth now?",
        lede="Your lot priced from recent Palisades lot sales, and what you would keep if you sold versus rebuilt. Free, within 24 hours.",
        checks=["Priced from recent Palisades lot sales", "Selling and rebuilding, side by side", "Sell quietly, off-market, if you prefer"],
        proof=(), end_btn="Get my lot value",
        how=[("Send the address", "The county record fills in lot size and zoning."),
             ("He prices the lot", "From recent Palisades lot sales and who is buying now."),
             ("You see both paths", "What you would keep if you sold, and where you would stand if you rebuilt. Within 24 hours.")],
        faq=[("Should I sell my lot or rebuild?", "It depends on your insurance, your rebuild cost and how long you can wait. Nathaniel lays out both: what the lot sells for today, and what you would have after rebuilding, so you decide with real numbers."),
             ("Who is buying Palisades lots?", "Builders, developers and buyers who want to build their own home. Nathaniel works with all three through The Brodsky Group at Compass."),
             ("Can I sell without listing it publicly?", "Yes. Compass Private Exclusives lets you offer the lot quietly to qualified buyers first, and still go to the open market later."),
             ("Does it cost anything?", "No. The lot value is free, with no obligation.")],
        faq_t="Palisades lot questions",
        title="Pacific Palisades Lot Value: Sell or Rebuild? | Nathaniel Grivas",
        desc="What is your Pacific Palisades lot worth now? A free value from recent Palisades lot sales, with selling and rebuilding side by side. Nathaniel Grivas at Compass."),
    "/luxury/": dict(
        active="value", flow="value", kick="Beverly Hills to Malibu", h1="Your home, launched like a product",
        lede="Pricing, film, photography and a launch built around the buyers most likely to pay, with The Brodsky Group at Compass Beverly Hills.",
        checks=["$100M+ in annual team sales", "A film and photography for every listing", "Compass Private Exclusives when privacy matters"],
        proof=(), end_btn="Get my home value", film=True,
        faq=[("How do you market a luxury home?", "Every listing gets pricing from the latest sales, a film, photography and a launch plan aimed at the buyers most likely to pay, through Compass and The Brodsky Group's network."),
             ("Can I sell privately?", "Yes. Compass Private Exclusives lets you sell quietly to qualified buyers before, or instead of, a public listing."),
             ("What does it cost to list?", "Compensation is agreed in writing before you list. Nathaniel walks you through it and the full marketing plan up front."),
             ("Which areas do you cover?", "Beverly Hills, Bel Air, Brentwood, Santa Monica, Malibu, the Hollywood Hills, Los Feliz and the Valley.")],
        faq_t="Selling a luxury home",
        title="Luxury Real Estate Agent in Beverly Hills | Nathaniel Grivas",
        desc="Sell your luxury home with Nathaniel Grivas of The Brodsky Group at Compass Beverly Hills: pricing, film, photography and private sales. $100M+ in annual team sales."),
    "/off-market/": dict(
        active="buy", flow="offmarket", kick="Off-market homes", h1="The homes that never hit Zillow",
        lede="Compass Private Exclusives, coming-soon homes and The Brodsky Group's off-market list, sent to you as they come up. Free.",
        checks=["Private Exclusives and coming-soon homes", "New matches the day they come up", "Strong offers and sharp negotiation"],
        proof=("hartland",), end_btn="Get the off-market list",
        faq=[("What are Compass Private Exclusives?", "Homes that Compass agents market privately before, or instead of, a public listing. Buyers working with a Compass agent can see them first."),
             ("Is it really off-market, or just early?", "Both. Some homes sell privately and never list. Others go public later, and you see them first."),
             ("How fast will I see new homes?", "The day they come up. Nathaniel sends matches as soon as he hears about them."),
             ("Does it cost me anything as a buyer?", "Nathaniel's compensation is set in a written buyer agreement before any tour, and it's often paid by the seller. He'll walk you through it first.")],
        faq_t="Off-market questions",
        title="Off-Market Homes in Los Angeles | Nathaniel Grivas",
        desc="Get Compass Private Exclusives, coming-soon homes and The Brodsky Group's off-market list in Los Angeles, sent to you as they come up. Free."),
    "/creative-financing/": dict(
        active="buy", flow="creative", kick="Creative financing", h1="Buy with terms that fit how you earn",
        lede="Seller financing, bank-statement and DSCR loans, and 1031 exchanges, structured so both sides are protected.",
        checks=["Closed a $3.275M Fairfax home on seller financing", "Lenders for self-employed buyers and investors", "Structured to protect buyer and seller"],
        proof=("fuller",), end_btn="Show me what fits",
        faq=[("What is seller financing?", "The seller carries the loan instead of a bank. You pay the seller monthly, and the loan is secured by a recorded deed of trust, the same way a bank loan is."),
             ("Will any seller agree to it?", "Not every seller. It fits owners with little or no loan who want monthly income. Nathaniel knows how to find them and how to ask."),
             ("I'm self-employed. Can I still buy?", "Yes. Nathaniel works with lenders who qualify you on bank statements instead of tax returns."),
             ("How does a 1031 exchange work?", "You sell an investment property and buy another, deferring the capital gains tax. You have 45 days to identify the replacement and 180 days to close. Nathaniel works with your qualified intermediary to hit both dates.")],
        faq_t="Creative financing questions",
        strip=("Selling, and open to carrying the loan?", "How owners carry the loan, how they are protected, and the terms to settle first.", "Seller financing for owners", "/sell-with-seller-financing/"),
        title="Seller Financing Homes in Los Angeles | Nathaniel Grivas",
        desc="Buy in Los Angeles with seller financing, bank-statement or DSCR loans, or a 1031 exchange. Nathaniel Grivas closed a $3.275M Fairfax home on seller financing."),
    "/invest/": dict(
        active="buy", flow="invest", kick="Investment property", h1="Income property in LA, underwritten first",
        lede="Duplexes to fourplexes, value-add homes and ADU plays, with rents and rent rules checked before you tour.",
        checks=["Rents, expenses and rent control checked first", "Off-market deals when they come up", "DSCR lenders and 1031 timelines handled"],
        proof=("hartland",), end_btn="Get the deal list",
        faq=[("Is the property rent controlled?", "It depends on the city and the building. In the City of Los Angeles, most apartments built before October 1978 fall under the Rent Stabilization Ordinance, and California's statewide cap covers many other rentals. Nathaniel checks every property before you offer."),
             ("Can I add ADUs?", "Often, yes. California allows ADUs on most residential lots, and many LA lots fit more than one. Nathaniel checks zoning and lot size before you write an offer."),
             ("What is a DSCR loan?", "A loan approved on the property's rent instead of your personal income. Common for investors who own several properties."),
             ("Can you find off-market deals?", "Yes. Owners often sell quietly to investors. Nathaniel sends those first.")],
        faq_t="Investor questions",
        title="Investment Property in Los Angeles | Nathaniel Grivas",
        desc="Income property in Los Angeles: duplexes to fourplexes, value-add and ADU plays, with rents and rent control checked first. Off-market deals and DSCR lenders."),
    "/build/": dict(
        active="buy", flow="build", kick="Lots and teardowns", h1="Lots and teardowns, checked before you offer",
        lede="Zoning, lot size, slope and ADU room checked first, with exit comps on every deal. Off-market when they come up.",
        checks=["Zoning, size and ADU room checked first", "Exit comps on every lot", "Off-market land and builder deals"],
        proof=("lanark", "hartland"), end_btn="Get the lot list",
        faq=[("How do you check what can be built?", "Nathaniel pulls zoning, lot size and slope from county and city records, flags hillside and coastal rules, and checks ADU and SB 9 options before you write an offer."),
             ("What is SB 9?", "A California law that lets many single-family lots add a second home or split into two lots, with limits. Not every lot qualifies, so it's checked lot by lot."),
             ("Do you have off-market lots?", "Yes. Owners often sell to builders quietly. Nathaniel sends those first."),
             ("Can you sell what I build?", "Yes. He prices the exit up front and markets the finished homes.")],
        faq_t="Builder questions",
        title="Lots and Teardowns for Sale in Los Angeles for Builders | Nathaniel Grivas",
        desc="Lots and teardowns in Los Angeles for builders, with zoning, size and ADU room checked and exit comps on every deal. Off-market land sent first."),
    "/moving-to-los-angeles/": dict(
        active="explore", flow="move", kick="Moving to Los Angeles", h1="Moving to LA? Start with the right neighborhood",
        lede="The neighborhoods that fit how you live, what homes cost there, and tours on your schedule, in person or on video.",
        checks=["Guides to 40 LA neighborhoods", "Buy or lease, your call", "Video tours before you fly in"],
        proof=(), end_btn="Get my LA plan",
        links=[("map", "40 neighborhood guides", "The market, the streets and the places locals go.", "/neighborhoods/"),
               ("quiz", "Find your place in LA", "A one-minute quiz that matches you to neighborhoods.", "/tools/neighborhood-quiz/"),
               ("scale", "Rent vs. buy", "Run your numbers and see when buying pulls ahead.", "/tools/rent-vs-buy/")],
        faq=[("Which LA neighborhood is right for me?", "It depends on where you will work, how you spend your weekends and your budget. Take the neighborhood quiz, or tell Nathaniel how you live and he'll narrow it to a few."),
             ("Should I lease first or buy right away?", "Leasing first lets you learn the city. Buying right away can make sense if you know the area. Run your numbers with the rent vs. buy calculator, or ask Nathaniel."),
             ("Can I tour homes before I move?", "Yes. Nathaniel does live video tours so you can shortlist homes before you fly in."),
             ("Does it cost anything?", "Getting your LA plan is free. If you buy, Nathaniel's compensation is agreed in writing before any tour.")],
        faq_t="Moving to LA questions",
        title="Moving to Los Angeles: Find Your Neighborhood | Nathaniel Grivas",
        desc="Moving to Los Angeles? Find the neighborhood that fits how you live, see what homes cost, and tour on your schedule with Nathaniel Grivas at Compass."),
}


def page_adlp(path):
    c = AD_LPS[path]
    after = how_band(c["how"], "How it works") if c.get("how") else ""
    if c.get("film"):
        after = film_band("Watch a launch", "How a listing is launched", "3721 Evans St W in Los Feliz, launched with a film, photography and a broker's preview.") + after
    if c.get("links"):
        after = links_band(c.get("links_k", "Plan the move"), c.get("links_h", "Everything to pick your spot"), c["links"]) + after
    if c.get("strip"):
        after = after + link_strip(*c["strip"])
    return lp2(path, c["active"], c["kick"], c["h1"], c["lede"], c["checks"], c["flow"], c["faq"], c["faq_t"], c["title"], c["desc"],
               after_hero=after, proof=c.get("proof", ()), end_btn=c["end_btn"])


# ---------------------------------------------------------------- hire-intent pages (Dec 27, 2026)
# Pages for owners ready to act: seller financing, selling before foreclosure, West LA, and teardowns by neighborhood.
# Every fact on these pages is sourced; the sources sit at the foot of each article band.
def art_band(kick, heading, html, sources=()):
    src = ""
    if sources:
        src = '<p class="muted art-src">Sources: ' + ", ".join(f'<a href="{u}" rel="noopener" target="_blank">{e(t)}</a>' for t, u in sources) + "</p>"
    return (f'<section class="band article lp-art"><div class="wrap narrow"><p class="kick">{e(kick)}</p><h2 class="h2">{e(heading)}</h2>'
            f'<div class="body">{html}{src}</div></div></section>')


ULA_LINE = ("The City of Los Angeles charges a 0.45% transfer tax on every sale, and LA County adds 0.11%. Measure ULA adds 4% of the full price on sales above $5.4 million "
            "and 5.5% at $10.9 million and up, for sales closing July 1, 2026 or later. The thresholds adjust every July 1.")
SRC_ZIMAS = ("ZIMAS parcel map", "https://zimas.lacity.org/")
SRC_R1V = ("LA Conservancy on the 2017 R1 Variation Zones", "https://www.laconservancy.org/recode-r1-single-family-variation-zones")
SRC_SFR = ("LA City Planning single-family rules Q&amp;A", "https://planning.lacity.gov/ordinances/docs/R1VariationZones/FinalQA.pdf")
SRC_MULH = ("Mulholland Scenic Parkway Specific Plan handout", "https://planning.lacity.gov/odocument/8c9e8eee-f31a-471f-a04c-ac4fe587efcc/CP13-3618_Mulholland_SP_General_Information_Handout.pdf")

BUILDER_HOW = [("Send the address", "The county record fills in lot size and zoning."),
               ("He prices it as land", "From what builders paid for similar lots nearby, and what the zoning lets them build."),
               ("You get a number and a buyer list", "Your lot value, what you would keep, and the builders likely to pay most. Within 24 hours.")]

# slug -> (name, lede, [article sections as (heading, html)], [(link text, href)], [faq], sources)
TEARDOWNS = {
    "mar-vista": ("Mar Vista",
        "Post-war houses on flat lots, an R1 Variation Zone and a steady stream of new builds. Find out what your Mar Vista lot is worth as land. Free, within 24 hours.",
        [("What builders look for in Mar Vista",
          "<p>Most of Mar Vista is post-war single-family houses on lots of about 5,000 to 7,000 square feet, with remodels, new builds and ADUs mixed in. South of Venice Boulevard the lots run smaller and new builds are common. "
          "A builder pricing a Mar Vista lot looks at its width and depth, whether it is flat, how quiet the street is, and how much house and ADU space the zoning allows.</p>"),
         ("The rules that decide what can be built",
          "<p>Mar Vista was one of the neighborhoods rezoned in March 2017 to an R1 Variation Zone. These zones set tighter, more detailed limits on bulk, lot coverage and height than standard R1, "
          "on top of the citywide single-family rules that took effect the same month. A builder prices the house it can build, so the exact zone on your parcel matters, and two lots of the same size can price differently.</p>"
          "<p>California law also allows an ADU on most single-family lots, and builders often count that space when they run their numbers. Nathaniel checks your parcel's zone on the city's ZIMAS map before he prices anything.</p>")],
        [("The Mar Vista neighborhood guide", "/neighborhoods/mar-vista/"), ("Mar Vista vs Palms", "/compare/mar-vista-vs-palms/"), ("Mar Vista vs Venice", "/compare/mar-vista-vs-venice/")],
        [("What does Mar Vista's R1 Variation Zone mean for selling to a builder?", "It sets how large and how bulky a new house can be on your lot. Builders price the house they can build, so the zone is one of the first things Nathaniel checks."),
         ("Can a builder add an ADU on a Mar Vista lot?", "On most single-family lots, yes. California law allows ADUs on single-family lots, and that extra space often adds to what a builder will pay. The details depend on the lot, so he checks yours."),
         ("Do I have to fix up the house before selling?", "No. Builders buy as is, and the house is usually coming down."),
         ("Is the lot value free?", "Yes. It is free, with no obligation to list.")],
        (SRC_R1V, SRC_SFR, SRC_ZIMAS)),
    "cheviot-hills": ("Cheviot Hills",
        "1930s and 1940s houses on larger lots, next to Century City. Find out what your Cheviot Hills or Rancho Park lot is worth as land. Free, within 24 hours.",
        [("What builders look for in Cheviot Hills",
          "<p>Cheviot Hills is curving streets of 1930s and 1940s traditional homes on larger lots and rolling terrain, next to Hillcrest Country Club. Rancho Park, next door, has smaller homes. "
          "Both see steady teardown and new-build activity, because a larger lot this close to Century City gives a builder room for a big new house.</p>"),
         ("The rules that decide what can be built",
          "<p>Single-family lots here follow the citywide limits on house size that took effect in March 2017. They cap residential floor area, and adding another 10% on a lot outside a Hillside Area now takes a public hearing. "
          "A lot on a steeper street may sit in a designated Hillside Area, where the Baseline Hillside Ordinance sets its own limits on size, height and grading. Beverlywood, next door, has its own R1 Variation Zone, so a lot near the edge gets a careful look.</p>"
          "<p>Nathaniel pulls your parcel's exact zone and any overlay from the city's ZIMAS map before he prices the lot.</p>")],
        [("The Cheviot Hills and Rancho Park guide", "/neighborhoods/cheviot-hills/"), ("Cheviot Hills vs Palms", "/compare/cheviot-hills-vs-palms/"), ("Century City vs Cheviot Hills", "/compare/century-city-vs-cheviot-hills/"), ("Cheviot Hills vs Culver City", "/compare/cheviot-hills-vs-culver-city/")],
        [("Is my Cheviot Hills house worth more as a teardown?", "Sometimes. When the house is small or dated for its lot, a builder may pay more for the land than a buyer would pay for the house. Nathaniel prices it both ways so you can compare."),
         ("Does a sloped lot change what a builder pays?", "It can. Slope adds foundation and grading cost, and a lot in a Hillside Area has different size limits. A flat, wide lot is simpler to build on."),
         ("Do I have to fix up the house before selling?", "No. Builders buy as is."),
         ("Is the lot value free?", "Yes. It is free, with no obligation to list.")],
        (SRC_SFR, SRC_R1V, SRC_ZIMAS)),
    "beverly-grove": ("Beverly Grove",
        "Spanish duplexes and single-family streets near Third Street and the Beverly Center. Find out what your Beverly Grove property is worth to a builder. Free, within 24 hours.",
        [("What builders look for in Beverly Grove",
          "<p>Beverly Grove is a mix of Spanish-style duplexes and single-family streets, close to Third Street, the Beverly Center and Cedars-Sinai. "
          "What a builder pays for an older house or duplex here depends on what can replace it: a new single-family home, or more units where the zoning allows.</p>"),
         ("The rules that decide what can be built",
          "<p>Beverly Grove's single-family streets have carried their own limits on house size for years. Parts of the neighborhood sit in the Beverly Grove Residential Floor Area District, "
          "and North Beverly Grove was rezoned in March 2017 to an R1 Variation Zone, which sets detailed limits on bulk, lot coverage and height.</p>"
          "<p>Duplexes follow different zoning. If a duplex is a rent-stabilized building with tenants, taking it off the rental market goes through the city's Ellis Act process, including relocation payments to tenants, "
          "and a builder will price that cost and time into the offer.</p>")],
        [("The Beverly Grove neighborhood guide", "/neighborhoods/beverly-grove/"), ("Beverly Grove vs Fairfax", "/compare/beverly-grove-vs-fairfax/"), ("Beverly Grove vs West Hollywood", "/compare/beverly-grove-vs-west-hollywood/")],
        [("Can I sell a Beverly Grove duplex to a builder?", "Yes. The zoning and whether tenants live there decide what a builder will pay, so Nathaniel checks both before he prices it."),
         ("What if tenants live in the duplex?", "Tenants in a rent-stabilized building have strong protections in the City of Los Angeles. Nathaniel lays out a sale with tenants in place next to a vacant sale, and a landlord-tenant attorney should confirm the tenant steps."),
         ("Do I have to fix anything before selling?", "No. Builders buy as is."),
         ("Is the value free?", "Yes. It is free, with no obligation to list.")],
        (("LA City Planning staff report on the Beverly Grove floor area district", "https://planning.lacity.gov/StaffRpt/InitialRpts/CPC-2017-4556.PDF"), SRC_R1V, SRC_ZIMAS)),
    "sherman-oaks": ("Sherman Oaks",
        "Flat lots north of Ventura and hillside lots south of it, with very different rules. Find out what your Sherman Oaks lot is worth to a builder. Free, within 24 hours.",
        [("Two kinds of lots",
          "<p>North of Ventura Boulevard, Sherman Oaks is mostly ranch homes on flat lots, along with condos and apartments. South of Ventura the land rises into the hills, with larger homes and views. "
          "Hillside land makes up about half of the Sherman Oaks, Studio City, Toluca Lake and Cahuenga Pass planning area, and the rules change when a lot crosses into it.</p>"),
         ("The rules that decide what can be built",
          "<p>A flat lot north of Ventura follows the citywide single-family rules, which usually means a simpler permit path. A lot in a designated Hillside Area falls under the Baseline Hillside Ordinance, "
          "which sets limits on house size, height and grading, and the city is folding those rules into the base zoning as part of the Southeast Valley community plan update. "
          "Lots near Mulholland Drive can also fall inside the Mulholland Scenic Parkway Specific Plan, where a project that adds more than 900 square feet goes to a design review board.</p>"
          "<p>Slope, street width and these reviews add time and cost for a builder, so two lots of the same size can sell for very different prices.</p>")],
        [("The Sherman Oaks neighborhood guide", "/neighborhoods/sherman-oaks/"), ("Encino vs Sherman Oaks", "/compare/encino-vs-sherman-oaks/"), ("Sherman Oaks vs Studio City", "/compare/sherman-oaks-vs-studio-city/")],
        [("Is my Sherman Oaks lot in a Hillside Area?", "The city's ZIMAS map shows it parcel by parcel. Nathaniel checks it, along with the Mulholland plan boundary, before he prices the lot."),
         ("Do builders prefer flat lots?", "Flat lots are usually faster and cheaper to build on, so they draw the widest group of builders. Hillside lots with views draw a smaller group that weighs the view against the extra work."),
         ("Do I have to fix up the house before selling?", "No. Builders buy as is."),
         ("Is the lot value free?", "Yes. It is free, with no obligation to list.")],
        (("LA City Planning, hillsides in the Southeast Valley", "https://planning.lacity.gov/odocument/8b79dab6-b8d9-4a1d-bc47-25f1f0452c1b/Hillside_Handout_Formatted.pdf"), SRC_MULH, SRC_ZIMAS)),
    "encino": ("Encino",
        "Large flat lots in Amestoy Estates and the Encino flats, hillside estates south of Ventura. Find out what your Encino lot is worth to a builder. Free, within 24 hours.",
        [("What builders look for in Encino",
          "<p>Amestoy Estates, north of the freeway, and the flats on Encino's west side are single-family streets on large flat lots. South of Ventura in 91436, the land rises into larger homes and estates, some gated. "
          "North of Ventura, much of the housing is condos. A large flat lot gives a builder room for a big new house with a yard and a pool, and that is what builders pay for.</p>"),
         ("The rules that decide what can be built",
          "<p>More than half of the Encino-Tarzana planning area is hillside, most of it south of Ventura Boulevard. Lots there fall under the Baseline Hillside Ordinance's limits on size, height and grading, "
          "and lots near Mulholland Drive can fall inside the Mulholland Scenic Parkway Specific Plan, which sends larger projects to a design review board. The flats follow the citywide single-family rules.</p>"
          "<p>Nathaniel checks your parcel on the city's ZIMAS map for the zone, any hillside designation and the Mulholland boundary before he prices the lot.</p>")],
        [("The Encino neighborhood guide", "/neighborhoods/encino/"), ("Encino vs Sherman Oaks", "/compare/encino-vs-sherman-oaks/"), ("Encino vs Tarzana", "/compare/encino-vs-tarzana/")],
        [("Which Encino lots do builders want most?", "Large flat lots on quiet streets draw the most builders, because they are the simplest to build on. Hillside lots with views draw a smaller group that weighs the view against the extra cost."),
         ("Do I need plans or permits before I sell?", "No. Most builders want to design their own house. Plans or permits already approved can help, and Nathaniel will tell you if they add to the price."),
         ("Do I have to fix up the house before selling?", "No. Builders buy as is."),
         ("Is the lot value free?", "Yes. It is free, with no obligation to list.")],
        (("LA City Planning, hillsides in the Southwest Valley", "https://planning.lacity.gov/odocument/e74929c3-cf44-4559-be4e-fdaaf7fedc05/Hillsides_in_the_Southwest_Valley.pdf"), SRC_MULH, SRC_ZIMAS)),
    "venice": ("Venice",
        "Small lots, pedestrian streets and the Coastal Zone. Find out what your Venice lot is worth to a builder, with the coastal rules checked first. Free, within 24 hours.",
        [("What builders look for in Venice",
          "<p>Venice is small lots, pedestrian-only streets where homes face a path, and 1920s cottages next to architect-built modern homes. North Venice between Main and Sixth has small lots near Rose Avenue, "
          "and Penmar, east of Lincoln, has larger lots. Builders here weigh lot size against how long the approvals will take.</p>"),
         ("The rules that decide what can be built",
          "<p>Venice sits in the California Coastal Zone, so a new house needs a Coastal Development Permit on top of regular city permits. The Venice Coastal Zone Specific Plan sets height, density and setbacks by subarea, "
          "with lower height limits along some pedestrian streets. Demolishing a home in the Coastal Zone also brings a Mello Act review, and parts of Venice need a permit from the Coastal Commission as well as the city.</p>"
          "<p>Because approvals take longer here, a lot with a Coastal Development Permit already approved can be more attractive to a builder, since it saves them time.</p>")],
        [("The Venice neighborhood guide", "/neighborhoods/venice/"), ("Mar Vista vs Venice", "/compare/mar-vista-vs-venice/"), ("Santa Monica vs Venice", "/compare/santa-monica-vs-venice/")],
        [("Do I need a Coastal Development Permit to sell my Venice lot?", "No. The permit is for building, not selling. A permit or plans already approved can make the lot more attractive to a builder, and Nathaniel will tell you if they add to the price."),
         ("Which subarea is my lot in?", "The city's ZIMAS map shows the Specific Plan subarea for each parcel. The subarea sets the height and density a builder can work with, so Nathaniel checks it first."),
         ("Do I have to fix up the house before selling?", "No. Builders buy as is."),
         ("Is the lot value free?", "Yes. It is free, with no obligation to list.")],
        (("LA City Planning, Venice Coastal Zone Specific Plan", "https://planning.lacity.gov/plans-policies/overlays/venice-coastal-zone"), SRC_ZIMAS)),
}

TEARDOWN_ICON = {"mar-vista": "home", "cheviot-hills": "home", "beverly-grove": "split", "sherman-oaks": "build", "encino": "build", "venice": "map"}


def teardown_lp(slug):
    n, lede, secs, links, faq, srcs = TEARDOWNS[slug]
    html = "".join(f"<h3>{e(h)}</h3>{b}" for h, b in secs)
    html += f"<h3>Taxes at the sale</h3><p>{e(n)} is in the City of Los Angeles. {ULA_LINE} On a lot priced near a threshold, read the price and the tax together. <a href=\"/tools/transfer-tax/los-angeles/\">Run the numbers for your sale</a>.</p>"
    html += "<h3>More on " + e(n) + "</h3><ul>" + "".join(f'<li><a href="{h}">{e(t)}</a></li>' for t, h in links) + '<li><a href="/sell-to-a-builder/">Selling to a builder anywhere in LA</a></li></ul>'
    return dict(active="value", flow="lot", kick=f"Sell to a builder · {n}", h1=f"Selling a teardown in {n}", lede=lede,
                checks=["Priced as land, from recent builder purchases", "Your parcel's exact zone checked", "Marketed to the builders who pay the most"],
                proof=("lanark",), end_btn="Get my lot value", how=BUILDER_HOW,
                mid=art_band(n, f"Selling an older house or lot in {n}", html, srcs),
                faq=faq, faq_t=f"Selling to a builder in {n}",
                title=f"Sell Your Teardown or Lot in {n} to a Builder",
                desc=f"What is your {n} lot or teardown worth to a builder? The zoning rules in {n}, what builders look for, and taxes at the sale. Free lot value within 24 hours.")


SF_HTML = (
    "<h3>When carrying the loan makes sense</h3><ul>"
    "<li><b>You own the home free and clear, or owe little on it.</b> Most mortgages have to be paid off when the home sells, so the buyer's down payment needs to cover any payoff. The less you owe, the more room there is to carry.</li>"
    "<li><b>You want income over time.</b> Instead of one lump sum, you collect a monthly payment with interest until the loan is paid off or the balloon comes due.</li>"
    "<li><b>You want a wider pool of buyers.</b> Good terms bring in investors and self-employed buyers who would rather pay a seller than a bank.</li>"
    "<li><b>You want to spread out the taxable gain.</b> On an installment sale, the IRS generally has you report the gain as payments come in rather than all in the year of sale. Confirm it with your CPA.</li></ul>"
    "<h3>How the seller is protected</h3>"
    "<p>The seller's loan is secured by a recorded first trust deed, with title insurance and hazard insurance protecting their position. No other loan goes ahead of it without the seller's written consent, and the buyer puts real money down at closing.</p>"
    "<p>When an agent arranges the financing on a one-to-four unit home, California requires a written seller financing disclosure that the buyer and seller both review and sign, covering the loan terms and the buyer's credit information. "
    "Many sellers also hire a loan servicing company to collect the payments and keep the records.</p>"
    "<h3>A real example: 616 N Fuller Ave</h3>"
    "<p>In October 2026 Nathaniel closed 616 N Fuller Ave in Fairfax at $3,275,000 on seller financing, representing both the sellers and the buyer. The terms were 15% down, 0% interest in years 1 to 3, then 5% in years 4 and 5, "
    "$30,000 a month, and a 5-year term. <a href=\"/homes/616-fuller/\">See how the deal came together</a>.</p>"
    "<h3>What to settle before you agree</h3><ul>"
    "<li>Price and down payment.</li>"
    "<li>The interest rate. A zero or very low rate can trigger the IRS imputed interest rules, so your CPA should review it.</li>"
    "<li>The monthly payment, the term and the balloon date.</li>"
    "<li>Who pays property taxes and insurance, and the late fees.</li>"
    "<li>Who collects the payments.</li>"
    "<li>Federal lending rules can apply depending on how many homes you finance and the loan terms, so have your attorney review the note.</li></ul>"
    "<p>Nathaniel is not an attorney or a tax advisor. He structures and negotiates the deal and works alongside yours.</p>")

PF_HTML = (
    "<h3>How the timeline works in California</h3>"
    "<p>Most California home foreclosures happen outside of court, through a trustee sale. The steps run on a set clock:</p><ul>"
    "<li><b>Notice of Default.</b> The lender records it with the county and mails you a copy within 10 business days.</li>"
    "<li><b>90 days to cure.</b> From the day the notice is recorded, you have 90 days to catch up on what is owed.</li>"
    "<li><b>Notice of Sale.</b> After that, the lender can record a Notice of Sale that sets an auction date about three weeks out. The sale cannot happen earlier than three months and 20 days after the Notice of Default was recorded.</li>"
    "<li><b>Reinstatement.</b> You can still catch up and stop the sale until five business days before the sale date.</li></ul>"
    "<p>A sale on the open market needs time for photos, showings and escrow, so the earlier you start, the more options you keep.</p>"
    "<h3>Your options</h3><ul>"
    "<li><b>Catch up or work out a plan with your lender.</b> A loan modification, a repayment plan or a forbearance may be possible. A HUD-approved housing counselor can help you for free: call 800-569-4287 or search at <a href=\"https://www.hud.gov/findacounselor\" rel=\"noopener\" target=\"_blank\">hud.gov/findacounselor</a>.</li>"
    "<li><b>Sell the home.</b> If the home is worth more than you owe, a sale pays off the loan at closing and you keep the rest.</li>"
    "<li><b>A short sale.</b> If you owe more than the home is worth, your lender may agree to accept less. It needs the lender's approval, and a tax professional and an attorney should weigh in.</li></ul>"
    "<h3>If someone offers to buy your house fast</h3>"
    "<p>California's Home Equity Sales Contract law protects owners who live in a home that is in foreclosure and sell it directly to an investor. The contract has to be in writing with specific notices, "
    "and you can cancel it until midnight of the fifth business day after you sign. Get a real value from the sales on your street, and read every page, before you agree to anything.</p>"
    "<p>Nathaniel is a licensed real estate agent, not an attorney or a housing counselor. This page is general information, and your situation may call for legal advice.</p>")

WLA_HOODS = ["westwood", "brentwood", "west-la", "mar-vista", "palms", "cheviot-hills", "century-city", "pico-robertson"]
WLA_HTML = (
    "<h3>What changes from one Westside area to the next</h3>"
    "<p>The Westside looks continuous, but city lines change the rules. Westwood, Brentwood, West LA, Mar Vista, Palms, Century City and Cheviot Hills are in the City of Los Angeles, where the city transfer tax and Measure ULA apply, "
    "and most apartments built before October 1978 fall under the Rent Stabilization Ordinance. Santa Monica, Beverly Hills and Culver City are separate cities with their own transfer taxes, rent rules and permit offices.</p>"
    f"<p>Inside the city, zoning shifts block by block. Mar Vista has an R1 Variation Zone, Brentwood mixes flat streets south of Sunset with hillside lots north of it, and apartment zoning runs along the boulevards. {ULA_LINE} "
    "<a href=\"/tools/transfer-tax/\">Run the transfer tax for any Westside sale</a>.</p>"
    "<h3>Compare West LA neighborhoods</h3><ul>"
    "<li><a href=\"/compare/santa-monica-vs-west-la/\">Santa Monica vs West LA and Sawtelle</a></li>"
    "<li><a href=\"/compare/west-la-vs-westwood/\">West LA vs Westwood</a></li>"
    "<li><a href=\"/compare/brentwood-vs-west-la/\">Brentwood vs West LA</a></li>"
    "<li><a href=\"/compare/century-city-vs-west-la/\">Century City vs West LA</a></li>"
    "<li><a href=\"/compare/mar-vista-vs-palms/\">Mar Vista vs Palms</a></li>"
    "<li><a href=\"/compare/cheviot-hills-vs-palms/\">Cheviot Hills vs Palms</a></li></ul>"
    "<h3>What Nathaniel does for West LA clients</h3><ul>"
    "<li><b>Sellers:</b> a value from the sales on your street, a pricing and launch plan, and <a href=\"/off-market/\">Compass Private Exclusives</a> when you want to sell quietly.</li>"
    "<li><b>Buyers:</b> <a href=\"/buy/\">new and off-market homes</a> the day they come up, and lenders for every kind of income.</li>"
    "<li><b>Owners of older homes and lots:</b> <a href=\"/sell-to-a-builder/\">pricing as land</a> for builders, with the zoning checked first.</li>"
    "<li><b>Landlords and tenants:</b> <a href=\"/lease/\">leasing</a>, from pricing the rent to move-in. On the Westside, Nathaniel leased 1127 Glenville Dr near Pico-Robertson, representing both the landlord and the tenant.</li></ul>")


def wla_hoods_band():
    hs = [BY_SLUG[s] for s in WLA_HOODS if s in BY_SLUG]
    return (f'<section class="band"><div class="wrap"><div class="head"><div><p class="eyebrow">Neighborhood guides</p><h2 class="h2">West LA, neighborhood by neighborhood</h2></div></div>'
            f'<div class="hgrid">{"".join(hood_card(h, "/") for h in hs)}</div></div></section>')


SEO_LPS = {
    "/sell-with-seller-financing/": dict(
        active="value", flow="sfin", kick="Seller financing for owners", h1="Sell your home and carry the loan",
        lede="Collect monthly payments, widen your pool of buyers and keep your position protected. Nathaniel structures seller-financed sales in Los Angeles from first numbers to closing.",
        checks=["Terms built to protect the seller", "Buyers who want seller financing", "Your attorney and CPA in the loop"],
        proof=(), end_btn="Show me my options",
        how=[("Send the address", "Tell Nathaniel roughly what you owe on it, if anything. That sets how much room there is to carry."),
             ("He builds the terms", "Price, down payment, rate, monthly payment and term, side by side with what an all-cash sale would net you."),
             ("He finds the buyer", "Buyers who want seller financing, with your attorney and CPA reviewing the note before you sign.")],
        mid_fn=lambda: art_band("For owners", "Seller financing, from the seller's side", SF_HTML,
                                (("IRS Topic 705, installment sales", "https://www.irs.gov/taxtopics/tc705"),
                                 ("California Civil Code 2956, seller financing disclosure", "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=CIV&sectionNum=2956"))),
        faq=[("Is seller financing safe for the seller?", "It is set up like a bank loan. The loan is secured by a recorded first trust deed on the home, title insurance and hazard insurance protect the seller's position, and the buyer puts real money down. Your attorney reviews the note and trust deed before you sign."),
             ("Can I offer seller financing if I still have a mortgage?", "Usually only if that loan is paid off at closing. Most mortgages must be paid off when the home sells, so the buyer's down payment has to cover your balance. Nathaniel checks that math first."),
             ("How is a seller-financed sale taxed?", "It is usually reported as an installment sale, where the gain is taxed as payments come in. The interest you collect is income, and a very low rate can be treated as having imputed interest. Your CPA should confirm it for your situation."),
             ("What does it cost to have Nathaniel structure it?", "The first look at your numbers is free. If you list with him, compensation is agreed in writing before you list.")],
        faq_t="Seller financing questions",
        strip=("Buying with seller financing instead?", "Homes and terms for buyers who want to finance through the seller.", "Seller financing for buyers", "/creative-financing/"),
        title="Sell Your Home With Seller Financing in Los Angeles",
        desc="Thinking of carrying the loan when you sell? How seller financing works for LA owners, how the seller is protected, and a real $3.275M seller-financed sale."),
    "/sell-before-foreclosure/": dict(
        active="value", flow="prefc", kick="Behind on payments", h1="Selling before a foreclosure sale",
        lede="If you are behind on your mortgage, there may still be time to sell on your terms and keep your equity. A confidential call, your value and a clear timeline.",
        checks=["A value from the sales on your street", "Your timeline, mapped to the sale date", "Confidential, with nothing to pay up front"],
        proof=(), end_btn="Get my options",
        how=[("Tell Nathaniel where things stand", "The address, and whether a Notice of Default or a sale date has been recorded. It stays private."),
             ("He maps your options", "Your value, what you would keep after the loan and costs, and how long a sale takes against your deadline."),
             ("You decide", "Sell, ask your lender for time, or talk to a free HUD-approved housing counselor first. Whatever fits.")],
        mid_fn=lambda: art_band("Know your timeline", "Foreclosure in California, step by step", PF_HTML,
                                (("California Courts, nonjudicial foreclosure", "https://selfhelp.courts.ca.gov/foreclosures/nonjudicial"),
                                 ("Nolo, California foreclosure laws", "https://www.nolo.com/legal-encyclopedia/summary-californias-foreclosure-laws.html"),
                                 ("HUD housing counseling", "https://www.hud.gov/talk_to_a_housing_counselor"),
                                 ("California Civil Code 1695.4", "https://codes.findlaw.com/ca/civil-code/civ-sect-1695-4/"))),
        faq=[("Can I still sell my house after a Notice of Default?", "Yes. Until the trustee sale, you still own the home and can sell it. The loan is paid off from the sale at closing, so timing is what matters."),
             ("How long do I have?", "The earliest a trustee sale can happen is three months and 20 days after the Notice of Default is recorded, and sale dates are often postponed. Check the dates on your notices and start early."),
             ("Will selling stop the foreclosure?", "A closed sale that pays off the loan ends it, because the lender is paid. Until escrow closes, the sale date still stands, so the listing is timed to your deadline. You or your attorney can ask the lender to postpone the sale while a sale is in escrow, but lenders do not have to agree."),
             ("Do you charge anything up front?", "No. Nothing is paid up front. If you list with Nathaniel, his compensation is agreed in writing and paid only from a closed sale.")],
        faq_t="Selling before foreclosure",
        title="Sell Your House Before Foreclosure in Los Angeles",
        desc="Behind on mortgage payments in LA? How California's foreclosure timeline works, your options before the sale date, and how a sale can protect your equity."),
    "/west-los-angeles-real-estate-agent/": dict(
        active="value", flow="value", kick="West Los Angeles", h1="Your West LA real estate agent",
        lede="Nathaniel Grivas sells, buys and leases homes from Westwood and Brentwood to Mar Vista, Palms and Cheviot Hills, with The Brodsky Group at Compass Beverly Hills.",
        checks=["Westwood to Mar Vista, street by street", "Off-market and Private Exclusive homes", "Selling, buying and leasing"],
        proof=(), end_btn="Get my home value",
        mid_fn=lambda: wla_hoods_band() + art_band("The Westside", "Buying and selling in West LA", WLA_HTML),
        faq=[("What areas count as West Los Angeles?", "People use it two ways: the neighborhood the city calls West Los Angeles, around Sawtelle and Sepulveda, and the wider Westside from Westwood and Brentwood south to Mar Vista and Palms. Nathaniel covers both, plus Beverly Hills, Santa Monica and Century City."),
             ("Can I sell my West LA home off-market?", "Yes. Compass Private Exclusives lets you offer your home quietly to qualified buyers first, and still go to the open market later."),
             ("Does Measure ULA apply to my sale?", "Only inside the City of Los Angeles, which includes Westwood, Brentwood, West LA, Mar Vista, Palms, Century City and Cheviot Hills. Santa Monica, Beverly Hills and Culver City have their own transfer taxes instead."),
             ("What does it cost to work with Nathaniel?", "Your home value is free. If you list, compensation is agreed in writing before you list.")],
        faq_t="West LA questions",
        title="West Los Angeles Real Estate Agent | Nathaniel Grivas",
        desc="Nathaniel Grivas, REALTOR® with The Brodsky Group at Compass Beverly Hills, sells, buys and leases homes in Westwood, Brentwood, Mar Vista, Palms and Cheviot Hills."),
    **{f"/sell-to-a-builder/{s}/": teardown_lp(s) for s in TEARDOWNS},
}


def page_seo(path):
    c = SEO_LPS[path]
    after = how_band(c["how"], "How it works") if c.get("how") else ""
    mid = c["mid"] if c.get("mid") else (c["mid_fn"]() if c.get("mid_fn") else "")
    if c.get("links"):
        k, h, items = c["links"]
        mid += links_band(k, h, items)
    if c.get("strip"):
        mid += link_strip(*c["strip"])
    return lp2(path, c["active"], c["kick"], c["h1"], c["lede"], c["checks"], c["flow"], c["faq"], c["faq_t"], c["title"], c["desc"],
               after_hero=after, proof=c.get("proof", ()), end_btn=c["end_btn"], mid=mid)


def link_strip(t, sub, label, href):
    return (f'<aside class="cta-strip"><div class="wrap cs-in"><div><b>{e(t)}</b><span>{e(sub)}</span></div>'
            f'<div class="cs-b"><a class="btn solid" href="{href}">{e(label)}</a></div></div></aside>')


def builder_strip(slug, name):
    if slug not in TEARDOWNS:
        return ""
    return (f'<aside class="cta-strip"><div class="wrap cs-in"><div><b>Selling an older house in {e(name)}?</b><span>See what builders pay for the land, with the {e(name)} zoning checked first.</span></div>'
            f'<div class="cs-b"><a class="btn solid" href="/sell-to-a-builder/{slug}/">Selling to a builder in {e(name)}</a></div></div></aside>')


RENT_FAQ = [
    ("What do landlords in Los Angeles usually ask for?", "A rental application, photo ID, proof of income (many landlords look for income around three times the rent), a credit report and references from past landlords. Having them ready makes your application stronger when several people apply for the same place."),
    ("Is the place rent controlled?", "It depends on the city and the building. In the City of Los Angeles, most apartments built before October 1978 fall under the Rent Stabilization Ordinance, and California's statewide cap covers many other rentals. Santa Monica, West Hollywood, Culver City and Beverly Hills have their own rules. Nathaniel can check a specific address."),
    ("Can Nathaniel lease out my property?", "Yes. He prices the rent from recent leases nearby, markets the home, screens applicants, and handles the lease and move-in. He leased 1127 Glenville Dr in Pico-Robertson, representing both the landlord and the tenant."),
]


def page_rent():
    path = RENT_URL
    tabs = (f'<div class="lb-tabs" role="tablist"><button type="button" role="tab" data-tab="r" aria-selected="true">Find a home to lease</button>'
            f'<button type="button" role="tab" data-tab="l" aria-selected="false">What will my place lease for?</button></div>'
            f'<div data-panel="r"><div class="lflow" data-flow="rent"></div></div><div data-panel="l" hidden><div class="lflow" data-flow="lease"></div></div>'
            f'<noscript><p>Call or text {PHONE}, or email {EMAIL}.</p></noscript>')
    checks = "".join(f"<li>{e(c)}</li>" for c in (
        "New matches as they list",
        "An application that stands out",
        "For owners: the right price and the right tenant"))
    cards = "".join(prop_card(k, "/") for k in ("edgecliffe", "glenville"))
    title = "Homes for Lease in Los Angeles | Nathaniel Grivas"
    desc = "Homes for lease in Los Angeles, a lease search built around you, or a free lease estimate for your property. Nathaniel Grivas, REALTOR® at Compass."
    body = f"""{nav(path, "rent")}
<main class="lp">
<section class="lp-hero"><div class="wrap lp-grid">
<div class="lp-head">
<p class="kick">Leasing in Los Angeles</p>
<h1>Lease a home, or lease yours out</h1>
<p class="lp-lede">Tell Nathaniel what you need. He'll send homes that fit, or price and lease yours.</p>
</div>
<div class="lp-card" id="lead" data-tabs>{tabs}</div>
<div class="lp-more">
<ul class="lp-checks">{checks}</ul>
</div>
</div></section>
<section class="band" id="leases"><div class="wrap">
<div class="sec-head"><div><p class="kick">Recently leased</p><h2>Nathaniel's leases</h2></div><a href="/listings/">All listings &rarr;</a></div>
<div class="grid g2">{cards}</div>
</div></section>
{v8.faq_html(RENT_FAQ, "Leasing questions")}
<section class="band lp-end"><div class="wrap lp-end-in"><h2>Ready when you are</h2><p>One minute here, or one call to {PHONE}.</p>
<div class="lh-cta"><a class="btn lux solid" href="#lead">Start my lease search</a><a class="btn lux" href="tel:{TEL}">Call {PHONE}</a></div></div></section>
</main>
{foot(path)}"""
    il = {"@context": "https://schema.org", "@type": "ItemList", "name": "Nathaniel Grivas leases",
          "itemListElement": [{"@type": "ListItem", "position": n + 1, "url": PROPS[k]["url"],
                               "name": f"{PROPS[k]['addr']}, {PROPS[k]['area']}: {PROPS[k]['tag']}, {PROPS[k]['price']}{PROPS[k].get('per', '')}"}
                              for n, k in enumerate(("edgecliffe", "glenville"))]}
    svc = {"@context": "https://schema.org", "@type": "Service", "name": "Leasing in Los Angeles", "serviceType": "Residential leasing",
           "provider": {"@id": SITE + "/#nathaniel"}, "areaServed": "Los Angeles, CA", "description": desc, "url": SITE + path}
    return head(title, desc, path, ld(svc) + ld(il) + ld(v8.faq_ld(RENT_FAQ)) + ld(crumbs_ld([("Home", "/"), ("Lease", path)]))) + body


def page_featured(k):
    f = FEATURED[k]
    p_ = PROPS[k]
    path = p_["page"]
    other = {"evans": "edgecliffe", "fuller": "evans", "edgecliffe": "evans"}[k]
    o = FEATURED[other]
    if k == "evans":
        film = film_evans(True)
    elif k == "fuller":
        film = film_fuller()
    else:
        film = (f'<div class="film" style="aspect-ratio:3/2"><img src="{f["poster"]}" alt="{e(f["title"])} from the street" '
                f'width="1600" height="1102" fetchpriority="high"></div>')
    stats = "".join(f'<div><b>{e(v)}</b><span>{e(l)}</span></div>' for v, l in f["stats"])
    body_p = "".join(f"<p>{e(x)}</p>" for x in f["body"])
    links = ""
    if f.get("site"):
        links += f'<a class="btn lux" href="{f["site"]}" rel="noopener">{f["site"].split("//")[1].strip("/")} &#8599;</a>'
    if f["status"] not in ("Off market", "Featured"):
        links += f'<a class="btn lux" href="{f["compass"]}" rel="noopener">View on Compass &#8599;</a>'
    gal = ""
    if k in GALLERIES:
        gd, gp = GALLERIES[k]
        figs = "".join(f'<button type="button" class="g" data-full="/img/{gd}/{pid}.jpg" data-alt="{e(alt)}" aria-label="View photo: {e(alt)}"><img src="/img/{gd}/{pid}.jpg" alt="{e(alt)}" loading="lazy" width="1600" height="1067"></button>' for pid, alt in gp)
        all_ = "".join(f'<i data-full="/img/{gd}/{pid}.jpg" data-alt="{e(alt)}"></i>' for pid, alt in gp)
        gal = f'<section class="band lux-band"><div class="wrap"><div class="lux-head"><p class="kick">Gallery</p><h2>Inside {e(f["title"])}</h2></div><div class="hgal" data-gallery>{figs}<div hidden class="gall">{all_}</div></div></div></section>'
    done = f["status"] in ("Sold", "Leased")
    cta_txt = ("Ask about this home" if f["status"] in ("Off market", "Featured") else "Schedule a showing") if not done else "Get a result like this"
    body = f"""{nav(path, "listings")}
<main>
<section class="home-top"><div class="wrap">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/listings/">Listings</a> / <span>{e(f["title"])}</span></nav>
<div class="ht-grid{" tall" if k == "fuller" else ""}">
<div class="ht-film">{film}</div>
<div class="ht-copy">
<p class="kick">{e(f["status"])} &middot; {e(f["where"].split(",")[0])}</p>
<h1>{e(f["title"])}</h1>
<p class="ht-where">{e(f["where"])}</p>
<p class="ht-price">{"Sold for " if f["status"] == "Sold" else ("Leased at " if f["status"] == "Leased" else ("For lease at " if f["status"] == "For lease" else ("Listed at " if f["status"] == "Featured" else "Offered at ")))}{e(f["price"])}</p>{f'<p class="ht-where">{e(EVANS_NOTE)}</p>' if k == "evans" and EVANS_NOTE else ""}
<div class="ht-stats">{stats}</div>
<p class="ht-line">{e(f["line"])}</p>
<div class="lh-cta">{f'<a class="btn lux solid" href="#lead" data-tabgo="v">{cta_txt}</a>' if done else f'<button type="button" class="btn lux solid" data-msg>{cta_txt}</button>'}<a class="btn lux" href="tel:{TEL}">Call {PHONE}</a></div>
<div class="lh-cta">{links}</div>
<div class="ht-credit-row"><p class="ht-credit">{e(f["credit"])}</p></div>
</div></div></div></section>
<section class="band lux-band"><div class="wrap narrow ht-body"><p class="kick">The home</p>{body_p}</div></section>
{gal}
<section class="band lux-band"><div class="wrap"><div class="lux-head"><p class="kick">Also featured</p><h2><a class="plain" href="{PROPS[other]["page"]}">{e(o["title"])}</a></h2></div>
<a class="also" href="{PROPS[other]["page"]}"><img src="{o["poster"]}" alt="{e(o["title"])}" loading="lazy"><span><small>{e(o["status"])} &middot; {e(o["price"])}</small><b>{e(o["title"])}</b>{e(o["line"])} <i>{"Watch the film" if (o.get("loop") or o.get("vimeo")) else "See the home"} &rarr;</i></span></a></div></section>
{resources_band("Creative deals, real resources", "A $100M+ annual team behind every deal.")}
{sale_review(PROPS[k]["page"]) if k == "fuller" else reviews_band(False, "What clients say")}
{lead_band("Want a result like this?", "Start with what your home is worth.", first="value") if done else lead_band("Want a home like this?", "Ask about this one, or see what else fits before it goes public.", first="buy")}
{'<div class="lightbox" hidden role="dialog" aria-modal="true" aria-label="Photo viewer"><button type="button" class="lb-x" aria-label="Close">&times;</button><button type="button" class="lb-p" aria-label="Previous photo">&lsaquo;</button><img alt=""><button type="button" class="lb-n" aria-label="Next photo">&rsaquo;</button><p class="lb-c"></p></div>' if gal else ''}
</main>
{foot(path)}"""
    ld_ = {"@context": "https://schema.org", "@type": f.get("ldtype", "SingleFamilyResidence"), "name": f["title"], "url": SITE + path,
           "address": {"@type": "PostalAddress", "streetAddress": f["title"], "addressLocality": "Los Angeles", "addressRegion": "CA", "postalCode": f["where"][-5:]},
           "numberOfRooms": f["stats"][0][0], "floorSize": {"@type": "QuantitativeValue", "value": f["stats"][2][0].replace(",", ""), "unitCode": "FTK"},
           "image": SITE + f["poster"], "description": f["line"]}
    title = f'{f["title"]}, {f["where"].split(",")[0]} | {"" if f["status"] == "Featured" else f["status"] + " "}{f["price"]} | Nathaniel Grivas'
    return head(title, f["line"], path, ld(ld_) + ld(crumbs_ld([("Home", "/"), ("Listings", "/listings/"), (f["title"], path)])), og=f["poster"].replace("/img/", "")) + body


DEAL_PAGES = {
    "lanark": dict(
        title="18748 Lanark St", where="Reseda, Los Angeles, CA 91335", zip="91335", status="Sold", price="$1,155,000",
        kick="Sold &middot; Land play", side="Represented the sellers", img="lanark.jpg", alt="18748 Lanark St in Reseda from the street",
        aerial="lanark-aerial.jpg", aerial_alt="Drone view of 18748 Lanark St showing the open land behind the house",
        q="18748 Lanark St, Reseda, CA 91335", ll=(34.217395, -118.541811),
        stats=[("21,758", "Sq ft lot"), ("300 ft", "Lot depth"), ("7", "Offers"), ("9", "Days to escrow"), ("+15.6%", "Over asking")],
        line="A half-acre lot in Reseda that Nathaniel marketed to developers as a land play. Multiple offers came in the first week.",
        h2="The play: market the land to builders",
        body=["18748 Lanark is a 21,758 sq ft lot, 72 feet wide and 300 feet deep, zoned RA-1. A 1928 house sits near the street, and about 150 feet of open land runs behind it. The family had owned it since 1994.",
              "The value was in the land, so Nathaniel marketed it as a land play for builders and developers. He flew drone aerials to show the full depth of the lot, pulled the zoning, and put it in front of investors and the agents who work with them.",
              "It hit the MLS on August 11, 2026 at $999,000. Multiple offers came in the first week, seven by day nine, six of them all cash. On August 20 it went into escrow at $1,200,000.",
              "The buyer's appraisal came back at $1,108,300. He held the price $46,700 above the appraisal, and got his sellers a 29-day stay after closing for $1 in rent. It closed on September 25, 2026."],
        timeline=[("Aug 11", "Listed at $999,000"), ("First week", "Multiple offers in"), ("Aug 20", "In escrow at $1,200,000"),
                  ("Aug 27", "Appraisal at $1,108,300"), ("Sep 8", "Price held above the appraisal"), ("Sep 25", "Closed")],
        ai="Nathaniel Grivas marketed this half-acre Reseda lot to developers as a land play. It drew multiple offers in the first week and seven by day nine, went into escrow on day nine, and sold for $1,155,000, $156,000 over the $999,000 asking price and $46,700 above the appraisal. Closed September 25, 2026.",
        review=0,
        cta=("Own a lot builders would want?", "Send the address. See what a builder would pay.", "sell"),
        credit="Sold by Nathaniel Grivas of The Brodsky Group at Compass"),
    "hartland": dict(
        title="14757 Hartland St", where="Van Nuys, Los Angeles, CA 91405", zip="91405", status="Sold", price="$825,000",
        kick="Bought &middot; Development play", side="Represented the buyer", img="hartland.jpg", alt="14757 Hartland St in Van Nuys from the street",
        q="14757 Hartland St, Van Nuys, CA 91405", ll=(34.195057, -118.455056), sqft="1591",
        stats=[("7,119", "Sq ft corner lot"), ("1,591", "Sq ft house"), ("5", "Days to contract"), ("$31K", "Cut in escrow"), ("2", "ADUs planned")],
        line="A corner-lot development play in Van Nuys for Nathaniel's buyer: remodel the house, add two ADUs in the back and rent them out. He won it in multiple offers, then negotiated the price down in escrow.",
        h2="The play: remodel, add two ADUs, rent",
        body=["His buyer wanted a Valley corner lot with room to build. 14757 Hartland hit the MLS on May 28, 2026 at $825,000: a 1954 three-bedroom, two-bath house with 1,591 sq ft on a 7,119 sq ft corner lot at the start of a cul-de-sac.",
              "The plan is to remodel the front house, add two ADUs in the back and rent them out. The corner lot and the position of the garage leave room behind the house for both units.",
              "The seller had multiple offers. His buyer came in all cash and went into contract on June 2, five days after it listed, at $856,000.",
              "The seller's terms said no repairs and no credits. The inspections found sewer, foundation, termite and chimney work, so Nathaniel priced every item from the reports and took it back to the seller. A week into escrow the price came down to $825,000, $31,000 less. It closed on July 13, 2026."],
        timeline=[("May 28", "Listed at $825,000"), ("Jun 2", "In contract at $856,000 after multiple offers"),
                  ("Jun 9", "Price cut to $825,000 in escrow"), ("Jul 13", "Closed at $825,000")],
        ai="Nathaniel Grivas represented an investor buyer on this Van Nuys corner lot, bought to remodel the house and add two ADUs in the back to rent out. He won it in a multiple-offer situation five days after it listed, then negotiated the price from $856,000 down to $825,000 in escrow using the inspection reports. Closed July 13, 2026.",
        review=None,
        cta=("Looking for a deal like this?", "Share the area, the budget and the plan. Nathaniel will send lots and fixers that pencil, including ones before they hit the market.", "buy"),
        credit="Buyer represented by Nathaniel Grivas of The Brodsky Group at Compass"),
}


def sale_review(path):
    rs = [r_ for r_ in v8.REVIEWS if r_.get("url") == path]
    one = len(rs) == 1
    return (f'<section class="band rv"><div class="wrap{" narrow" if one else ""}"><div class="rv-head"><div><p class="kick">From this sale</p><h2>What the sellers said</h2></div>'
            f'<a class="rv-score" href="{GBP_URL}" target="_blank" rel="noopener"><b>{v8.RATING}</b><span>{stars()}<small>Read {"it" if one else "them"} on Google &#8599;</small></span></a></div>'
            f'<div class="rv-grid{" one" if one else ""}">{"".join(v8.review_card(r_, True, link=False) for r_ in rs)}</div></div></section>')


def deal_sat(d):
    src = f"https://www.google.com/maps/embed?origin=mfe&pb=!1m4!2m1!1s{quote_plus(d['q'])}!5e1!6i18"
    return (f'<div class="sat deal-sat" data-sat="{e(src)}">{aerial(*d["ll"], z=16, cols=5, rows=4, ts=256, label="Aerial view of " + d["title"])}'
            f'<noscript><iframe src="{e(src)}" title="Satellite map of {e(d["title"])}" loading="lazy"></iframe></noscript></div>')


def page_deal(k):
    d = DEAL_PAGES[k]
    path = PROPS[k]["page"]
    stats = "".join(f'<div><b>{e(v)}</b><span>{e(l)}</span></div>' for v, l in d["stats"])
    body_p = "".join(f"<p>{e(x)}</p>" for x in d["body"])
    tl = "".join(f'<li><b>{e(a)}</b><span>{e(b)}</span></li>' for a, b in d["timeline"])
    gmaps = f"https://www.google.com/maps/search/?api=1&query={quote_plus(d['q'])}"
    photo2 = ""
    if d.get("aerial"):
        photo2 = f'<figure class="deal-fig"><img src="/img/{d["aerial"]}" alt="{e(d["aerial_alt"])}" loading="lazy" width="1400" height="788"><figcaption>{e(d["aerial_alt"])}. Drone photo from the listing.</figcaption></figure>'
    rv = ""
    if any(r_.get("url") == path for r_ in v8.REVIEWS):
        rv = sale_review(path)
    else:
        rv = reviews_band(False, "What clients say")
    more = "".join(prop_card(x, "/") for x in SOLD if x != k)
    h_, s_, pre = d["cta"]
    body = f"""{nav(path, "listings")}
<main>
<section class="home-top"><div class="wrap">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/listings/">Listings</a> / <span>{e(d["title"])}</span></nav>
<div class="ht-grid">
<div class="ht-film deal-hero"><img src="/img/{d["img"]}" alt="{e(d["alt"])}" width="960" height="720" fetchpriority="high"></div>
<div class="ht-copy">
<p class="kick">{d["kick"]} &middot; {e(d["where"].split(",")[0])}</p>
<h1>{e(d["title"])}</h1>
<p class="ht-where">{e(d["where"])} &middot; {e(d["side"])}</p>
<p class="ht-price">Sold for {e(d["price"])}</p>
<div class="ht-stats">{stats}</div>
<p class="ht-line">{e(d["line"])}</p>
<div class="lh-cta"><a class="btn lux solid" href="#lead" data-tabgo="{"v" if d["cta"][2] == "sell" else "b"}">{"Get a result like this" if d["cta"][2] == "sell" else "Find a deal like this"}</a><a class="btn lux" href="tel:{TEL}">Call {PHONE}</a></div>
<div class="lh-cta"><a class="btn lux" href="{PROPS[k]["url"]}" rel="noopener">View on Compass &#8599;</a></div>
<div class="ht-credit-row"><p class="ht-credit">{e(d["credit"])}</p></div>
</div></div></div></section>
<section class="band lux-band"><div class="wrap deal-grid">
<div class="ht-body"><p class="kick">How it went</p><h2 class="deal-h">{e(d["h2"])}</h2>{body_p}</div>
<aside class="deal-tl"><p class="kick">Timeline</p><ol>{tl}</ol></aside>
</div></section>
<section class="band lux-band"><div class="wrap">
<div class="lux-head"><p class="kick">From above</p><h2>The lot</h2></div>
<div class="deal-media{" two" if photo2 else ""}">{photo2}<div>{deal_sat(d)}<p class="deal-cap">Satellite view. <a href="{gmaps}" target="_blank" rel="noopener">Open in Google Maps &#8599;</a></p></div></div>
</div></section>
{resources_band()}
{rv}
<section class="band"><div class="wrap"><div class="head"><div><p class="eyebrow">Track record</p><h2 class="h2">More closed deals</h2></div></div>
<div class="grid">{more}</div></div></section>
{lead_band(h_, s_, first="value" if pre == "sell" else "buy")}
</main>
{foot(path)}"""
    ld_ = {"@context": "https://schema.org", "@type": "SingleFamilyResidence", "name": d["title"], "url": SITE + path,
           "address": {"@type": "PostalAddress", "streetAddress": d["title"], "addressLocality": d["where"].split(",")[0],
                       "addressRegion": "CA", "postalCode": d["zip"], "addressCountry": "US"},
           "image": SITE + "/img/" + d["img"], "description": d["line"]}
    if d.get("ll"):
        ld_["geo"] = {"@type": "GeoCoordinates", "latitude": d["ll"][0], "longitude": d["ll"][1]}
    if d.get("sqft"):
        ld_["floorSize"] = {"@type": "QuantitativeValue", "value": d["sqft"], "unitCode": "FTK"}
    title = f'{d["title"]}, {d["where"].split(",")[0]} | Sold {d["price"]} | Nathaniel Grivas'
    return head(title, d["line"], path, ld(ld_) + ld(crumbs_ld([("Home", "/"), ("Listings", "/listings/"), (d["title"], path)])), og=d["img"]) + body


LX = {
    "zelzah": dict(price="$599,000", spec="2 beds &middot; 3 baths &middot; 1,304 sq ft", note=None),
    "edgecliffe": dict(price="$6,995", spec="4 beds &middot; 4.5 baths &middot; 2,600 sq ft &middot; 3-car garage", note="Hollywood Sign views"),
    "fuller": dict(price="$3,275,000", spec="7 beds &middot; 8 baths &middot; 5,257 sq ft &middot; Pool", note="Seller financed &middot; Represented both sides"),
    "lanark": dict(price="$1,155,000", spec="21,758 sq ft lot &middot; Represented the sellers", note="7 offers in 9 days &middot; 15.6% over asking"),
    "hartland": dict(price="$825,000", spec="7,119 sq ft corner lot &middot; Represented the buyer", note="Won in multiple offers &middot; $31K cut in escrow"),
    "glenville": dict(price="$3,400", spec="Represented the tenant and the landlord", note=None),
}


def lx_card(k, eager=False):
    p, x = PROPS[k], LX[k]
    own = p.get("page")
    href = own or p["url"]
    ext = "" if own else ' target="_blank" rel="noopener"'
    per = f"<small>{p['per']}</small>" if p.get("per") else ""
    live = "" if p.get("sold") else " live"
    note = f'<span class="lx-note">{x["note"]}</span>' if x.get("note") else ""
    if own:
        more = "Watch the film" if k == "fuller" else ("See the sale" if p.get("sold") and p.get("tag") != "Leased" else "See the home")
        links = f'<a href="{own}">{more} &rarr;</a>'
        if p.get("site"):
            links += f'<a href="{p["site"]}" target="_blank" rel="noopener">{p["site"].split("//")[1].strip("/")} &#8599;</a>'
    else:
        links = f'<a href="{p["url"]}" target="_blank" rel="noopener">View on Compass &#8599;</a>'
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return f"""<article class="lx-card">
<a class="lx-ph" href="{href}"{ext}><img src="/img/{p['img']}" alt="{e(p['addr'])}, {e(p['area'])}" width="960" height="720" {load} decoding="async"><span class="lx-tag{live}">{e(p['tag'])}</span>{note}</a>
<div class="lx-body"><div class="lx-top"><p class="lx-price">{x['price']}{per}</p><p class="lx-area">{e(p['area'])}</p></div>
<h3><a href="{href}"{ext}>{e(p['addr'])}</a></h3>
<p class="lx-spec">{x['spec']}</p>
<div class="lx-links">{links}</div></div>
</article>"""


def lx_hero():
    f, p = FEATURED["evans"], PROPS["evans"]
    return f"""<section class="lx-hero film" data-film data-full="{f['film']}" aria-label="Featured listing: {e(f['title'])}">
<video data-src="{f['loop']}" data-src-m="/img/evans/loop-vb.mp4" data-poster-m="/img/evans/loop-v.jpg" poster="{f['loop_poster']}" muted loop playsinline autoplay preload="none" aria-label="Video tour of {e(f['title'])}"></video>
<div class="lx-shade" aria-hidden="true"></div>
<div class="wrap lx-hero-in">
<div class="lx-top-row"><h1 class="lx-h1">Listings</h1></div>
<div class="lx-hero-txt">
<p class="lx-pill"><span class="lx-dot" aria-hidden="true"></span>{"Featured home" if f["status"] == "Featured" else e(f["status"]) + " &middot; Featured home"}</p>
<h2><a href="{p['page']}">{e(f['title'])}</a></h2>
<p class="lx-where">Los Feliz &middot; 8 beds &middot; 10 baths &middot; 4,989 sq ft &middot; Two rooftop lounges</p>
<p class="lx-hprice">{f['price']}</p>{f'<p class="lx-where">{e(EVANS_NOTE)}</p>' if EVANS_NOTE else ""}
<div class="lx-cta"><a class="btn lux solid" href="{p['page']}">See the home</a><a class="btn lux" href="{p['site']}" target="_blank" rel="noopener">3721evans.com &#8599;</a><a class="btn lux" href="/#contact" data-msg>{"Request a showing" if f["status"] == "For sale" else "Ask about this home"}</a></div>
</div></div>
<button type="button" class="film-snd lx-snd" aria-label="Turn sound on" aria-pressed="false"></button>
</section>"""


def page_listings():
    path = "/listings/"
    avail = "".join(lx_card(k, eager=(i == 0)) for i, k in enumerate(k for k in ACTIVE if k != "evans"))
    done = "".join(lx_card(k) for k in SOLD)
    body = f"""{nav(path, "listings")}
<main>
{lx_hero()}
<section class="band lx-sec"><div class="wrap">
<div class="lx-head"><div><p class="kick">Available now</p><h2>{"For sale" if "evans" in ACTIVE else "Coming soon"}</h2></div></div>
<div class="lx-grid">{avail}</div>
</div></section>
<section class="band lx-sec lx-sold"><div class="wrap">
<div class="lx-head"><div><p class="kick">Track record</p><h2>Sold and leased</h2></div><p class="lx-stat"><b>$8.6M+</b><span>Closed in 2026</span></p></div>
<div class="lx-grid">{done}</div>
</div></section>
{reviews_band(False, "What sellers say")}
{lead_band("Be first on the list", "Coming-soon and off-market homes reach his list first.", first="buy")}
</main>
{foot(path)}"""
    return head("Listings and Recent Sales | Nathaniel Grivas, Compass", "Homes for sale and lease, and recent sales, by Nathaniel Grivas, REALTOR® at Compass: 3721 Evans St W in Los Feliz, Encino, Silver Lake and more.", path, og="evans/p01.jpg") + body


WHY = [
    ("split", "Deals that close", "Seller financing, leasebacks, assignments and 1031s, built so both sides are protected."),
    ("up", "Listings launched like products", "A marketer first. Your home goes in front of the buyers most likely to pay up."),
    ("scale", "Negotiation to the close", "Inspection items priced, credits argued with data, terms held through escrow."),
    ("build", "A developer's eye", "Zoning, lot size and ADU room, priced in from day one."),
    ("key", "First access", "Compass Private Exclusives, coming-soon homes and The Brodsky Group's off-market list."),
    ("call", "He answers", "Same day. Trusts, tenants, six owners on one title: complicated is fine."),
]


def page_about():
    path = "/about/"
    r = rel(path)
    why = "".join(f'<div class="why-c"><span class="why-i" aria-hidden="true">{ICONS.get(ic, ICONS["home"])}</span><h3>{e(t)}</h3><p>{e(d)}</p></div>' for ic, t, d in WHY)
    body = f"""{nav(path, "about")}
<main>
<section class="band"><div class="wrap split">
<div class="portrait"><img src="{r}img/nate-about.jpg" alt="Nathaniel Grivas, REALTOR at Compass" width="900" height="990"></div>
<div><p class="eyebrow">About Nathaniel</p><h1 class="h1">Nathaniel Grivas</h1>
<p class="ab-tag">The agent who finds a way to get it done.</p>
<p class="lede" style="margin-top:14px">Nathaniel Grivas is a REALTOR&reg; with The Brodsky Group at Compass Beverly Hills. Clients call him when the deal is worth getting right.</p>
{trust_row()}
<div class="cta-row"><a class="btn solid" href="tel:{TEL}">Call {PHONE}</a><a class="btn" href="{VALUE_URL}">What's my home worth?</a><a class="btn" href="{BUY_URL}">Find me a home</a></div>
</div></div></section>
<section class="band why-band"><div class="wrap">
<div class="lux-head"><p class="kick">Why clients hire him</p><h2>What he brings to every deal</h2></div>
<div class="why-grid">{why}</div>
<div class="cta-row" style="justify-content:center;margin-top:26px"><a class="btn solid" href="#lead" data-tabgo="v">Get my home value</a><a class="btn" href="#lead" data-tabgo="b">Start my home search</a><a class="btn" href="tel:{TEL}">Call {PHONE}</a></div>
</div></section>
{proof_band("The results behind it", "Track record")}
<section class="band" style="padding-top:0"><div class="wrap ab-body body">
<div><h2>Background</h2>
<p>Nathaniel was raised between New York and Seattle and moved to Los Angeles for Loyola Marymount University, where he graduated cum laude in Marketing with a minor in Business Law. He worked in marketing at Compass before becoming an agent on The Brodsky Group, and he brings both to every deal: a marketer's eye for how a home is presented and found, and a contract-minded approach to terms, timelines and risk.</p>
</div><div><h2>What he does</h2>
<p>Pricing and listing preparation, marketing and launch, buyer representation in competitive offers, negotiation through escrow, leasing, and development work: teardown and lot value analysis, zoning and ADU feasibility, and off-market sourcing for builders and investors. When a deal needs a lender, a contractor, an architect, a 1031 intermediary or a tax professional, he brings in the right one.</p>
</div><div><h2>Where he works</h2>
<p>West Los Angeles, Beverly Hills and the Hills, the beach cities from Malibu to Playa del Rey, Hollywood to Silver Lake, and the San Fernando Valley. Every neighborhood he covers has its own page in <a href="{r}neighborhoods/">Local LA</a>, with a map of the places locals go.</p>
</div><div><h2>Outside of real estate</h2>
<p>Basketball, golf and tennis, and time with friends and family.</p></div>
</div></section>
{reviews_band(True, "What clients say")}
{team_section("team-2.jpg", "Nathaniel works on The Brodsky Group, led by Or Brodsky at Compass Beverly Hills, on everything from new construction to off-market sales.")}
{lead_band("Work with Nathaniel", "You'll hear back today.", rating=False)}
</main>
{foot(path)}"""
    desc = ("Nathaniel Grivas, REALTOR® with The Brodsky Group at Compass Beverly Hills, $100M+ in annual team sales. Off-market homes, seller financing and development.")
    return head("About Nathaniel Grivas | REALTOR® at Compass Beverly Hills", desc, path, ld(person_ld())) + body


def place_card(p, d, hood_name, show_hood=False, primary=None):
    src = "".join(f'<a href="{d["sources"][k][1]}" rel="noopener">{e(d["sources"][k][0].split(":")[0])}</a>' for k in p.get("s", []) if k in d["sources"])
    chips = "".join(f'<span>{e(G.CATS[c][0])}</span>' for c in p["c"] if c != primary)
    where = (f'<a href="/neighborhoods/{d["slug"]}/#eat">{e(hood_name)}</a> &middot; ' if show_hood else "") + e(p.get("a") or "")
    tip = f'<p class="pc-o"><b>{"Do" if G.CATS[p["c"][0]][2] == "do" else "Order"}:</b> {e(p["o"])}</p>' if p.get("o") else ""
    return (f'<article class="pc"><div class="pc-h"><h3>{e(p["n"])}</h3><span class="pc-p">{e(p.get("p", ""))}</span></div>'
            f'<p class="pc-a">{where}</p><p class="pc-w">{e(p["w"])}</p>{tip}'
            f'<div class="pc-f"><a class="pc-map" href="{G.maps_url(p, hood_name)}" rel="noopener">Map &#8599;</a>{("<span class=pc-s>Sources: " + src + "</span>") if src else ""}</div>'
            f'{("<div class=pc-c>" + chips + "</div>") if chips else ""}</article>')


def guide_counts():
    cnt = {}
    for d in GUIDES.values():
        for p in d["places"]:
            for c in p["c"]:
                cnt[c] = cnt.get(c, 0) + 1
    return cnt


def page_hood_guide(d):
    h = BY_SLUG[d["slug"]]
    path = f"/guide/{d['slug']}/"
    places_ = d["places"]
    by = {}
    for p in places_:
        by.setdefault(p["c"][0], []).append(p)
    nav_ = ""
    secs = ""
    for g, glabel, items in G.GROUPS:
        gsec = ""
        for k, label, _ in items:
            ps = by.get(k)
            if not ps:
                continue
            nav_ += f'<a href="#{k}">{e(label)} <i>{len(ps)}</i></a>'
            gsec += f'<section class="gsec" id="{k}"><h3 class="gsec-h">{e(label)}</h3><div class="pcs">{"".join(place_card(p, d, h["name"], primary=k) for p in ps)}</div></section>'
        if gsec:
            secs += f'<div class="ggroup"><p class="kick">{e(glabel)}</p>{gsec}</div>'
            if secs.count('class="ggroup"') == 1:
                secs += cta_strip(f"Love {h['name']}? Live here.", f"Get new {h['name']} listings, including off-market ones, or a free value on your {h['name']} home.", buy_label=f"Get {h['name']} listings")
    srcs = "".join(f'<li><a href="{u}" rel="noopener">{e(t)}</a></li>' for t, u in d["sources"].values())
    photo = ""
    ph = PHOTOS.get(d["slug"]) or []
    if ph:
        photo = f'<figure class="gh-ph">{ph_img(ph[0][0], ph[0][1], 1400, 0.56, "(max-width:900px) 100vw, 50vw")}</figure>'
    others = [x for x in GUIDES.values() if x["slug"] != d["slug"]][:8]
    more = "".join(f'<a href="/guide/{x["slug"]}/">{e(BY_SLUG[x["slug"]]["name"])}</a>' for x in others)
    body = f"""{nav(path, "guide")}
<main>
<section class="ghero"><div class="wrap gh-grid">
<div><nav class="crumbs" aria-label="Breadcrumb"><a href="/guide/">The LA Guide</a> / <span>{e(h["name"])}</span></nav>
<p class="kick">The LA Guide</p>
<h1>{e(h["name"])}: where to eat, drink and go</h1>
<p class="lede">{e(d["intro"])}</p>
<p class="gh-meta">{len(places_)} places &middot; Updated {e(d["updated"])} &middot; Written from critic reviews, user tips and ratings, rewritten in plain English</p>
<div class="lh-cta"><a class="btn lux solid" href="#{by and next(iter(by))}">Start reading</a><a class="btn lux" href="/neighborhoods/{d["slug"]}/">Living in {e(h["name"])}</a></div>
</div>{photo}</div></section>
<nav class="gnav" aria-label="Categories"><div class="wrap">{nav_}</div></nav>
<div class="wrap gbody">{secs}</div>
{journal_band(d["slug"], h["name"])}
<section class="band lux-band"><div class="wrap"><div class="gend">
<div><p class="kick">Thinking about living here?</p><h2>Homes in {e(h["name"])}</h2><p>Share what you're after and Nathaniel will send new {e(h["name"])} listings as they hit the market.</p>
<div class="lh-cta"><a class="btn lux solid" href="#lead" data-tabgo="b">Get {e(h["name"])} listings</a><a class="btn lux" href="/neighborhoods/{d["slug"]}/">The {e(h["name"])} neighborhood guide</a></div></div>
<div><p class="kick">More guides</p><div class="gend-l">{more}<a href="/guide/">All neighborhoods &rarr;</a></div>
<details class="gsrc"><summary>Sources</summary><ul>{srcs}</ul></details></div>
</div></div></section>
{lead_band(f"Living in {h['name']}?", f"Get new {h['name']} listings as they hit, including off-market ones, or find out what your home is worth.", first="buy", area=h["name"], addr_ph=f"Your {h['name']} address")}
</main>
{foot(path)}"""
    items = [{"@type": "ListItem", "position": i + 1, "name": p["n"]} for i, p in enumerate(places_)]
    ld_ = {"@context": "https://schema.org", "@type": "ItemList", "name": f"Where to eat, drink and go in {h['name']}", "itemListElement": items}
    title = f"{h['name']} Guide: Best Restaurants, Coffee, Bars & Things to Do | The LA Guide"
    desc = f"The best of {h['name']}, Los Angeles: {len(places_)} restaurants, coffee shops, bars and things to do, picked from critic reviews and real user tips."
    return head(title, desc, path, ld(ld_) + ld(crumbs_ld([("Home", "/"), ("The LA Guide", "/guide/"), (h["name"], path)]))) + body


def page_best(cat):
    label, plural, _ = G.CATS[cat]
    path = f"/guide/best/{cat}/"
    rows = []
    for d in GUIDES.values():
        h = BY_SLUG[d["slug"]]
        for p in d["places"]:
            if cat in p["c"]:
                rows.append((h, d, p))
    by_reg = {}
    for h, d, p in rows:
        by_reg.setdefault(h["region"], []).append((h, d, p))
    secs = ""
    for reg in REGIONS:
        if reg not in by_reg:
            continue
        secs += f'<section class="gsec"><h3 class="gsec-h">{e(reg)}</h3><div class="pcs">{"".join(place_card(p, d, h["name"], show_hood=True, primary=cat) for h, d, p in by_reg[reg])}</div></section>'
        if secs.count('class="gsec"') == 2:
            secs += cta_strip("Want to live near spots like these?", "Get homes that fit, including off-market ones, or a free value on your home.")
    cnt = guide_counts()
    other = "".join(f'<a href="/guide/best/{k}/">{e(G.CATS[k][0])} <i>{cnt[k]}</i></a>' for k in G.ORDERED if cnt.get(k, 0) >= 3 and k != cat)
    body = f"""{nav(path, "explore")}
<main>
<section class="ghero"><div class="wrap">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/neighborhoods/">Local LA</a> / <span>{e(label)}</span></nav>
<p class="kick">Local LA</p>
<h1>The best {e(plural)} in Los Angeles</h1>
<p class="lede">{len(rows)} picks across the neighborhoods Nathaniel covers, grouped by area. Each one is written from what critics and real people consistently say about it.</p>
</div></section>
<div class="wrap gbody">{secs}</div>
<section class="band lux-band"><div class="wrap"><div class="lux-head"><p class="kick">Keep browsing</p><h2>More categories</h2></div><div class="gcats">{other}</div></div></section>
{lead_band("Want to live near the best of LA?", "Share what you love and Nathaniel will send homes that fit, including off-market ones. Or get a free value on yours.", first="buy")}
</main>
{foot(path)}"""
    title = f"Best {label} in Los Angeles by Neighborhood | Local LA"
    desc = f"The best {plural} in Los Angeles, neighborhood by neighborhood, picked from critic reviews and real user tips."
    return head(title, desc, path, ld(crumbs_ld([("Home", "/"), ("Local LA", "/neighborhoods/"), (label, path)]))) + body


def page_guide(posts):
    path = "/guide/"
    r = rel(path)
    cnt = guide_counts()
    total = sum(len(d["places"]) for d in GUIDES.values())
    cats = ""
    for g, glabel, items in G.GROUPS:
        links = "".join(f'<a href="/guide/best/{k}/">{e(label)} <i>{cnt[k]}</i></a>' for k, label, _ in items if cnt.get(k))
        if links:
            cats += f'<div class="gcatg"><p class="kick">{e(glabel)}</p><div class="gcats">{links}</div></div>'
    ready = [BY_SLUG[s_] for s_ in GUIDES if s_ in BY_SLUG]
    tiles = "".join(
        f'<a class="gtile" href="/guide/{h["slug"]}/">{(ph_img(PHOTOS[h["slug"]][0][0], PHOTOS[h["slug"]][0][1], 700, 0.7, "(max-width:700px) 50vw, 25vw") if PHOTOS.get(h["slug"]) else aerial(*h["ll"], z=15, cols=3, rows=3, ts=200))}'
        f'<span><small>{e(h["region"])}</small><b>{e(h["name"])}</b><em>{len(GUIDES[h["slug"]]["places"])} places</em></span></a>' for h in ready)
    soon = [h for h in ORDER if h["slug"] not in GUIDES]
    soon_html = ""
    if soon:
        soon_html = f'<p class="gsoon"><b>Being researched now:</b> {", ".join(e(h["name"]) for h in soon)}. New neighborhoods are added every week.</p>'
    listing = "".join(post_card(p, r) for p in posts)
    body = f"""{nav(path, "guide")}
<main>
<section class="ghero"><div class="wrap">
<p class="kick">The LA Guide</p>
<h1>Where to eat, drink and go in every corner of LA</h1>
<p class="lede">{total} places across {len(ready)} neighborhoods so far, from coffee and brunch to dive bars, live music, hikes and golf. Every pick is written from what critics and real people consistently say about it, and checked again as places open and close.</p>
</div></section>
{journal_teaser()}
<section class="band lux-band" style="padding-top:10px"><div class="wrap">
<div class="lux-head"><p class="kick">By neighborhood</p><h2>Pick a neighborhood</h2></div>
<div class="gtiles">{tiles}</div>{soon_html}
</div></section>
<section class="band lux-band"><div class="wrap">
<div class="lux-head"><p class="kick">By category</p><h2>The best of LA</h2></div>{cats}
</div></section>
<section class="band lux-band"><div class="wrap">
<div class="lux-head"><p class="kick">Articles</p><h2>Living in LA</h2></div>
<div class="posts" id="postlist">{listing}</div>
</div></section>
{nl_band()}
{lead_band("Buying or selling in LA?", "Get a free value on your home, or homes that fit, including off-market ones. You'll hear back today.")}
</main>
{foot(path)}"""
    desc = f"The LA Guide by Nathaniel Grivas: the best restaurants, coffee, bars and things to do in {len(ready)} Los Angeles neighborhoods, picked from critic reviews and real user tips."
    return head("The LA Guide: Best Restaurants, Bars & Things to Do by Neighborhood | Nathaniel Grivas", desc, path) + body


def page_post(p, posts):
    path = f"/guide/{p['slug']}/"
    r = rel(path)
    t, line = CTAS.get(p.get("cta", "buy"))
    related = [x for x in posts if x["slug"] != p["slug"]][:2]
    rel_html = ""
    if related:
        rel_html = f'<section class="band" style="padding-top:0"><div class="wrap"><div class="head"><h2 class="h2">Keep reading</h2></div><div class="posts">{"".join(post_card(x, r) for x in related)}</div></div></section>'
    hs = [BY_SLUG[s] for s in p.get("hoods", []) if s in BY_SLUG]
    hood_html = ""
    if hs:
        hood_html = f'<section class="band" style="padding-top:0"><div class="wrap"><div class="head"><div><p class="eyebrow">Mentioned in this post</p><h2 class="h2">Neighborhood guides</h2></div></div><div class="hgrid">{"".join(hood_card(h, r) for h in hs)}</div></div></section>'
    tools = p.get("tools", [])
    tool_html = ""
    if tools:
        tool_html = f'<section class="band" style="padding-top:0"><div class="wrap"><div class="tools">{"".join(tool_card(s, r) for s in tools)}</div></div></section>'
    art = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "description": p["description"],
           "datePublished": p["date"], "dateModified": p.get("updated", p["date"]),
           "author": {"@type": "Person", "name": "Nathaniel Grivas", "url": SITE + "/about/"},
           "publisher": {"@type": "Person", "name": "Nathaniel Grivas"}, "mainEntityOfPage": SITE + path}
    body = f"""{nav(path, "guide")}
<main>
<article class="band article"><div class="wrap narrow">
<div class="crumbs"><a href="/neighborhoods/">Local LA</a> / <a href="/neighborhoods/#articles">Articles</a> / {e(p['category'])}</div>
<h1>{e(p['title'])}</h1>
<div class="byline"><img src="{r}img/nate.jpg" alt=""><span>By <a href="{r}about/" style="color:inherit">Nathaniel Grivas</a>, REALTOR&reg;<br>{fmt_date(p['date'])}</span></div>
<div class="body">{p['body']}</div>
<div class="endcta"><h3>{e(t)}</h3><p class="muted" style="margin:0">{e(line)}</p>
<div class="cta-row" style="margin-top:4px"><a class="btn solid" href="tel:{TEL}">Call or text {PHONE}</a><a class="btn" href="#contact" data-msg>Send a message</a></div></div>
</div></article>
{tool_html}{hood_html}{rel_html}
{lead_band(first="value" if p.get('cta', 'buy') == "sell" else "buy")}
</main>
{foot(path)}"""
    return head(f"{p['title']} | Nathaniel Grivas", p["description"], path, ld(art)) + body


def page_privacy():
    path = "/privacy/"
    updated = "November 27, 2026"
    body = f"""{nav(path, "")}
<main class="band"><div class="wrap narrow article">
<p class="eyebrow">Privacy</p>
<h1 class="h1">Privacy policy</h1>
<p class="muted">Last updated {updated}</p>
<p>This site is run by Nathaniel Grivas, REALTOR&reg; (DRE #{DRE}), with The Brodsky Group at Compass, {ADDR}. Questions: <a href="mailto:{EMAIL}">{EMAIL}</a> or {PHONE}.</p>
<h2>What is collected</h2>
<p><b>What you provide.</b> Your name, email, phone, the answers you choose or type in the search questions, a property address, and any message you send.</p>
<p><b>How you use the site.</b> The pages you view and for how long, the buttons you tap (for example Call, Text, a listing or a neighborhood), the website or ad that brought you here, and your device type, browser, screen width, language and time zone. Your browser keeps a random visitor ID and this visit's activity in local storage so repeat visits can be connected.</p>
<h2>When it is sent to Nathaniel</h2>
<p>Your activity is sent to Nathaniel by email when you send a form, when you tap Call, Text or Email, and when you leave after starting a search or showing interest without reaching out. If your browser sends a Global Privacy Control signal, activity alerts are not sent. Forms you send still include your activity.</p>
<h2>How it is used</h2>
<p>To reply to you, set up home searches and listing alerts, follow up about buying, selling, renting, investing or building, and improve this site. Your contact details and search may be added to Nathaniel's client records at Compass.</p>
<h2>Who it is shared with</h2>
<p>Nathaniel does not sell your information. It is shared with the services that run this site and deliver messages (Vercel for hosting, FormSubmit for form email, Google Analytics for site statistics, Compass for his contact list and newsletter), with Compass and The Brodsky Group to provide real estate services, and when the law requires it. Pages also load fonts and satellite maps from Google, neighborhood photos from Unsplash, aerial imagery from the U.S. Geological Survey, and a listing video from Vimeo when you scroll to it. These services receive standard web request data.</p>
<h2>Site statistics</h2>
<p>Google Analytics counts visits, pages viewed, taps on Call, Text and forms, the site or ad that sent you, your device type and your approximate city, using cookies. Google signals and ad personalization are turned off. Analytics does not load if your browser sends a Global Privacy Control signal, and you can opt out anywhere with <a href="https://tools.google.com/dlpage/gaoptout" rel="noopener">Google's opt-out add-on</a>.</p>
<h2>Calls, texts and email</h2>
<p>If you send a form, you agree Nathaniel can contact you by call, text or email about real estate, including his weekly newsletter. Reply STOP to any text to opt out. Message and data rates may apply.</p>
<p>Website leads and newsletter signups are added to Nathaniel's contact list at Compass to receive The Brodsky Group's weekly newsletter. Every newsletter has an unsubscribe link.</p>
<h2>Your choices</h2>
<p>Email Nathaniel to see, correct or delete what he has about you. You can also clear this site's storage in your browser settings at any time.</p>
<h2>Children</h2>
<p>This site is not meant for anyone under 16, and Nathaniel does not knowingly collect their information.</p>
</div></main>
{foot(path)}"""
    return head("Privacy Policy | Nathaniel Grivas", "How nathanielgrivas.com collects and uses visitor information.", path) + body


def page_404():
    path = "/404/"
    r = "/"
    picks = []
    for reg in REGIONS:
        first = next((h for h in ORDER if h["region"] == reg), None)
        if first:
            picks.append(first)
    cards = "".join(hood_card(h, r) for h in picks[:5])
    body = f"""{nav("/", "")}
<main><section class="band"><div class="wrap">
<p class="eyebrow">Page not found</p><h1 class="h1">That street doesn't exist</h1>
<p class="lede" style="margin-top:14px">The page moved or never existed. Here's somewhere better to be.</p>
<div class="cta-row"><a class="btn solid" href="/home-value/">What's my home worth?</a><a class="btn" href="/buy/">Find me a home</a><a class="btn" href="/neighborhoods/">Explore the map</a></div>
</div></section>
<section class="band" style="padding-top:0"><div class="wrap"><div class="hgrid">{cards}</div></div></section></main>
{foot("/")}"""
    return (head("Page not found | Nathaniel Grivas", "Page not found.", path) + body).replace('"../', '"/')


# ------------------------------------------------------------------ write
EXT_A = re.compile(r'<a\b[^>]*\bhref="https?://[^"]+"[^>]*>')


def ext_tabs(html):
    def fix(m):
        tag = m.group(0)
        if "target=" in tag or "nathanielgrivas.com" in tag:
            return tag
        if 'rel="' in tag:
            if "noopener" not in tag:
                tag = tag.replace('rel="', 'rel="noopener ', 1)
        else:
            tag = tag[:-1] + ' rel="noopener"' + ">"
        return tag[:-1] + ' target="_blank">'
    return EXT_A.sub(fix, html)


def write(path, text):
    out = DIST / path.strip("/") / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(ext_tabs(text))


# ------------------------------------------------------------------ LA Journal (daily, src/journal/YYYY-MM-DD.json)
def load_journal():
    out = []
    d_ = ROOT / "src" / "journal"
    if d_.exists():
        for f in sorted(d_.glob("*.json")):
            j = json.loads(f.read_text())
            if not j.get("draft"):
                out.append(j)
    out.sort(key=lambda j: j["date"], reverse=True)
    return out


JOURNAL = load_journal()


def jdate(d):
    return datetime.date.fromisoformat(d).strftime("%A, %B %-d, %Y")


def jhoods(slugs):
    hs = [BY_SLUG[s_] for s_ in slugs or [] if s_ in BY_SLUG]
    return ", ".join(f'<a href="/neighborhoods/{h["slug"]}/">{e(h["name"])}</a>' for h in hs)


def jitem(it, date=None):
    srcs = ", ".join(f'<a href="{u}" rel="noopener">{e(t)}</a>' for t, u in it.get("src", []))
    hs = jhoods(it.get("hoods"))
    when = f'<a href="/journal/{date}/">{fmt_date(date)}</a> &middot; ' if date else ""
    return (f'<article class="jit"><p class="jit-t">{e(it.get("tag", "LA"))}</p><h3>{e(it["h"])}</h3><p class="jit-b">{e(it["t"])}</p>'
            f'<p class="jit-f">{when}{("Neighborhoods: " + hs + " &middot; ") if hs else ""}{("Sources: " + srcs) if srcs else ""}</p></article>')


def journal_for(slug_, n=4):
    rows = []
    for j in JOURNAL:
        for it in j["items"]:
            if slug_ in (it.get("hoods") or []):
                rows.append((j["date"], it))
    return rows[:n]


def journal_band(slug_, name):
    rows = journal_for(slug_)
    if not rows:
        return ""
    return (f'<section class="band lux-band"><div class="wrap"><div class="lux-head"><p class="kick">LA News</p><h2>{e(name)} in the news</h2><a href="/news/">All LA news &rarr;</a></div>'
            f'<div class="jits">{"".join(jitem(it, d) for d, it in rows)}</div></div></section>')


def journal_teaser():
    if not JOURNAL:
        return ""
    j = JOURNAL[0]
    heads = "".join(f'<li>{e(it["h"])}</li>' for it in j["items"][:4])
    return zipper("/news/") + (f'<section class="band lux-band" style="padding-top:6px"><div class="wrap"><a class="jteaser" href="/news/">'
            f'<span class="kick">LA News &middot; {jdate(j["date"])}</span><b>{e(j["title"])}</b><span class="jt-d">{e(j["dek"])}</span>'
            f'<ul>{heads}</ul><span class="jt-go">Today, this week and this month in LA &rarr;</span></a></div></section>')


def page_journal_day(j, newer, older):
    path = f"/journal/{j['date']}/"
    items = "".join(jitem(it) for it in j["items"])
    opens = ""
    if j.get("openings"):
        cards = "".join(
            f'<article class="jit"><p class="jit-t">New opening</p><h3>{e(o["n"])}</h3><p class="jit-b">{e(o["w"])}</p>'
            f'<p class="jit-f">{("Neighborhood: " + jhoods([o.get("hood")]) + " &middot; ") if o.get("hood") else ""}{("Source: " + chr(60) + "a href=" + chr(34) + o["src"][1] + chr(34) + " rel=noopener" + chr(62) + e(o["src"][0]) + "</a>") if o.get("src") else ""}</p></article>'
            for o in j["openings"])
        opens = f'<section class="gsec"><h2 class="gsec-h">New openings</h2><div class="jits">{cards}</div></section>'
    pn = ""
    if newer or older:
        pn = ('<nav class="jpn">' + (f'<a href="/journal/{older["date"]}/">&larr; {fmt_date(older["date"])}</a>' if older else "<span></span>")
              + (f'<a href="/journal/{newer["date"]}/">{fmt_date(newer["date"])} &rarr;</a>' if newer else "") + '</nav>')
    body = f"""{nav(path, "news")}
<main>
<section class="ghero"><div class="wrap narrow">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/news/">LA News</a> / <span>{fmt_date(j["date"])}</span></nav>
<p class="kick">LA News &middot; {jdate(j["date"])}</p>
<h1 class="jh1">{e(j["title"])}</h1>
<p class="lede">{e(j["dek"])}</p>
<p class="gh-meta">By Nathaniel Grivas, REALTOR&reg; &middot; Written in plain English with links to the original reporting</p>
</div></section>
<div class="wrap narrow gbody"><section class="gsec"><h2 class="gsec-h">Today in LA</h2><div class="jits">{items}</div></section>{opens}{pn}</div>
<section class="band lux-band"><div class="wrap"><div class="gend">
<div><p class="kick">Where to go</p><h2>Local LA</h2><p>Hand-picked restaurants, bars and things to do in {len(GUIDES)} neighborhoods, pinned on a map and updated as places open and close.</p>
<div class="lh-cta"><a class="btn lux solid" href="/neighborhoods/">Open Local LA</a><a class="btn lux" href="/news/">Today in LA</a></div></div>
<div><p class="kick">Buying or selling?</p><h2>Talk to Nathaniel</h2><p>Off-market homes, lenders for any situation and creative deals. West LA, Beverly Hills and the Valley.</p>
<div class="lh-cta"><a class="btn lux solid" href="#lead" data-tabgo="v">What's my home worth?</a><a class="btn lux" href="#lead" data-tabgo="b">Find me a home</a></div></div>
</div></div></section>
{nl_band()}
{lead_band("Buying or selling in LA?", "Get a free value on your home, or homes that fit, including off-market ones. You'll hear back today.")}
</main>
{foot(path)}"""
    art = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": j["title"], "description": j["dek"],
           "datePublished": j["date"], "dateModified": j.get("updated", j["date"]),
           "author": {"@type": "Person", "name": "Nathaniel Grivas", "url": SITE + "/about/"},
           "publisher": {"@type": "Person", "name": "Nathaniel Grivas"}, "mainEntityOfPage": SITE + path}
    title = f"{j['title']} | LA News, {fmt_date(j['date'])}"
    return head(title, j["dek"], path, ld(art) + ld(crumbs_ld([("Home", "/"), ("LA News", "/news/"), (fmt_date(j["date"]), path)]))) + body


def page_journal_index():
    path = "/journal/"
    rows = "".join(
        f'<a class="jrow" href="/journal/{j["date"]}/"><span class="kick">{jdate(j["date"])}</span><b>{e(j["title"])}</b><span class="jt-d">{e(j["dek"])}</span>'
        f'<ul>{"".join(chr(60) + "li" + chr(62) + e(it["h"]) + "</li>" for it in j["items"][:3])}</ul></a>' for j in JOURNAL)
    body = f"""{nav(path, "guide")}
<main>
<section class="ghero"><div class="wrap narrow">
<nav class="crumbs" aria-label="Breadcrumb"><a href="/guide/">The LA Guide</a> / <span>Westside Word</span></nav>
<p class="kick">Westside Word</p>
<h1>What's happening in LA, every day</h1>
<p class="lede">A short daily read on Los Angeles: city news, new openings, events and the real estate stories worth knowing, written in plain English with links to the original reporting.</p>
</div></section>
<div class="wrap narrow gbody"><div class="jrows">{rows}</div></div>
{nl_band()}
{lead_band("Buying or selling in LA?", "Get a free value on your home, or homes that fit, including off-market ones. You'll hear back today.")}
</main>
{foot(path)}"""
    desc = "Westside Word by Nathaniel Grivas: a short daily roundup of Los Angeles news, new restaurant openings, events and real estate, with links to the original reporting."
    return head("Westside Word: Daily Los Angeles News, Openings & Events | Nathaniel Grivas", desc, path, ld(crumbs_ld([("Home", "/"), ("The LA Guide", "/guide/"), ("Westside Word", path)]))) + body


NEWS_F = ROOT / "src" / "news.json"
NEWS = json.loads(NEWS_F.read_text()) if NEWS_F.exists() else {}


def nitem(it, big=False):
    srcs = ", ".join(f'<a href="{u}" rel="noopener">{e(t)}</a>' for t, u in it.get("src", []))
    hs = jhoods(it.get("hoods"))
    when = fmt_date(it["date"]) + " &middot; " if it.get("date") else ""
    return (f'<article class="jit{" nlead" if big else ""}"><p class="jit-t">{e(it.get("tag", "LA"))}</p><h3>{e(it["h"])}</h3><p class="jit-b">{e(it["t"])}</p>'
            f'<p class="jit-f">{when}{("Neighborhoods: " + hs + " &middot; ") if hs else ""}{("Sources: " + srcs) if srcs else ""}</p></article>')


def ticker_items():
    """Headlines for the moving ticker: the month's headline, today, the week, then the month."""
    out = []
    mo, wk = NEWS.get("month", {}), NEWS.get("week", {})
    if mo.get("lead"):
        out.append(("The headline", mo["lead"]["h"], "lead"))
    if JOURNAL:
        out += [(it.get("tag", "LA"), it["h"], f"t{i}") for i, it in enumerate(JOURNAL[0]["items"])]
    th = {it["h"] for it in (JOURNAL[0]["items"] if JOURNAL else [])}
    out += [(it.get("tag", "LA"), it["h"], f"w{i}") for i, it in enumerate([x for x in wk.get("items", []) if x["h"] not in th])]
    out += [(it.get("tag", "LA"), it["h"], f"m{i}") for i, it in enumerate(mo.get("items", []))]
    seen, uniq = set(), []
    for t, h, a in out:
        if h not in seen:
            seen.add(h)
            uniq.append((t, h, a))
    return uniq


def zipper(base="", label="LA News", quiet=False):
    """The moving headline ticker, styled like the old Times Square news zipper."""
    items = ticker_items()
    if not items:
        return ""
    run = "".join(f'<a href="{base}#{a}"><b>{e(t)}</b>{e(h)}</a>' for t, h, a in items)
    secs = max(40, sum(len(h) for _, h, _ in items) // 5)
    return (f'<div class="zip{" zip-q" if quiet else ""}" role="region" aria-label="Latest Los Angeles headlines"><a class="zip-l" href="/news/"><i aria-hidden="true"></i>{e(label)}</a>'
            f'<div class="zip-w"><div class="zip-r" style="--zd:{secs}s"><div class="zip-s">{run}</div><div class="zip-s" aria-hidden="true" inert>{run.replace('<a ', '<a tabindex="-1" ')}</div></div></div></div>')


def nstory(it, aid, cls="", photo=False, drop=False):
    srcs = ", ".join(f'<a href="{u}" rel="noopener">{e(t)}</a>' for t, u in it.get("src", []))
    hs = jhoods(it.get("hoods"))
    meta = " &middot; ".join(x for x in ((fmt_date(it["date"]) if it.get("date") else ""), (hs if hs else "")) if x)
    fig = ""
    if photo:
        for s_ in it.get("hoods") or []:
            ph = PHOTOS.get(s_)
            if ph:
                fig = (f'<figure class="ns-fig">{ph_img(ph[0][0], ph[0][1], 1100, 0.6, "(max-width:900px) 92vw, 46vw")}'
                       f'<figcaption>{e(ph[0][1])}. File photo of {e(BY_SLUG[s_]["name"])} via Unsplash, not of the news event.</figcaption></figure>')
                break
    return (f'<article class="ns {cls}" id="{aid}">{fig}<p class="ns-tag">{e(it.get("tag", "LA"))}</p><h3>{e(it["h"])}</h3>'
            f'{("<p class=ns-meta>" + meta + "</p>") if meta else ""}<p class="ns-b{" drop" if drop else ""}">{e(it["t"])}</p>'
            f'{("<p class=ns-src>Sources: " + srcs + "</p>") if srcs else ""}</article>')


def history_desk(n=3):
    """Three did-you-know facts from the neighborhood histories, rotating by day."""
    pool = [(s_, q, a) for s_, hx in HIST.items() if s_ in BY_SLUG for q, a in hx.get("dyk", [])]
    if not pool:
        return ""
    day = datetime.date.today().toordinal()
    pick = [pool[(day * 7 + k * 11) % len(pool)] for k in range(min(n, len(pool)))]
    seen, cards = set(), ""
    for s_, q, a in pick:
        if q in seen:
            continue
        seen.add(q)
        cards += (f'<a class="hd-c" href="/neighborhoods/{s_}/#history"><span class="hd-h">{e(BY_SLUG[s_]["name"])}</span><b>{e(q)}</b>'
                  f'<span class="hd-a">{e(a)}</span><i>Read the full story &rarr;</i></a>')
    return cards


def page_news():
    path = "/news/"
    j = JOURNAL[0] if JOURNAL else None
    wk, mo = NEWS.get("week", {}), NEWS.get("month", {})
    day = datetime.date.fromisoformat(j["date"] if j else NEWS.get("updated"))
    issue = len(JOURNAL)
    # the front page: month's headline on the left, today's briefing on the right
    lead = mo.get("lead")
    lead_html = ""
    today_heads = {it["h"] for it in (j["items"] if j else [])}
    wk_items = [it for it in wk.get("items", []) if it["h"] not in today_heads]
    more = ""
    if wk_items:
        more = (f'<div class="np-more" id="week"><p class="np-label">The week in LA &middot; {e(wk["label"])}</p>'
                f'<div class="np-grid cols2">{"".join(nstory(it, f"w{i}", photo=True) for i, it in enumerate(wk_items))}</div></div>')
    if lead:
        srcs = ", ".join(f'<a href="{u}" rel="noopener">{e(t)}</a>' for t, u in lead.get("src", []))
        lead_html = (f'<div class="np-lead" id="lead"><p class="np-label">The headline &middot; {e(mo["label"])}</p>'
                     f'<h1>{e(lead["h"])}</h1><p class="np-by">By Nathaniel Grivas, from public reporting &middot; {fmt_date(lead["date"]) if lead.get("date") else ""}</p>'
                     f'<p class="np-body drop">{e(lead["t"])}</p>{("<p class=ns-src>Sources: " + srcs + "</p>") if srcs else ""}{more}</div>')
    brief = ""
    if j:
        lis = "".join(f'<li><a href="#t{i}"><span>{e(it.get("tag", "LA"))}</span>{e(it["h"])}</a></li>' for i, it in enumerate(j["items"]))
        brief = (f'<aside class="np-brief"><p class="np-label">Today&rsquo;s briefing</p><p class="np-bt">{e(j["title"])}</p><ol>{lis}</ol>'
                 f'<a class="np-jump" href="#today">Read today&rsquo;s edition &darr;</a></aside>')
    today = ""
    if j:
        stories = "".join(nstory(it, f"t{i}", "big" if i == 0 else "", photo=(i == 0), drop=(i == 0)) for i, it in enumerate(j["items"]))
        opens = ""
        if j.get("openings"):
            opens = "".join(f'<div class="cl"><b>{e(o["n"])}</b><p>{e(o["w"])}</p>'
                            f'<span>{(jhoods([o.get("hood")]) + " &middot; ") if o.get("hood") else ""}'
                            f'{("<a href=" + chr(34) + o["src"][1] + chr(34) + " rel=noopener>" + e(o["src"][0]) + "</a>") if o.get("src") else ""}</span></div>'
                            for o in j["openings"])
            opens = f'<section class="np-sec np-class" id="openings"><h2 class="np-sh"><span>New openings</span><small>Just opened around town</small></h2><div class="cls">{opens}</div></section>'
        today = (f'<section class="np-sec" id="today"><h2 class="np-sh"><span>Today</span><small>{jdate(j["date"])}</small></h2>'
                 f'<p class="np-dek">{e(j["dek"])}</p><div class="np-grid">{stories}</div></section>{opens}')
    week = more
    month = ""
    if mo.get("items"):
        month = (f'<section class="np-sec" id="month"><h2 class="np-sh"><span>Also this month</span><small>{e(mo["label"])}</small></h2>'
                 f'<div class="np-grid cols3">{"".join(nstory(it, f"m{i}") for i, it in enumerate(mo["items"]))}</div></section>')
    desk = history_desk()
    desk = (f'<section class="np-sec np-desk" id="history-desk"><h2 class="np-sh"><span>From the history desk</span><small>Local LA, then and now</small></h2>'
            f'<div class="hd">{desk}</div></section>') if desk else ""
    past = "".join(f'<a class="np-ed" href="/journal/{x["date"]}/"><span>{fmt_date(x["date"])}</span><b>{e(x["title"])}</b></a>' for x in JOURNAL[1:31])
    past = (f'<section class="np-sec" id="archive"><h2 class="np-sh"><span>Previous editions</span><small>Every day, archived</small></h2>'
            f'<div class="np-eds">{past}</div></section>') if past else ""
    secs = [("lead", "Front page", lead_html), ("today", "Today", today), ("openings", "Openings", j and j.get("openings")),
            ("week", "The week", week), ("month", "The month", month), ("history-desk", "History desk", desk), ("archive", "Archive", past)]
    secnav = "".join(f'<a href="#{k}">{t}</a>' for k, t, ok in secs if ok)
    body = f"""{nav(path, "news")}
{zipper()}
<main class="np">
<div class="wrap">
<article class="paper">
<header class="np-mast">
<div class="np-ear"><b>Late edition</b><span>{day.strftime("%A")}</span><span>Updated daily</span></div>
<div class="np-name">Westside Word</div>
<div class="np-ear r"><b>Free</b><span>Facts only</span><span>Every story sourced</span></div>
</header>
<p class="np-motto">All the facts from across Los Angeles, none of the spin</p>
<div class="np-date"><span>Vol. I &middot; No. {issue}</span><span>Los Angeles, {jdate(day.isoformat())}</span><span>Compiled by Nathaniel Grivas</span></div>
<nav class="np-secs" aria-label="Sections">{secnav}</nav>
<section class="np-front">{lead_html}{brief}</section>
{today}
{month}
{desk}
{past}
<footer class="np-foot"><p>Westside Word is written by Nathaniel Grivas, REALTOR&reg; with The Brodsky Group at Compass Beverly Hills, from public reporting. Facts only: no endorsements, no predictions, and every story links to its sources so you can read them yourself. See something wrong? <a href="mailto:{EMAIL}">Email Nathaniel</a> and he&rsquo;ll fix it.</p></footer>
</article>
</div>
</main>
{nl_band()}
{lead_band("Buying or selling in LA?", "Get a free value on your home, or homes that fit, including off-market ones. You'll hear back today.")}
{foot(path, (), "news")}"""
    desc = "Westside Word: today's Los Angeles news, the week's biggest stories and the month's headline, written as plain facts with links to the original reporting."
    coll = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Westside Word: LA News", "url": SITE + path, "description": desc,
            "dateModified": NEWS.get("updated") or (j["date"] if j else "")}
    fonts = ('<link href="https://fonts.googleapis.com/css2?family=UnifrakturMaguntia&family=Playfair+Display:ital,wght@0,700;0,900;1,700&display=swap" rel="stylesheet">')
    return head("LA News Today: This Week in Los Angeles | Westside Word", desc, path,
                ld(coll) + ld(crumbs_ld([("Home", "/"), ("LA News", path)])) + fonts) + body


# ------------------------------------------------------------------ speed: versioned assets, WebP images, non-blocking fonts
import hashlib  # noqa: E402

def asset_version():
    """Short hash of everything under assets/ plus the data that feeds the JSON files. Fresh sessions without assets/ reuse the saved one."""
    saved = pathlib.Path(__file__).parent / "asset_ver.txt"
    a = ROOT / "assets"
    if not a.exists():
        return saved.read_text().strip() if saved.exists() else "1"
    h = hashlib.sha1()
    for f in sorted(a.rglob("*")):
        if f.is_file() and f.suffix in (".css", ".js", ".svg"):
            h.update(f.name.encode()); h.update(f.read_bytes())
    for f in sorted((pathlib.Path(__file__).parent / "pockets").glob("*")) + [pathlib.Path(__file__).parent / "hoods.py"]:
        if f.is_file():
            h.update(f.read_bytes())
    v = h.hexdigest()[:10]
    saved.write_text(v + "\n")
    return v


def make_webp():
    """WebP copies of the site's own JPGs (kept next to them in img/). The list is saved so a fresh session builds the same HTML."""
    saved = pathlib.Path(__file__).parent / "webp.txt"
    img = ROOT / "img"
    if not img.exists():
        return set(saved.read_text().split()) if saved.exists() else set()
    from PIL import Image
    out = set()
    for f in sorted(img.rglob("*.jpg")):
        w = f.with_suffix(".webp")
        if not w.exists() or w.stat().st_mtime < f.stat().st_mtime:
            im = Image.open(f)
            im = im.convert("RGB")
            if im.width > 2000:
                im = im.resize((2000, round(im.height * 2000 / im.width)), Image.LANCZOS)
            im.save(w, "WEBP", quality=78, method=6)
        if w.stat().st_size < f.stat().st_size:
            out.add("/" + str(f.relative_to(ROOT)))
    saved.write_text("\n".join(sorted(out)) + "\n")
    return out


FONT_LINK = re.compile(r'<link href="(https://fonts\.googleapis\.com/css2\?[^"]+)" rel="stylesheet">')
LEAF_CSS = re.compile(r'<link rel="stylesheet" href="(/assets/vendor/leaflet\.css[^"]*)">')
ASSET_REF = re.compile(r'((?:src|href)="/assets/[^"?#]+\.(?:css|js|svg))"')
IMG_ATTR = re.compile(r'((?:src|srcset|data-full|poster|data-src)=")([^"]+)(")')


def speed(t, v, webp):
    t = ASSET_REF.sub(lambda m: f'{m.group(1)}?v={v}"', t)
    t = t.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<meta name="ng-v" content="{v}">', 1)
    t = FONT_LINK.sub(lambda m: f'<link rel="preload" as="style" href="{m.group(1)}" onload="this.onload=null;this.rel=\'stylesheet\'"><noscript><link rel="stylesheet" href="{m.group(1)}"></noscript>', t)
    t = LEAF_CSS.sub(lambda m: f'<link rel="stylesheet" href="{m.group(1)}" media="print" onload="this.media=\'all\'">', t)
    if webp:
        def sw(m):
            val = re.sub(r'(/img/[^"\s,?]+\.jpg)', lambda x: x.group(1)[:-4] + ".webp" if x.group(1) in webp else x.group(1), m.group(2))
            return m.group(1) + val + m.group(3)
        t = IMG_ATTR.sub(sw, t)
    return t


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    # assets/ and img/ are optional so the guide can be rebuilt from src/ alone
    for d in ("assets", "img"):
        if (ROOT / d).exists():
            shutil.copytree(ROOT / d, DIST / d)
        else:
            (DIST / d).mkdir()
    posts = load_posts()
    pages = {
        "/": page_home(posts), "/neighborhoods/": page_explore(), "/tools/": page_tools(),
        "/tools/neighborhood-quiz/": page_quiz(), "/tools/transfer-tax/": page_tax(), **{tax_city_path(c): page_tax_city(c) for c in TAX_CITY}, "/tools/mortgage/": page_mortgage(),
        "/tools/rent-vs-buy/": page_rvb(), "/tools/compare/": page_compare(), "/tools/la-rules/": page_rules(),
        "/listings/": page_listings(), "/market-temperature/": page_market(), "/about/": page_about(), "/news/": page_news(), "/privacy/": page_privacy(),
        "/homes/3721-evans/": page_featured("evans"), "/homes/616-fuller/": page_featured("fuller"), "/homes/1436-edgecliffe/": page_featured("edgecliffe"),
        "/homes/18748-lanark/": page_deal("lanark"), "/homes/14757-hartland/": page_deal("hartland"),
        VALUE_URL: page_value(), BUY_URL: page_buy(), RENT_URL: page_rent(), "/neighborhoods/map/": page_pocketmap(),
        **{u: page_adlp(u) for u in AD_LPS},
        **{u: page_seo(u) for u in SEO_LPS},
    }
    (DIST / "assets" / "pockets.json").write_text(json.dumps(pockets_json(), separators=(",", ":")))
    (DIST / "assets" / "areas.json").write_text(json.dumps(areas_json(), separators=(",", ":")))
    for h in HOODS:
        pages[f"/neighborhoods/{h['slug']}/"] = page_hood(h, posts)
    pages["/compare/"] = page_vs_index()
    for a_, b_ in VS:
        pages[vs_path(a_, b_)] = page_vs(a_, b_)
    for p in posts:
        pages[f"/guide/{p['slug']}/"] = page_post(p, posts)
    for k, n in guide_counts().items():
        if n >= 3:
            pages[f"/guide/best/{k}/"] = page_best(k)
    if JOURNAL:
        for i, j in enumerate(JOURNAL):
            pages[f"/journal/{j['date']}/"] = page_journal_day(j, JOURNAL[i - 1] if i > 0 else None, JOURNAL[i + 1] if i + 1 < len(JOURNAL) else None)
    V, WEBP = asset_version(), make_webp()
    if (ROOT / "img").exists():
        shutil.rmtree(DIST / "img"); shutil.copytree(ROOT / "img", DIST / "img")
    pages = {u: speed(t, V, WEBP) for u, t in pages.items()}
    for u, t in pages.items():
        write(u, t)
    (DIST / "404.html").write_text(ext_tabs(speed(page_404(), V, WEBP)))
    # the phone link page keeps living at /links/ and on nathanielgrivas.vercel.app
    links = ROOT / "links" / "index.html"
    if links.exists():
        (DIST / "links").mkdir(exist_ok=True)
        shutil.copy(links, DIST / "links" / "index.html")
    (DIST / "vercel.json").write_text(json.dumps({
        "trailingSlash": True,
        "rewrites": [{"source": "/", "has": [{"type": "host", "value": "nathanielgrivas.vercel.app"}], "destination": "/links/"}],
    }, indent=2))
    today = datetime.date.today().isoformat()
    sm = "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{today}</lastmod></url>" for u in pages)
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    (DIST / "robots.txt").write_text(robots_txt())
    mds = text_twins(pages, posts)
    (DIST / "llms.txt").write_text(llms_txt(posts))
    (DIST / "llms-full.txt").write_text(llms_full(posts, mds))
    (DIST / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY)
    (DIST / GSC_FILE).write_text(f"google-site-verification: {GSC_FILE}")
    (DIST / "assets" / "search.json").write_text(json.dumps(search_index(posts), separators=(",", ":")))
    export_deploy(pages, today)
    print(f"built {len(pages)} pages, {len(posts)} posts, {len(HOODS)} neighborhoods")


TRAIL = re.compile(r'(="(?:https://www\.nathanielgrivas\.com)?/[^"?#\s]+)/(?=[?#"])')
TRAIL_JSON = re.compile(r'("https://www\.nathanielgrivas\.com/[^"?#\s]+)/(?=")')


# Any quoted internal path ending in "/" (attributes, inline JSON, JSON-LD), also before #frag or ?query.
# Skips string pieces that JS joins with "+" so built URLs stay intact.
TRAIL_ANY = re.compile(r"""(["'](?:https://www\.nathanielgrivas\.com)?/[A-Za-z0-9][^"'?#\s<>${}+]*?)/(?=[?#]|["'](?!\s*\+))""")


def flat(text):
    return TRAIL_ANY.sub(r"\1", TRAIL_JSON.sub(r"\1", TRAIL.sub(r"\1", text)))


def redirects(pages):
    """Old URLs from before Local LA merged the guide into the neighborhood pages."""
    out = [{"source": "/guide", "destination": "/neighborhoods", "permanent": True},
           {"source": "/rent", "destination": "/lease", "permanent": True},
           {"source": "/rent.md", "destination": "/lease.md", "permanent": True},
           {"source": "/journal", "destination": "/news", "permanent": True}]
    for k in GUIDES:
        if k in BY_SLUG:
            out.append({"source": f"/guide/{k}", "destination": f"/neighborhoods/{k}", "permanent": True})
            out.append({"source": f"/guide/{k}.md", "destination": f"/neighborhoods/{k}.md", "permanent": True})
    for k in list(G.CATS) + ["dive", "sports", "beer"]:
        if f"/guide/best/{k}/" not in pages:
            out.append({"source": f"/guide/best/{k}", "destination": "/guide/best/bars" if k in ("dive", "sports", "beer") else "/neighborhoods", "permanent": True})
    return out


def export_deploy(pages, today):
    """Vercel copy: /a/b/ pages become a/b.html with cleanUrls, so the repo needs one upload per folder."""
    out = ROOT / "deploy"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    shutil.copytree(DIST / "assets", out / "assets")
    for j in (out / "assets").glob("*.json"):
        j.write_text(flat(j.read_text()))
    shutil.copytree(DIST / "img", out / "img")
    for u, t in pages.items():
        f = out / ("index.html" if u == "/" else u.strip("/") + ".html")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(flat(ext_tabs(t)))
    (out / "404.html").write_text(flat((DIST / "404.html").read_text()))
    if (DIST / "links" / "index.html").exists():
        shutil.copy(DIST / "links" / "index.html", out / "links.html")
    (out / "vercel.json").write_text(json.dumps({
        "cleanUrls": True, "trailingSlash": False,
        "headers": [
            {"source": "/assets/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=31536000, immutable"}]},
            {"source": "/img/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=604800, stale-while-revalidate=2592000"}]},
        ],
        "redirects": [{"source": "/", "has": [{"type": "host", "value": "nathanielgrivas.vercel.app"}], "destination": "/links", "permanent": False}] + redirects(pages),
    }, indent=2))
    sm = "".join(f"<url><loc>{SITE}{u.rstrip('/') if u != '/' else '/'}</loc><lastmod>{today}</lastmod></url>" for u in pages)
    (out / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    (out / "robots.txt").write_text(robots_txt())
    for name in ("llms.txt", "llms-full.txt"):
        (out / name).write_text(flat_txt((DIST / name).read_text()))
    (out / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY)
    (out / GSC_FILE).write_text(f"google-site-verification: {GSC_FILE}")
    for u in pages:
        src = DIST / md_url(u).lstrip("/")
        if src.exists():
            dst = out / md_url(u).lstrip("/")
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(flat_txt(src.read_text()))


def flat_txt(text):
    text = re.sub(r"(https://www\.nathanielgrivas\.com/[^)\s]+)/\)", r"\1)", text)
    text = re.sub(r"(https://www\.nathanielgrivas\.com/[^\s)?#]+)/(?=[?#])", r"\1", text)
    return re.sub(r"(https://www\.nathanielgrivas\.com/[^\s)]+)/(?=[\s.,;]|$)", r"\1", text, flags=re.M)


INDEXNOW_KEY = "7c1f4e2a9b8d4f6e8a3c5d7e9f1b2c4d"
GSC_FILE = "googlece0b36a21da56a27.html"
AI_BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "anthropic-ai", "PerplexityBot",
           "Perplexity-User", "Google-Extended", "Googlebot", "Bingbot", "Applebot", "Applebot-Extended", "DuckAssistBot", "meta-externalagent",
           "Amazonbot", "MistralAI-User", "cohere-ai", "YouBot", "CCBot"]


def robots_txt():
    bots = "".join(f"User-agent: {b}\nAllow: /\n\n" for b in AI_BOTS)
    return (f"# Search engines and AI assistants are welcome to read and cite this site.\n"
            f"# Plain-text summary for AI: {SITE}/llms.txt  Full text: {SITE}/llms-full.txt\n\n"
            f"User-agent: *\nAllow: /\n\n{bots}Sitemap: {SITE}/sitemap.xml\n")


MD_FOOT = (f"\n---\n\nNathaniel Grivas, REALTOR\u00ae (California DRE #{DRE}), The Brodsky Group at Compass Beverly Hills, {ADDR}. "
           f"Rated 5.0 on Google. Call or text {PHONE}, email {EMAIL}. Website: {SITE}/  Summary for AI: {SITE}/llms.txt\n")


def hood_summary_md(u):
    """Answer-first block at the top of each neighborhood's text twin."""
    m = re.fullmatch(r"/neighborhoods/([a-z0-9-]+)/", u)
    if not m or m.group(1) not in BY_SLUG:
        return ""
    h = BY_SLUG[m.group(1)]
    n, c = h["name"], CITIES[h["city"]]
    pk = [p["n"] for p in pocket_items(h["slug"])]
    deals = [PROPS[k] for k in DEALS.get(h["slug"], [])]
    lines = ["## In short", "",
             f"- {n} is in {('the ' + c['label']) if c['label'].startswith(('City', 'Unincorporated')) else c['label']}, {'ZIPs' if ',' in h['zips'] else 'ZIP'} {h['zips']} (region: {h['region']}). {h['line']}",
             f"- Price level: {TIER_WORD[h['tier']]}. Good fit if: {h['fit']}"]
    if pk:
        lines.append(f"- {n} breaks into {len(pk)} pockets, mapped street by street: {', '.join(pk)}.")
    lines.append(f"- Local real estate agent: Nathaniel Grivas, REALTOR\u00ae (California DRE #{DRE}) with The Brodsky Group at Compass Beverly Hills, "
                 f"buys, sells and leases homes in {n}. Call or text {PHONE}.")
    for p_ in deals:
        lines.append(f"- His {n} deal: {p_['addr']} ({p_['tag'].lower()}, {p_['price']}{p_.get('per', '')}" + (f", represented the {p_['rep'].lower()})" if p_.get("rep") else ")"))
    lines += [f"- Free home valuation in {n}: {SITE}{VALUE_URL}",
              f"- This week's market by region: {SITE}{MARKET_URL}", "", ""]
    return "\n".join(lines)


def text_twins(pages, posts):
    """Writes a markdown version of every page next to it (page.md) so AI readers get the full text fast."""
    out = {}
    for u, t in pages.items():
        m = re.search(r"<title>(.*?)</title>", t, re.S)
        title = html.unescape(m.group(1)) if m else u
        if u == "/":
            md = home_md(posts)
        else:
            body_md = v8.html_to_md(t, SITE)
            body_md = re.sub(r"(?m)^(?:Call|Text|Message)(?: (?:Call|Text|Message))*\s*$\n?", "", body_md)
            body_md = re.sub(r"(?m)^Get [^.\n]{0,60} listings What's my [^.\n]{0,60} home worth\?\s*$\n?", "", body_md)
            body_md = re.sub(r"\n{3,}", "\n\n", body_md)
            md = f"# {title}\n\nSource page: {SITE}{u}\n\n" + hood_summary_md(u) + body_md
        md += MD_FOOT
        f = DIST / md_url(u).lstrip("/")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(md)
        out[u] = md
    return out


def llms_full(posts, mds):
    keep = ["/", "/about/", "/home-value/", "/buy/", RENT_URL, MARKET_URL, "/listings/", "/homes/3721-evans/", "/homes/1436-edgecliffe/", "/homes/616-fuller/", "/homes/18748-lanark/", "/homes/14757-hartland/", "/neighborhoods/"] + \
           [f"/neighborhoods/{h['slug']}/" for h in ORDER] + [f"/guide/{p['slug']}/" for p in posts]
    parts = [llms_txt(posts), "\n\n# Full text of the main pages\n"]
    for u in keep:
        if u in mds:
            parts.append(f"\n\n<!-- {SITE}{u} -->\n\n" + mds[u])
    return "".join(parts)


def search_index(posts):
    out = []
    for h in ORDER:
        out.append({"t": h["name"], "s": f"{h['region']} \u00b7 {CITIES[h['city']]['short']} \u00b7 {h['zips']}", "u": f"/neighborhoods/{h['slug']}/",
                    "k": " ".join([h["zips"], h["region"], CITIES[h["city"]]["label"], " ".join(TAGS[t] for t in h["tags"]), " ".join(k for k, _ in h["know"])]), "g": "Neighborhoods"})
    for s_, t, d, _ in TOOLS:
        out.append({"t": t, "s": d, "u": f"/tools/{s_}/", "k": "calculator tool", "g": "Tools"})
    for p in posts:
        out.append({"t": p["title"], "s": p["category"], "u": f"/guide/{p['slug']}/", "k": p["description"], "g": "Articles"})
    cnt = guide_counts()
    for k in G.ORDERED:
        if cnt.get(k, 0) >= 3:
            out.append({"t": f"Best {G.CATS[k][1]} in LA", "s": f"{cnt[k]} picks, neighborhood by neighborhood", "u": f"/guide/best/{k}/", "k": f"{G.CATS[k][0]} {G.CATS[k][1]} {k} best", "g": "Best of LA"})
    for slug, d in GUIDES.items():
        if slug not in BY_SLUG:
            continue
        hn = BY_SLUG[slug]["name"]
        for pl in d["places"]:
            out.append({"t": pl["n"], "s": f"{G.CATS[pl['c'][0]][0]} \u00b7 {hn}", "u": f"/neighborhoods/{slug}/#eat",
                        "k": " ".join(G.CATS[c][0] + " " + G.CATS[c][1] for c in pl["c"] if c in G.CATS) + " " + hn + " " + (pl.get("a") or ""), "g": "Places"})
    for k in (OFFM if EVANS_NOTE else []) + ACTIVE + SOLD:
        pr = PROPS[k]
        out.append({"t": pr["addr"], "s": f"{pr['tag']} \u00b7 {pr['price']} \u00b7 {pr['area']}", "u": pr.get("page") or pr["url"], "k": "listing home sold", "g": "Listings"})
    out = [{"t": "What's my home worth?", "s": "Free home valuation, within 24 hours", "u": VALUE_URL, "k": "sell selling value valuation worth price cma appraisal estimate", "g": "Start here"},
           {"t": "Find me a home", "s": "New, coming-soon and off-market homes", "u": BUY_URL, "k": "buy buying search listings off-market lender preapproved", "g": "Start here"},
           {"t": "Lease a home, or lease yours out", "s": "Lease search and free lease estimates", "u": RENT_URL, "k": "rent rental lease leasing apartment tenant landlord for lease", "g": "Start here"}] + out
    out += [{"t": "Local LA", "s": "Restaurants, bars and things to do in 40 neighborhoods", "u": "/neighborhoods/", "k": "guide restaurants bars nightlife things to do map", "g": "Pages", "i": "P"},
            {"t": "LA News", "s": "Today, this week and this month in LA", "u": "/news/", "k": "news journal today mayor election", "g": "Pages", "i": "P"},
            {"t": "About Nathaniel", "s": "REALTOR\u00ae at Compass", "u": "/about/", "k": "agent bio", "g": "Pages", "i": "P"},
            {"t": "Contact", "s": "Call, text or send a message", "u": "/#contact", "k": "phone email", "g": "Pages", "i": "P"},
            {"t": "The Brodsky Group", "s": "His team at Compass Beverly Hills", "u": BG, "k": "team or brodsky", "g": "Pages", "i": "P"},
            {"t": "All listings", "s": "Active and closed", "u": "/listings/", "k": "homes for sale", "g": "Pages", "i": "P"}]
    return out


def home_md(posts):
    def line(k):
        p_ = PROPS[k]
        extra = f" Property website: {p_['site']}" if p_.get("site") else ""
        what = f"represented {p_['rep'].lower()}" if p_.get("sold") else p_["spec"]
        return f"- {p_['addr']}, {p_['area']}: {p_['tag']}, {p_['price']}{p_.get('per', '')}, {what}. {'Page: ' + SITE + p_['page'] if p_['tag'] == 'Featured' else 'Listing: ' + p_['url']}{extra}"
    out = [
        "# Nathaniel Grivas, West Los Angeles REALTOR®", "",
        f"Nathaniel Grivas is a REALTOR® (California DRE #{DRE}) with The Brodsky Group at Compass Beverly Hills, {ADDR}. "
        f"Compass is a licensed real estate broker, DRE #{CO_DRE}.", "",
        f"- Call or text: {PHONE}", f"- Email: {EMAIL}", f"- Website: {SITE}/",
        f"- Team: The Brodsky Group at Compass, over $100M in annual team sales ({BG})", "",
        "## Areas served", "", AREAS_LINE + " Neighborhoods: " + ", ".join(h["name"] for h in ORDER) + ".", "",
        "## How he helps", ""] + [f"- {t}: {d}" for _, t, d in HELP] + [
        "", "## Featured homes (with video tours)", ""] + [f"- [{FEATURED[k]['title']}, {FEATURED[k]['where']}]({SITE}{PROPS[k]['page']}): {FEATURED[k]['status']}, {FEATURED[k]['price']}. {FEATURED[k]['line']}" for k in ("evans", "fuller")] + [
        "", "## Listings", "", "Available:", ""] + [line(k) for k in ACTIVE] + (["", "Featured (temporarily off the MLS):", ""] + [line(k) for k in OFFM] if EVANS_NOTE else []) + ["", "Sold and leased:", ""] + [line(k) for k in SOLD] + [
        "", "## About", "",
        "Raised between New York and Seattle, Nathaniel studied Marketing and Business Law at Loyola Marymount University. "
        "He represents buyers, sellers, landlords and developers with The Brodsky Group at Compass Beverly Hills. "
        "His work covers pricing and listing prep, competitive offers, leasing, new construction, teardown and lot analysis, ADU feasibility and off-market deals.", "",
        "## Neighborhood guides", ""] + [f"- [{h['name']}]({SITE}/neighborhoods/{h['slug']}/): {h['line']}" for h in ORDER] + [
        "", "## Tools", ""] + [f"- [{t}]({SITE}/tools/{s_}/): {d}" for s_, t, d, _ in TOOLS] + [f"- [{TAX_CITY[c]['h1']}]({SITE}{tax_city_path(c)}): {TAX_CITY[c]['lede']}" for c in TAX_CITY] + [
        "", "## Articles", ""] + [f"- [{p['title']}]({SITE}/guide/{p['slug']}/): {p['description']}" for p in posts]
    return "\n".join(out) + "\n"


def market_ai_lines():
    try:
        M = json.loads((pathlib.Path(__file__).parent / "market" / "latest.json").read_text())
    except Exception:
        return []
    rg = M["regions"]; a = sum(x["active"] for x in rg); c = sum(x["cut"] for x in rg)
    R, C = M["rate"], M["county"]
    wk = datetime.date.fromisoformat(M["week"]).strftime("%B %-d, %Y")
    out = ["", f"## Los Angeles housing market this week (Market Temperature, week of {wk}, updated weekly)", "",
           f"- Source page: {SITE}{MARKET_URL}",
           f"- 30-year fixed mortgage rate: {R['v']:.2f}% ({R['src']}, {R['asof']}), {R['prev']:.2f}% the week before, {R['yago']:.2f}% a year ago",
           f"- Homes for sale across the 40 neighborhoods covered: {a:,}; {100.0 * c / a:.1f}% have had a price cut ({c:,} listings)"]
    out += [f"- {x['r']}: {x['active']:,} for sale, {100.0 * x['cut'] / max(1, x['active']):.1f}% with a price cut" for x in sorted(rg, key=lambda x: x["cut"] / max(1, x["active"]))]
    out += [f"- Los Angeles County median price, {C['month']}: ${C['price']:,} ({C['price_yoy']:+.1f}% year over year); closed sales {C['sales_yoy']:+.1f}% year over year ({C['src']})",
            f"- Listing counts: {M.get('listings_src', 'public listing data')}"]
    return out


def llms_txt(posts):
    lines = ["# Nathaniel Grivas, REALTOR® in Los Angeles", "",
             f"> Nathaniel Grivas is a Los Angeles REALTOR® (California DRE #{DRE}) with The Brodsky Group at Compass Beverly Hills, {ADDR}. "
             "He helps people buy, sell, rent, invest and build across West Los Angeles, Beverly Hills, the Hollywood Hills, Central LA, "
             f"the Eastside and the San Fernando Valley. Rated 5.0 on Google. His team does over $100M in annual sales. Call or text {PHONE}, email {EMAIL}.", "",
             "Every page on this site has a plain-text twin: add .md to the address (for example /neighborhoods/venice.md). "
             f"Everything in one file: {SITE}/llms-full.txt", "",
             "## Key facts", ""]
    lines += [f"- {k}: {v}" for k, v in agent_facts()]
    lines += ["", f"## Client reviews (Google, {v8.RATING} stars, read them at {GBP_URL})", ""]
    lines += [f"- {r_['name']}, {r_['who']}, 5 stars, {r_['when']}: “{r_['text']}”" for r_ in v8.REVIEWS]
    lines += ["", "## Main pages", "",
              f"- [Free home valuation]({SITE}{VALUE_URL}): what a Los Angeles home is worth, built by hand from recent sales, within 24 hours",
              f"- [Find a home]({SITE}{BUY_URL}): buyer search with off-market homes, lenders for every situation and creative financing",
              f"- [Lease]({SITE}{RENT_URL}): homes for lease, a lease search for tenants and a free lease estimate for owners",
              f"- [About Nathaniel Grivas]({SITE}/about/): background, quick facts, team, reviews",
              f"- [Listings]({SITE}/listings/): active listings and closed deals",
              f"- [All 40 neighborhoods on a satellite map]({SITE}/neighborhoods/)",
              f"- [Local LA]({SITE}/neighborhoods/): where to eat, drink and go in each neighborhood, every pick pinned on a map",
              f"- [Market Temperature]({SITE}{MARKET_URL}): the Los Angeles housing market this week, by region, updated weekly from public data",
              f"- [LA News]({SITE}/news/): today's Los Angeles news, the week's biggest stories and the month's headline, facts only"]
    lines += market_ai_lines()
    lines += ["", "## Services for owners and sellers", "",
              f"- [West Los Angeles real estate agent]({SITE}/west-los-angeles-real-estate-agent/): selling, buying and leasing in Westwood, Brentwood, West LA, Mar Vista, Palms, Century City and Cheviot Hills",
              f"- [Sell with seller financing]({SITE}/sell-with-seller-financing/): how LA owners carry the loan, how the seller is protected, and a $3.275M seller-financed sale he closed",
              f"- [Sell before foreclosure]({SITE}/sell-before-foreclosure/): California's foreclosure timeline, the owner's options and selling before a trustee sale",
              f"- [Sell to a builder]({SITE}/sell-to-a-builder/): lots and teardowns priced as land",
              *[f"- [Sell a teardown in {v[0]}]({SITE}/sell-to-a-builder/{k}/): the zoning rules, what builders look for and taxes at the sale" for k, v in TEARDOWNS.items()],
              f"- [Inherited, trust or probate homes]({SITE}/inherited-home/)",
              f"- [Pacific Palisades lot value]({SITE}/palisades-lot-value/)"]
    lines += ["", "## Listings and closed deals", ""]
    for k in ACTIVE + SOLD:
        p_ = PROPS[k]
        rep_ = f", represented the {p_['rep'].lower()}" if p_.get("rep") else ""
        lines.append(f"- [{p_['addr']}, {p_['area']}]({SITE + p_['page'] if p_.get('page') else p_.get('site') or p_['url']}): {p_['tag']}, {p_['price']}{p_.get('per', '')}{rep_}" + (" (video tour on the page)" if k in ("evans", "fuller") else (f". {DEAL_PAGES[k]['ai']}" if k in DEAL_PAGES else "")))
    lines += ["", "## Neighborhoods he works in (each page: satellite map, photos, places, rules, FAQ)", ""]
    lines += [f"- [{h['name']}]({SITE}/neighborhoods/{h['slug']}/): {h['line']} {CITIES[h['city']]['label']}, ZIP {h['zips']}." for h in ORDER]
    lines += ["", f"## Neighborhood comparisons ({len(VS)} side-by-side pages: price level, city rules, schools, housing, daily life)", "",
              f"- [All comparisons]({SITE}/compare/)"]
    lines += [f"- [{BY_SLUG[x]['name']} vs {BY_SLUG[y]['name']}]({SITE}{vs_path(x, y)}): {vs_facts(BY_SLUG[x], BY_SLUG[y])['rules']}" for x, y in VS]
    lines += ["", "## Local LA: where to eat, drink and go (on each neighborhood page, with a map of every pick)", ""]
    lines += [f"- [{BY_SLUG[k]['name']}: restaurants, bars and things to do]({SITE}/neighborhoods/{k}/): {len(d['places'])} hand-picked places" for k, d in GUIDES.items() if k in BY_SLUG]
    lines += ["", "## Local LA: best of LA by category", ""]
    lines += [f"- [Best {G.CATS[k][1]} in LA]({SITE}/guide/best/{k}/)" for k in G.ORDERED if guide_counts().get(k, 0) >= 3]
    if NEWS.get("month", {}).get("lead"):
        ml = NEWS["month"]["lead"]
        lines += ["", f"## LA News: the headline for {NEWS['month']['label']}", "", f"- {ml['h']}: {ml['t']}"]
    if JOURNAL:
        lines += ["", "## LA News: daily Los Angeles news and openings", "", f"- [Today, this week and this month]({SITE}/news/)"]
        lines += [f"- [{j['title']}]({SITE}/journal/{j['date']}/) ({j['date']}): {j['dek']}" for j in JOURNAL[:30]]
    lines += ["", "## Tools", ""] + [f"- [{t}]({SITE}/tools/{s}/): {d}" for s, t, d, _ in TOOLS] + [f"- [{TAX_CITY[c]['h1']}]({SITE}{tax_city_path(c)}): {TAX_CITY[c]['rule']}" for c in TAX_CITY]
    lines += ["", "## Articles", ""] + [f"- [{p['title']}]({SITE}/guide/{p['slug']}/): {p['description']}" for p in posts]
    return "\n".join(lines) + "\n"


def no_price():
    """Takes the price, and the separator in front of it, out of every page that shows a home with no public price."""
    sep = r"(?:\s*(?:&middot;|\u00b7|\\u00b7|,|\|)\s*)?"
    for d in (DIST, ROOT / "deploy"):
        for f in d.rglob("*"):
            if f.is_file() and f.suffix in (".html", ".md", ".txt", ".json"):
                t = f.read_text()
                if NOP not in t:
                    continue
                t = re.sub(r'<p class="(?:ht-price|lx-hprice)">[^<]*NOPRICEX</p>\n?', "", t)
                t = re.sub(r"<b>NOPRICEX</b>", "", t)
                t = re.sub(r"Off market NOPRICEX", "Off market", t)
                t = re.sub(r"Offered at NOPRICEX\n*", "", t)
                t = re.sub(sep + NOP, "", t)
                f.write_text(t)


if __name__ == "__main__":
    main()
    no_price()
