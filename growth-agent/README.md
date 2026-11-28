# Shop Growth Agent

An AI agent that works on one long-term goal: growing the shop online. It runs by itself every morning, remembers everything it did before, and changes its plan when something isn't working.

## What it does every day

1. Reads its memory: your goal, its plan, the numbers you logged, ideas you already posted, and its own journal.
2. Searches the web for what's working right now (TikTok/Instagram formats, local events, holidays, what other shops do).
3. Writes 3 ready-to-film videos: a hook, a simple shot list and a Dutch caption with hashtags.
4. Gives you one non-video action for the day (Google review push, offer, collab, profile fix).
5. Updates its milestones and writes a report to `reports/YYYY-MM-DD.md`.
6. Writes notes to its journal so tomorrow's run knows what it learned.

Every Sunday it runs a weekly review instead: it compares your numbers with its targets, sees which ideas you actually posted, and rewrites the plan.

It never makes content that promotes tobacco or vapes. Dutch law bans that, so it grows the shop through the telecom side, service and the local community.

## Its memory (all files you can read and edit)

| File | What's in it |
|---|---|
| `memory/goal.md` | **You write this.** Your goal, targets and info about the shop. |
| `memory/plan.json` | Its milestones for the next 3 months. |
| `memory/ideas.json` | Every content idea it made, and which ones you posted. |
| `memory/metrics.json` | Numbers you log (followers, reviews, walk-ins). |
| `memory/journal.md` | Its own notes from every run. |

## Set it up (10 minutes)

1. Fill in `memory/goal.md`. The more detail you give, the better its ideas get.
2. Get an API key at [console.anthropic.com](https://console.anthropic.com) and add some credit.
3. In this GitHub repo go to **Settings > Secrets and variables > Actions > New repository secret**. Name it `ANTHROPIC_API_KEY` and paste the key.
4. Merge this into your main branch. GitHub only runs scheduled workflows from the default branch.
5. Go to **Actions > Shop Growth Agent > Run workflow** to start the first run now. After that it runs every morning, and its report shows up in `reports/`.

## Talk to it

Run these on your computer (inside the `growth-agent` folder, after `pip install -r requirements.txt` and setting `ANTHROPIC_API_KEY`):

```bash
python agent.py log tiktok_followers 1250
```

```bash
python agent.py posted 20261128-2
```

```bash
python agent.py ask "Which of my videos should I make first this week?"
```

```bash
python agent.py daily
```

Log your numbers about once a week. That's how it knows what's working.

## Cost

Each run uses Claude Opus 5.5 with web search, usually a few cents to a few tens of cents. Check your usage in the Anthropic console after the first week.
