---
name: reference-deck
description: Build a proven-ad reference deck PDF from competitor ads. Fetches long-running ads from the public Meta Ad Library across several countries, downloads the videos with yt-dlp, watches and checks every one, and writes a shot-by-shot brief per ad for a video editor or shoot crew. Use for "reference deck", "ad teardown", "swipe file", or a creative brief built from competitor ads.
allowed-tools: Read Write Glob Bash
---

# Proven-Ad Reference Deck

For a research table of competitor ads (no deck), use the [`competitor-ad-research`](https://github.com/vishant-art/competitor-ad-research) skill.
This skill is for the printed deck a shoot crew works from.

Pull competitor ads that are already making money, throw out the ones that are not really
theirs, and turn the survivors into a brief a shoot crew can film this week.

You fetch the ads, you look at them, you write the deck, you render the PDF. The user never
takes a screenshot and never opens a print dialog.

## Step 1 — Ask what to pull

One short message. Ask for:

- **The competitor.** Best is their Ad Library page URL, which contains an exact page ID
  (`facebook.com/ads/library/?...&view_all_page_id=123456789`). A page *name* also works but
  is fuzzy. If they have neither, take a category search term instead.
- **Countries.** Default: `US,GB,KR,AU` plus their own market (two-letter codes only; `ALL` is not accepted). See "Why search more than one country" below.
- **Minimum days live.** Default 90. Under 14 days means still testing; 200+ is evergreen.

You can take several competitors. Run the fetch once per competitor.

## Step 2 — Fetch, across countries, with the videos

```bash
python3 "$CLAUDE_SKILL_DIR/scripts/fetch.py" --page-id 123456789 --country US,GB,KR,AU,IN \
  --min-days 90 --keep 12 --videos
```

Use `--page "Name"` if you only have a name, or `--query "dog food"` for a category sweep.
This writes `shots/01.jpg…`, `videos/<library id>.mp4` for video ads, and `ads.json`
(advertiser, days_live, countries, ad library url, ad copy, CTA, landing page — already
filled in, never retype these). No API key or token is used.

The fetch uses `meta-ads-collector`, an unofficial third-party Python library (not made or
supported by Meta). It reads the same internal API the Ad Library website uses, so it can
break without warning when Meta changes the site. Install it in a virtual environment.

**Why search more than one country.** In many markets the local results for a category are
mostly copycats and drop-shippers rerunning the same few ads. The ads that first proved a
structure often run in the US, UK, Korea or Australia. In our own work, adapting a foreign
structure to the local buyer gave better story ads than copying the local copycats. An ad that runs in several
countries for a long time is stronger proof than one that runs long in one.

- `NO_COLLECTOR` → the library is missing. Tell them to run `pip install meta-ads-collector`
  (ideally inside a virtual environment) and say it is unofficial.
- `NO_YTDLP` → `pip install yt-dlp`, or run without `--videos` and download by hand (below).
- `NO_ADS` → lower `--min-days`, or the page name matched nothing. Suggest the page ID.
- Warnings about `doc_id` are normal. The library reverse-engineers Meta's internal API, so
  it can break when Meta changes things. If it fails outright, say so plainly — do not
  fall back to inventing ads.

**Downloading a video by hand.** If a video did not come down, or you found an ad in the
browser, download it by its library id:

```bash
yt-dlp -o "videos/%(id)s.%(ext)s" "https://www.facebook.com/ads/library/?id=<LIBRARY_ID>"
```

Use yt-dlp, not the browser. Browsers block bulk downloads, the signed video links expire,
and long scroll scripts freeze the Ad Library tab.

## Step 3 — Look at every thumbnail and watch every video. Do not skip this.

Read every downloaded image. The search is fuzzy and confidently returns ads from completely
unrelated advertisers — a search for a gymwear brand returned a 392-day LED garage-lighting
ad, which passes every "proven ad" filter and is worthless.

Discard any ad where:
- the creative is not actually the competitor's brand or product,
- it is a different category to the one asked for,
- the image is a blank frame, a logo card, or unreadable.

Then watch every video that survived, start to end. Transcribe the speech (Whisper or any
speech-to-text tool) and pull 3-4 frames (`ffmpeg -i videos/<id>.mp4 -vf fps=1/3 frames/<id>_%02d.jpg`)
so you can describe the real shots. Set `"watched": true` in `ads.json` for each one you watched.

**Watch before citing.** Never write a card from the thumbnail and the caption alone. The ad
copy in the Library often says something different from what is said in the video, and the
thumbnail is often a frame that is not in the ad's first seconds at all. A card built on an
unwatched ad describes an ad that does not exist. A card whose ad has `"watched": false` does
not go in the deck.

Say how many you kept and how many you threw out, and why. If fewer than 3 survive, stop and
say so rather than padding the deck.

## Step 4 — Ask for what you cannot see

Only now, and in one message: brand name · what they sell in one sentence · hero product (the
one that already sells) · problem product (bad numbers, being re-angled) · how they shoot
(e.g. phone, natural light, one person) · 2–3 real objections quoted from their own ad
comments.

One product only means one section instead of two.

## Step 5 — Write the cards

One card per surviving ad, hero product section first. Every card, these four blocks, in this
order, every time:

1. **What the ad shows** — only what you saw in the video (or the image, for static ads) and
   the ad copy from `ads.json`. Who is in frame, what they do, what text appears, what is
   said in the first 3 seconds (quote it). Court-transcript plain, no
   adjectives. If something is unclear, say so rather than inventing it.
2. **Our version** — the same mechanism rebuilt for their product, written as a shot someone
   can point a camera at. Name the subject, the action, the duration.
3. **Why it works** — the single objection it kills. Quote their real customer comments where
   they fit. The days-live number is the proof.
4. **Production note (we shoot this)** — how many people, what gear, what location, how long.
   Must match how they actually shoot. If it needs a budget they do not have, say so and mark
   the card optional.

**Rules.** Days-live, countries and links come from `ads.json` — never estimate, never round.
Every card carries its library id. Adapt the structure; never run or re-upload the downloaded
ad itself. Banned
words: engaging, eye-catching, scroll-stopping, compelling, captivating, leverage, elevate,
seamless, game-changing, dynamic. If a sentence cannot be filmed, delete it. No executive
summary, no KPIs, no timeline, no next steps. Four tight blocks beat eight padded ones.

## Step 6 — Write deck.html

Keep this CSS exactly as-is; it is tuned for A4 print. Replace content only.

```html
<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Reference Deck</title><style>
@page { size:A4; margin:14mm 12mm; }
:root { --accent:#C0522E; --ink:#1a1a1a; --muted:#6b7280; --line:#e5e7eb; }
* { box-sizing:border-box; -webkit-print-color-adjust:exact; print-color-adjust:exact; }
body { font-family:-apple-system,"Segoe UI","Helvetica Neue",Arial,sans-serif; color:var(--ink);
  line-height:1.5; font-size:12.5px; max-width:820px; margin:0 auto; padding:0 4px; }
.hero { background:#1c1917; color:#fff; padding:34px 32px 30px; border-radius:4px; margin-bottom:34px; }
.hero .eyebrow { display:inline-block; background:var(--accent); color:#fff; font-size:10px;
  font-weight:700; padding:5px 13px;
  border-radius:20px; margin-bottom:18px; }
.hero h1 { font-size:34px; margin:0 0 10px; line-height:1.12; letter-spacing:-.5px; }
.hero .sub { color:#E8A87C; font-size:15px; font-weight:600; margin-bottom:20px; }
.hero p { color:#d6d3d1; margin:0 0 11px; font-size:12.5px; }
.hero strong { color:#fff; }
.hero .meta { color:#a8a29e; font-size:10.5px; margin-top:18px; }
.section { margin:34px 0 18px; page-break-after:avoid; }
.section h2 { color:var(--accent); font-size:19px; margin:0 0 7px; padding-bottom:7px;
  border-bottom:2px solid var(--accent); }
.section .note { color:var(--muted); font-size:11.5px; margin:0; }
.card { display:flex; gap:18px; border:1px solid var(--line); border-radius:8px; padding:17px;
  margin-bottom:18px; page-break-inside:avoid; break-inside:avoid; }
.thumb { position:relative; flex:0 0 172px; }
.thumb img { width:172px; height:228px; object-fit:cover; border-radius:6px; display:block;
  background:#f3f4f6; }
.days { position:absolute; top:8px; left:8px; background:rgba(0,0,0,.82); color:#fff;
  font-size:10px; font-weight:700; padding:3px 9px; border-radius:20px; }
.body { flex:1; min-width:0; }
.head { display:flex; align-items:center; gap:9px; margin-bottom:11px; }
.head .brand { font-size:16px; font-weight:700; }
.head .tag { background:#1c1917; color:#fff; font-size:10px; font-weight:700;
  padding:3px 8px; border-radius:3px; }
.label { font-size:11px; font-weight:700;
  color:var(--muted); margin-bottom:3px; }
.card p { margin:0 0 12px; }
.ours,.prod { border-left:3px solid; padding:9px 12px; margin-bottom:12px; border-radius:0 4px 4px 0; }
.ours { background:#FDF0EB; border-color:var(--accent); }
.prod { background:#EDF7EF; border-color:#2F855A; }
.ours .label { color:var(--accent); }
.prod .label { color:#2F855A; }
.ours p,.prod p { margin:0; }
.watch { font-size:11px; color:#2563eb; text-decoration:none; }
.watch::before { content:"\25B6  "; font-size:8px; }
.footer { margin-top:36px; padding-top:14px; border-top:1px solid var(--line);
  color:var(--muted); font-size:10.5px; text-align:center; }
</style></head><body>

<div class="hero">
  <span class="eyebrow">Brand name · Creative reference deck</span>
  <h1>Proven-Ad Reference Deck</h1>
  <div class="sub">N long-running competitor ads, each with a shot-by-shot brief for our shoot</div>
  <p><strong>Every reference below is a live ad pulled from the Meta Ad Library and looked at
     one by one.</strong> We only kept ads that have run for at least N days.</p>
  <div class="meta">Built from the Meta Ad Library · DATE</div>
</div>

<div class="section">
  <h2>Hero product: the one that already sells</h2>
  <p class="note">One line on what every reference here has to prove.</p>
</div>

<div class="card">
  <div class="thumb">
    <img src="shots/01.jpg" alt="Reference ad">
    <span class="days">181d live · US, GB</span>
  </div>
  <div class="body">
    <div class="head"><span class="brand">Competitor Name</span><span class="tag">Reference</span></div>
    <div class="label">What the ad shows</div>
    <p>...</p>
    <div class="ours"><div class="label">Our version</div><p>...</p></div>
    <div class="label">Why it works</div>
    <p>...</p>
    <div class="prod"><div class="label">Production note (we shoot this)</div><p>...</p></div>
    <a class="watch" href="AD_LIBRARY_URL">Watch the real ad &rarr;</a>
  </div>
</div>

<div class="footer">Built with the Proven-Ad Reference Deck method</div>
</body></html>
```

## Step 7 — Render the PDF yourself

```bash
CHROME=""
for c in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  "/Applications/Chromium.app/Contents/MacOS/Chromium" \
  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge" \
  "/Program Files/Google/Chrome/Application/chrome.exe" \
  "/Program Files (x86)/Google/Chrome/Application/chrome.exe" ; do
  [ -x "$c" ] && CHROME="$c" && break
done
[ -z "$CHROME" ] && for c in google-chrome google-chrome-stable chromium chromium-browser microsoft-edge; do
  command -v "$c" >/dev/null 2>&1 && CHROME="$(command -v $c)" && break
done
[ -z "$CHROME" ] && echo "NO_CHROME" && exit 1

"$CHROME" --headless --disable-gpu --no-pdf-header-footer \
  --print-to-pdf="deck.pdf" "file://$PWD/deck.html" 2>/dev/null
ls -lh deck.pdf
```

Headless Chrome prints background graphics on by default, so the coloured blocks survive.
Ignore `CVDisplayLink` warnings on macOS. If `NO_CHROME`, tell them to install Google Chrome.

## Step 8 — Check your own work

Read `deck.pdf` back. The dark hero block must be dark, not white — white means background
graphics failed. Every thumbnail must appear; a grey box means a broken path. No card split
across two pages. No page more than half empty. Fix and re-render before showing anyone.

Then `open deck.pdf 2>/dev/null || xdg-open deck.pdf 2>/dev/null || start deck.pdf`.

## Step 9 — Report

Four lines: where `deck.pdf` is · how many cards, the days-live range and the countries ·
how many ads you fetched versus how many survived the look-through and were watched ·
anything you left out and why. Then stop.
No summary, no strategy note, no next steps.
