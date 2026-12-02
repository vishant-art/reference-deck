# reference-deck

Turns long-running competitor ads from several countries, each watched, into a shot-by-shot PDF brief for a shoot crew.

A Claude Code skill. It is part of [cosmisk-skills](https://github.com/vishant-art/cosmisk-skills), a set of skills for running Meta ads for D2C brands. The lessons come from Smashed, our performance marketing agency. Published by [Cosmisk](https://cosmisk.com).

## Install

```bash
git clone https://github.com/vishant-art/reference-deck ~/.claude/skills/reference-deck
```

Start a new Claude Code session and the skill loads. To use it in one project only, clone it into that project's `.claude/skills/` folder.

## Needs

- Python 3 and two pip packages, best in a virtual environment:
  - `meta-ads-collector`: an unofficial, third-party library that reads Meta's public Ad Library without an API key. It is not made or supported by Meta and can break when Meta changes the site. Without it the fetch stops with `NO_COLLECTOR`.
  - `yt-dlp`: downloads the ad videos (only needed with `--videos`; without it the fetch stops with `NO_YTDLP`).
- Google Chrome, Chromium or Microsoft Edge, to print the deck to PDF.
- ffmpeg and any speech-to-text tool (for example Whisper) to watch and transcribe each video.
- No Meta account or token.

## First run

```bash
python3 -m venv ~/.venvs/reference-deck
~/.venvs/reference-deck/bin/pip install meta-ads-collector yt-dlp
mkdir -p ~/reference-deck-test && cd ~/reference-deck-test
~/.venvs/reference-deck/bin/python ~/.claude/skills/reference-deck/scripts/fetch.py --query "protein powder" --country US --min-days 60 --keep 4
```

You should see a line like `US: 132 new ads running 60+ days` (the count changes from day to day), then four rows with a days-live count and an advertiser name, and a `shots/` folder plus `ads.json`. A few `doc_id` or token warnings first are normal. A keyword search returns unrelated advertisers too, which is why the skill makes Claude look at every result. Then in Claude Code, say: "Make a reference deck from <competitor>'s Ad Library page: <URL>."

## Inside

- `SKILL.md`: the method and the rules, with the reason for each.
- `scripts/`: helper scripts. Run any of them with `--help` first.

## Use with care

Read the rules in SKILL.md and check what Claude produces before you use it. Example numbers are labelled as examples. Nothing here promises a result.

## Licence

MIT. See [LICENSE](LICENSE).
