# The LA Guide: research runbook

The guide lives in `src/guide/<neighborhood-slug>.json`, one file per neighborhood. `python3 src/build.py` turns them into:
- `/guide/` hub, `/guide/<slug>/` neighborhood guides, `/guide/best/<category>/` citywide pages
- a link from each `/neighborhoods/<slug>/` page to its guide, plus entries in llms.txt and the sitemap

Neighborhood slugs come from `src/hoods.py` (HOODS). A guide file's `slug` must match one.

## JSON schema
{"slug": "venice", "updated": "YYYY-MM-DD", "intro": "2 sentences, plain English",
 "sources": {"key": ["Publisher: Title", "https://url"]},
 "places": [{"n": "Name", "c": ["primary-category", "other", ...], "a": "street address or street",
             "p": "$ | $$ | $$$ | $$$$ | Free", "w": "why people go (1-2 sentences)",
             "o": "what to order / what to do / when to go", "s": ["source keys"]}]}

Categories (first one is where the card is listed; all are used for the citywide pages):
coffee breakfast brunch lunch dinner date pizza tacos seafood sushi bakery healthy cheap
bars dive wine beer rooftop sports latenight
music comedy film museum art landmark park hike beach shop market fitness golf kids dogs spa

## Writing rules (non-negotiable)
- Everything in our own words. Never paste or closely mirror review text. No quotes.
- Say what reviewers consistently praise or warn about, then a concrete order/do line.
- Only include places a current source supports. Drop anything a source marks closed.
  Prefer sources updated in the last 18 months; older lists need a second, newer source.
- Every place lists at least one source key; every source key resolves to a real URL.
- No em dashes. Short sentences. Prices as $ to $$$$.
- Fair housing: describe places, never the kind of people who live in a neighborhood.

## Research method (per neighborhood)
A place gets in only if it passes two tests: real people rate it highly, and it is open today.

1. Critics for the shortlist: The Infatuation neighborhood guide (WebFetch, compact table),
   Eater LA, LA Times 101, Time Out, Michelin, LA Taco, LAist. Find exact URLs with WebSearch
   first; guessed Infatuation/Time Out URLs usually fail.
2. Bars: The Infatuation or Time Out bar guide for the area.
3. Things to do: Time Out / Discover LA / city tourism pages for parks, museums, shops, venues.
4. Real-people check (the most important step): Google reviews through the places_search tool
   (Google Places). Run category queries ("brunch Venice Los Angeles", "dive bars Silver Lake")
   to find well-loved places critics missed, and name queries to verify each shortlisted place.
   Use rating, review count, hours and the review text to decide who gets in and what locals
   praise or warn about. Rule of thumb: 4.4+ with 150+ reviews, or 4.6+ with 50+ for small spots.
   Drop anything Google shows as closed. Never put Google stars, counts or review text on the
   site; the write-up stays in our own words. A local favorite that only Google covers can still
   get in: give it the neighborhood's "gm" source key
   (["Google Maps reviews (local favorites Nathaniel checked)", "https://www.google.com/maps/search/?api=1&query=<Area>+CA"])
   and keep its write-up to plain facts about the place.
5. Reddit and Yelp: both ban automated reading and the fetch tool refuses them. Do not route
   around that (no browser, no mirror sites). Get the Reddit consensus secondhand from articles
   that round up Reddit picks (Chowhound, Tasting Table, etc.) and from local forums and tip
   sites: Food Talk Central, Foursquare tips, Atly.
6. Aim for 30 to 50 places across eat, drink and do.

## Monthly refresh (1st of each month)
Re-check every neighborhood: confirm each place is still open (Google places_search, critics'
closure notes), remove closures, swap out weak ones, and add places that opened in the last few
months once real people rate them highly (same bar as above). Openings that are only weeks old go
in the LA Journal first, not the guide. Update `updated` on every file you touch.

## The LA Journal (daily, evening)
The journal is the daily edition of **Westside Word**, the name of the LA news page at /news/ (it was the Local LA
Ledger until Dec 26, 2026) and of Nate's Instagram page, @westsideword. One research pass, two outputs: the edition
for the website (this section) and the post ideas for the Instagram (the next section, "Westside Word feed"). Do both
every run. The website comes first; the feed never holds it up.
One file per day: src/journal/YYYY-MM-DD.json
  {"date","title","dek","items":[{"tag","h","t","hoods":[slugs],"src":[[outlet,url]]}],
   "openings":[{"n","hood","w","src":[outlet,url]}]}
