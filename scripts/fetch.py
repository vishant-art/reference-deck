#!/usr/bin/env python3
"""Fetch long-running competitor ads from the public Meta Ad Library, download their
thumbnails, and optionally download the videos with yt-dlp.

No API key or token is needed. Requires: pip install meta-ads-collector
(an unofficial, third-party library that reads Meta's internal Ad Library API; it is not
made or supported by Meta and can break when Meta changes the site).
Video download also needs yt-dlp on PATH (pip install yt-dlp, or brew install yt-dlp).

  python3 fetch.py --page-id 123456789 --country IN --min-days 90
  python3 fetch.py --page "Brand Name" --country US,GB,AU,IN --min-days 90
  python3 fetch.py --query "dog food" --country US,GB,KR,AU,IN --min-days 120 --videos

--page-id is exact. --page and --query are fuzzy and WILL return unrelated advertisers,
so every result must still be looked at (and every video watched) before it is used.

--country takes one code or a comma list. Each country is searched in turn; ads seen in
more than one country are kept once, with every country listed. "ALL" is not accepted
by meta-ads-collector (tested with 1.7.2), so it is skipped with a warning.

Writes shots/01.jpg ... , videos/<library id>.mp4 (with --videos) and ads.json,
longest-running first.
"""
import argparse, json, os, re, shutil, subprocess, sys, urllib.request
from datetime import datetime


def days_live(start, stop):
    if not start:
        return 0
    now = datetime.now(start.tzinfo) if start.tzinfo else datetime.now()
    return max(0, ((stop or now) - start).days)


def norm(s):
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())


def search(c, a, country):
    kw = dict(country=country, status='ACTIVE', max_results=a.limit)
    if a.page_id:
        return c.search(page_ids=[a.page_id], **kw)
    if a.page:
        return c.search(query=a.page, search_type='PAGE', **kw)
    return c.search(query=a.query, **kw)


def download_video(ad_id, out_dir):
    """Download one ad's video by its library id with yt-dlp. Returns the file path or None."""
    os.makedirs(out_dir, exist_ok=True)
    tmpl = os.path.join(out_dir, f"{ad_id}.%(ext)s")
    url = f"https://www.facebook.com/ads/library/?id={ad_id}"
    try:
        subprocess.run(["yt-dlp", "-q", "--no-warnings", "-o", tmpl, url],
                       check=True, timeout=180, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        print(f"  video {ad_id}: yt-dlp failed ({type(e).__name__})", file=sys.stderr)
        return None
    for f in os.listdir(out_dir):
        if f.startswith(f"{ad_id}."):
            return os.path.join(out_dir, f)
    return None


def main():
    p = argparse.ArgumentParser(description="Fetch long-running ads from the Meta Ad Library.")
    p.add_argument('--page-id', help='Exact Facebook page ID (most reliable)')
    p.add_argument('--page', help='Competitor page name (fuzzy)')
    p.add_argument('--query', help='Search term (fuzzy)')
    p.add_argument('--country', default='IN',
                   help='Two-letter code or comma list, e.g. US,GB,KR,AU,IN (default IN)')
    p.add_argument('--limit', type=int, default=200, help='Max results per country')
    p.add_argument('--min-days', type=int, default=90)
    p.add_argument('--keep', type=int, default=12)
    p.add_argument('--videos', action='store_true', help='Download video ads with yt-dlp into videos/')
    a = p.parse_args()

    if not (a.page_id or a.page or a.query):
        p.error("need --page-id, --page or --query")

    try:
        from meta_ads_collector import MetaAdsCollector
    except ImportError:
        sys.exit("NO_COLLECTOR: run  pip install meta-ads-collector")
    if a.videos and not shutil.which("yt-dlp"):
        sys.exit("NO_YTDLP: install yt-dlp (pip install yt-dlp) or drop --videos")

    c = MetaAdsCollector()
    want = norm(a.page) if a.page else None
    by_id, dropped = {}, 0
    countries = [x.strip().upper() for x in a.country.split(',') if x.strip()]
    if 'ALL' in countries:
        print("  ALL: skipped, meta-ads-collector only takes two-letter country codes",
              file=sys.stderr)
        countries = [x for x in countries if x != 'ALL']
    if not countries:
        sys.exit("NO_COUNTRY: give at least one two-letter country code, e.g. --country US")

    for country in countries:
        try:
            results = list(search(c, a, country))
        except Exception as e:
            print(f"  {country}: search failed ({e})", file=sys.stderr)
            continue
        found = 0
        for ad in results:
            d = days_live(ad.delivery_start_time, ad.delivery_stop_time)
            if d < a.min_days:
                continue
            cr = ad.creatives[0] if ad.creatives else None
            if not cr:
                continue
            thumb = cr.thumbnail_url or cr.image_url
            if not thumb:
                continue
            advertiser = ad.page.name if ad.page else ""
            # Gate 1: if a page name was given, the advertiser must actually match it.
            if want:
                got = norm(advertiser)
                if want not in got and got not in want:
                    dropped += 1
                    continue
            if ad.id in by_id:
                if country not in by_id[ad.id]["countries"]:
                    by_id[ad.id]["countries"].append(country)
                continue
            found += 1
            by_id[ad.id] = {
                "ad_id": ad.id,
                "advertiser": advertiser,
                "days_live": d,
                "started": ad.delivery_start_time.date().isoformat() if ad.delivery_start_time else "",
                "countries": [country],
                "url": f"https://www.facebook.com/ads/library/?id={ad.id}",
                "body": cr.body,
                "title": cr.title,
                "cta": cr.cta_type,
                "landing": cr.link_url,
                "is_video": bool(cr.video_url or cr.video_hd_url),
                "thumb": thumb,
                "watched": False,
            }
        print(f"  {country}: {found} new ads running {a.min_days}+ days", file=sys.stderr)

    rows = sorted(by_id.values(), key=lambda r: -r["days_live"])[:a.keep]
    if dropped:
        print(f"  dropped {dropped} ads from other advertisers", file=sys.stderr)
    if not rows:
        sys.exit(f"NO_ADS: nothing running {a.min_days}+ days. Lower --min-days, "
                 f"add countries, or the page name did not match any advertiser.")

    os.makedirs("shots", exist_ok=True)
    kept = []
    for i, r in enumerate(rows, 1):
        f = f"shots/{i:02d}.jpg"
        try:
            req = urllib.request.Request(r["thumb"], headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as resp, open(f, "wb") as out:
                out.write(resp.read())
        except Exception as e:
            print(f"  skip {i:02d}: {e}", file=sys.stderr)
            continue
        r["file"] = f
        r.pop("thumb")
        if a.videos and r["is_video"]:
            r["video"] = download_video(r["ad_id"], "videos")
        kept.append(r)
        print(f"  {f}  {r['days_live']:>4}d  {','.join(r['countries']):<12} {r['advertiser']}"
              f"{'  [video]' if r.get('video') else ''}", file=sys.stderr)

    with open("ads.json", "w") as out:
        json.dump(kept, out, indent=2)
    print(f"\n{len(kept)} ads -> shots/ + ads.json", file=sys.stderr)
    print("NOT VERIFIED YET - look at every thumbnail and watch every video before citing it.",
          file=sys.stderr)


if __name__ == '__main__':
    main()