- 6 to 10 items about Los Angeles that day. Check every beat below, then keep what matters most to people living in
  the areas Nate covers (West LA, Beverly Hills, the Valley, Hollywood to Silver Lake, the beach cities).
- Beats to check every run: the headline everyone in LA is talking about; weather, surf and beach conditions; transit
  and road closures; real estate and housing; restaurants and bars; nightlife and DJs; music and concerts; film, TV,
  comedy and pop-ups; events, farmers markets and flea markets; sports and golf; luxury (Aman, One Beverly Hills,
  Rodeo Drive, hotels, private clubs, record sales); and what somebody who just moved here would want to know.
- At least two items every day are things a person can go do, eat, drink or see in the next seven days, with the
  date, the place and the price. On Wednesday and Thursday, cover the weekend.
- `h` and `t` are our own words: 2 to 4 short sentences, plain facts, no quotes, nothing copied or
  closely paraphrased. Always link the original reporting in `src` (1 to 3 outlets).
- Tag `hoods` with neighborhood slugs from src/hoods.py when an item is about one; the item then
  shows on that neighborhood's guide page under "in the news".
- `openings`: notable new restaurants or bars in our neighborhoods (Infatuation's New Openings,
  Eater LA, Time Out). They go in the journal, not the guide, until they earn strong reviews.
- Neutral on politics: report what happened, no opinions. No crime-victim details, no private people.
- Fair housing: describe places and events, never the people who live somewhere.
- Never use em dashes. Search the web for every item; never write news from memory.

## Westside Word feed (daily, right after the journal)
Nate, Dec 26, 2026: "I want everyone in LA to follow it when they land in LA ... This is the place to find out
everything all at once." The journal's research feeds @westsideword, which posts far more than one story a day.
The Westside Word chat designs the posts and Nate decides what goes up. This run only fills the feed: never post,
never sign in to Instagram or Buffer, never message anyone.

**Who it's for:** people 20 to 40 in LA, older if they have money. Downtown west to the ocean, Malibu to the South Bay,
plus Hollywood, West Hollywood, Silver Lake and the Valley when it's big enough.
**What belongs:** the headline everyone is texting about, nightlife, restaurants, entertainment, music, events, farmers
markets, surf, weather, golf, sports, rich LA (Aman, Beverly Hills, record sales, hotels, private clubs), LA history
that ties to something happening now, and what a new arrival needs to know.
**What doesn't:** anything a 25-year-old wouldn't send to a friend tonight. No filler, no press-release openings, no
policy stories unless they change somebody's weekend, rent or commute.

**The bar went up on Dec 26, 2026.** Nate: "like even the news stories aren't even that good." What was checked that day:
on secret.losangeles (1.3M), the two plain phone clips with one line of text had 145k and 235k views, while eight
designed covers averaged about 91k. onlyindade and whatisnewyork (2.1M each) run mostly on phone footage people send in.
- FOOTAGE FIRST. An idea only counts if there is real video or a real photo of the actual thing, or Nate or a friend could
  film it on a phone in the next two days. Say which in photos[0].s: "Film it: ..." with the place and what to get, or
  "Ask for it: ..." with the venue or creator to ask, or "Have it: ..." with the source. No renderings, no stock stand-ins.
- PHOTO QUALITY (Nate, Dec 26: "it needs to be perfect before I see it"): list a photo only if you opened its page and the
  original is at least 1620x2025 after a 4:5 crop, sharp, well lit, with no watermark and nothing distracting. Put the
  pixel size in c. If the best photo is only okay, use "Film it" or "Ask for it" instead, or drop the idea.
- STORY TEST, all four: a 25-year-old would text it to a friend tonight; it has one odd, specific detail; it could only
  happen in LA; it can be said in one sentence with no setup. Good: a Torrance restaurant built around King's Hawaiian
  rolls, a kitchen supply store hidden under Koreatown, a mansion sold at an auction in Pomona. Bad: weather roundups,
  ticket announcements, event listings, hotel renderings, "X is now open".
- Fewer is better: 5 to 8 ideas that pass beat 12 that don't. Send none from a beat that has nothing good.

**Two tracks since Dec 26, 2026, 8:35 PM.** Nate wants at least 2 news posts a day and 4 to 5 history reels a week, both
fed by this run.
- NEWS: at least 4 of the ideas are things happening in LA today or tomorrow that a stranger would text to a friend, from
  at least 3 different beats, so the best 2 can be built the next morning. Set "kind": "news". What worked: "LA's speed
  cameras just started sending real tickets" and "The Rose Parade could get rained on two years in a row".
- PHOTOS FOR NEWS: public agency photos count when they show the actual event or place (Caltrans, CHP, NASA, National Park
  Service, U.S. military photos on dvidshub.net, which are public domain and cover most big LA events). A licensed Unsplash
  or Pexels photo counts only when it is the exact street, building or beach in the story. Put the page address in u.
- HISTORY REELS: every run adds exactly 3 more ideas with "lane": "LA history" and "kind": "reel". Nate picks one and the
  surfer tells it. Each needs a real "wait, what?" fact about a place people still go, two sources, and old photos in a
  library archive (USC, LAPL, UCLA, Library of Congress, Calisphere). Put the archive page in photos[].u. Never repeat a
  story already in the feed. These 3 are on top of the news ideas.

How to pick: start from "what story will people care about?", then research it, then write the post backwards from
that. Don't start from a list of articles. Best first, no more than 3 from one beat.

Where it goes: Nate's HQ dashboard. Load ToolSearch "select:mcp__claude-artifacts__db_query,mcp__claude-artifacts__db_write".
1. db_query slug "b181bcb0-51a7-478a-a311-978583e68f1b", collection "westside", limit 200. Never repeat a story that's
   there unless something new happened. Ideas Nate marked "skip" show what he doesn't want; "pick" and "posted" show
   what he does.
2. db_write one "set" per idea, no ifVersion, path "westside/<date>-<two digit rank>", for example westside/2026-12-27-01:
   {"date": today, "rank": 1, "from": "LA Journal", "lane": one of "Headline", "Going out", "Eat and drink", "Music",
    "Rich LA", "Outside", "Sports", "Weekend", "New to LA", "LA history",
    "hook": the cover line, 12 words at most, the whole story in one line, "key": the 1 to 4 words of it to print in yellow,
    "slides": 3 more slides, each one plain sentence of 18 words at most, that tell a story in order,
    "cap": the caption, 2 to 5 short sentences with the useful details (address, date, price, how to get in),
    "facts": every number, date and name used, one per line,
    "photos": one per slide, [{"s": what the picture must show, "u": page where a usable one lives or "", "c": credit or license}],
    "till": the last day it's worth posting (YYYY-MM-DD), "hood": neighborhood name,
    "kind": "news" or "reel" (leave it out for anything else),
    "src": [[outlet, url]], 2 sources for anything surprising, "hold": true when it accuses a real person or business of
    something, else false, "status": "new"}
3. If the tool is missing or the write fails, save the same list as src/westside/<date>.json, upload it with the
   journal, and say in the final message that the feed is waiting there.

Rules for ideas:
- Every fact comes from this run's search results. Check dates twice: a 2025 page is not a 2026 event.
- Photos: a new picture on every slide, and it has to be the real place, person or thing in the story. Usable sources:
  Pexels, Unsplash, Wikimedia Commons, public agencies (Caltrans, CHP, USGS, NASA, National Park Service), library
  archives, and a venue's own press photos. Never list a news photographer's picture. For a famous person write
  "Nate supplies" in u.
- Our own words. No quotes from articles, no em dashes. Sources stay in src, never on a slide.
- Neutral on politics. No crime-victim details, no private people, nothing about who lives in an area.
- It isn't a real estate page yet: don't mention Nate, The Brodsky Group, Compass or homes for sale by him.
In the closing message to Nate, after the journal link, add one line: "Westside Word: N new post ideas in HQ" plus the top
three hooks.

## Commit tips
Vercel's free Hobby plan allows 100 deployments per rolling 24 hours, and every GitHub commit
triggers one. Past that, commits still land on main but the site stops updating until the window
resets; the next commit after that deploys everything. Keep each run to about 10 commits or fewer:
one commit per folder, never one per file.
Keep GitHub commit summaries under 50 characters. Longer ones show a ProTip that shifts the
layout and the Commit button click can miss. Check github.com/nategrivas/nathanielgrivas/commits/main
after uploading.

## Running it from a fresh session
1. mkdir -p /home/claude/site && cd /home/claude/site
2. Download every path in src/MANIFEST.txt from
   https://raw.githubusercontent.com/nategrivas/nathanielgrivas/main/<path> (curl -fsSL).
   Also fetch links.html into links/index.html.
3. Research and edit src/guide/*.json per this runbook.
4. python3 src/build.py   (assets/ and img/ are optional; the live site already has them)
5. python3 src/changed.py  prints every deploy file that differs from main, grouped by folder,
   with the GitHub upload URL for each folder.
6. Upload each folder's files in Chrome at github.com/nategrivas/nathanielgrivas/upload/main/<folder>
   (file_upload takes at most 32 files and 3.8MB per call; call it again on the same page to add
   more before committing). Run find again after every page load: element refs change. Commit
   straight to main. Vercel deploys in about 30s.
7. Upload any changed src files the same way (src, src/guide), and add new paths to MANIFEST.txt.

## Site v8 notes (Nov 26, 2026)
- Light editorial theme (assets/style.css, v8 block at the end). Dark is kept for the home hero, the films, photo overlays and the footer.
- Every page has a plain-text twin next to it (page.md). When you upload a folder, upload the .md files with the .html files in the same commit.
- llms.txt, llms-full.txt, robots.txt and the IndexNow key file are built at the root. Upload them with the root files.
- Google reviews live in src/v8.py (REVIEWS). When a new Google review appears, add it there, rebuild and upload everything that changed.
- Neighborhood satellite maps are Google Maps embeds (satellite view) that load on scroll; aerial photos come from USGS (public domain).
- GitHub upload: after clicking Commit changes, wait for "Processing your files" to finish before leaving the page, or the commit is lost.

## Site v9 notes (Nov 26, 2026): conversion
- Two lead flows in assets/lead.js: "value" (home valuation) and "buy" (buyer search). The lead is emailed the moment they give name, phone and email; the optional questions after that go out as a second "details" email.
- Landing pages for ads: /home-value/ and /buy/ (lp_shell in build.py). Every other page ends in lead_band() with both flows as tabs; neighborhood and guide pages also get cta_strip() mid-page.
- Ad tracking: set GTAG_ID and META_PIXEL at the top of build.py once the ad accounts exist. lead.js fires generate_lead / Lead events when those tags are present.
- Forms go through FormSubmit to nate.grivas@compass.com. If leads stop arriving, check the inbox for an "Activate FormSubmit" email.
- Vercel Hobby rate limits deploys after a burst; failed commits show "Deployment rate limited". Upload a new src/DEPLOY_PING.txt later and the next deploy that goes through publishes all of main.

## Site v10 notes (Local LA, news, public-record prefill)
- Neighborhoods and the guide are one section now, "Local LA". The guide lives on each `/neighborhoods/<slug>/`
  page (map of every pick + sections). `/guide/<slug>/` and `/guide/` 301 to the neighborhood pages; articles stay at
  `/guide/<post>/` and best-of pages at `/guide/best/<cat>/` (only categories with 3+ picks are built).
- Sections on a neighborhood page (guide_build.SECTIONS): Coffee & breakfast, Lunch & casual, Dinner, Nightlife,
  Culture & shows, Parks & outdoors, Shops. Rule: no section shows with fewer than 3 picks. Thin sections are topped up
  with picks from neighborhoods within 2.5 miles ("Next door in ..."), then merged ("Dinner & drinks", "Things to do").
- Nightlife is only the hottest scenes and the classiest rooms. No dive bars, sports bars or beer bars (those
  categories are retired). A bar gets in if it's a see-and-be-seen spot or a polished cocktail/hotel/rooftop room.
- Pins: each place can carry `"ll": [lat, lng]`. The map shows once a neighborhood has 3+ pinned places; until then the
  page keeps the satellite view. Geocode new places (Nominatim/OSM, 1 request per second) and add `ll` when you add them.
- LA News (`/news/`): Today = the latest journal file. This week and This month come from `src/news.json`
  (`week.items`, `month.lead`, `month.items`), same item format as the journal. Refresh the week every Monday and the
  month's headline on the 1st, plus any time a bigger story lands. Facts only, every item sourced, no opinions.
- Home value flow: after the address, lead.js looks up the LA County parcel (beds, baths, sq ft, lot, year built) and
  SCAG zoning in the visitor's browser and asks them to confirm. The lead email includes APN, zoning and whether the
  owner confirmed or corrected the record.

## Site v11 notes (Nov 26, 2026)
- History lessons live in src/history/{slug}.json (see src/history.py for the shape). "story_first": true puts the story right after the overview (hill and residential pages); otherwise it sits after the guide. Did-you-know pairs also feed the page's FAQPage schema and the News page "history desk".
- Guide heading switches to "near {n}" automatically when more than half the picks are borrowed from next door.
- News page is Westside Word (newspaper front page; called the Local LA Ledger until Dec 26, 2026). The moving ticker (zipper) pulls headlines from news.json and the latest journal file; it also shows on Local LA via journal_teaser().
- .wrap is 1640px max so the site fills large screens. Keep reading text capped by its own max-width, not by .wrap.
- About: never put a small single-deal dollar figure next to the $100M+ team number. Lead with both sides represented, 15.6% over asking (7 offers in 9 days), and the brand-new Los Feliz team listing (no price while it is off the market).

## Market Temperature (weekly, /market-temperature/)
Files: src/market/regions.json (how each region is queried), src/market/latest.json (this week), src/market/history.json (one entry per week, newest last). build.py page_market() renders them.

1. Listings (Zillow connector, zillow_property_search). For each region in regions.json run two searches:
   - active: propertyFiltersRequest {"forSaleListingStatuses": ["active"], "homeTypes": ["singleFamily", "condo", "townhome"]}
   - reduced: the same filters plus "saleShowOnly": ["priceReduction"]
   Region with "names": pass each name as propertySearchRegions [{"name": n, "regionDisplayName": n}]. Region with "wkt": pass it as customPolygonWKT. Never change the region definitions, so weeks stay comparable.
   Record the "Found N properties" count of each search as active and cut.
2. Mortgage rate: Freddie Mac PMMS (freddiemac.com/pmms or its weekly GlobeNewswire release). Record v (30-year fixed), prev (prior week), yago (a year ago), asof (survey date), url.
3. LA County: the latest monthly C.A.R. figure for Los Angeles County existing single-family homes (price, YoY and MoM change; sales YoY and MoM change), with the month, source and URL. Keep last week's values if no new month is out.
4. Write latest.json with "week" = today's date (YYYY-MM-DD), the numbers above, and "take": 3 or 4 short, neutral sentences about what changed. No forecasts, no hype words, no advice. Do not repeat any number already shown in the cards or the region table (rate, homes for sale, share reduced, county price, county sales); describe direction and which regions lead or lag instead.
5. Append {"week", "rate", "regions"} to history.json (replace the entry if the week already exists).
6. Build and publish per "Running it from a fresh session". Changed deploy files: market-temperature/, sitemap.xml, llms files. Upload src/market/*.json too.

## 3721 Evans is back on the site as "Featured" (Dec 26, 2026, Nate: "put it back on the website with the old price")
It came off the MLS on Dec 17, 2026 and relists in January. The site shows it with its photos and $4,800,000, tagged "Featured", with one line: "Temporarily off the MLS. Ask Nathaniel about availability." Do not write "For sale" or "Active" on it until it is back on the MLS, or Nate says Or confirmed the seller OK'd public marketing. No Compass link until then (Compass shows the 2015 sale on that page). When it relists, set EVANS near the top of src/build.py to ("For sale", new price, new price), fix the Compass link, update its card in links.html, and rebuild.

## links.html is edited by hand (Dec 26, 2026)
The QR code page (/links) is NOT rebuilt by src/build.py. Whenever a listing changes status or price, edit links.html too: Active Listings holds only homes that are for sale, for lease or coming soon, and leased or sold homes move to Recent Transactions. Check it with: grep for the address and the price in links.html.
