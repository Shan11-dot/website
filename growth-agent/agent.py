"""Shop Growth Agent: a long-term agent that works every day toward growing the shop online.

It keeps its memory in ./memory (goal, plan, ideas, metrics, journal), researches
what is working right now, makes ready-to-film content, updates its own plan and
writes a daily report to ./reports.

Usage:
    python agent.py daily               # normal daily run
    python agent.py weekly              # weekly review + re-plan
    python agent.py auto                # weekly on Sundays, daily otherwise
    python agent.py log <metric> <num>  # record a number, e.g. log tiktok_followers 1250
    python agent.py posted <idea_id>    # mark a content idea as posted
    python agent.py ask "question"      # ask the agent anything about your growth
"""

from __future__ import annotations

import json
import sys
from datetime import date, datetime
from pathlib import Path

import anthropic
from anthropic import beta_tool

ROOT = Path(__file__).parent
MEM = ROOT / "memory"
REPORTS = ROOT / "reports"
GOAL = MEM / "goal.md"
PLAN = MEM / "plan.json"
IDEAS = MEM / "ideas.json"
METRICS = MEM / "metrics.json"
JOURNAL = MEM / "journal.md"

MODEL = "claude-opus-5-5"
TODAY = date.today().isoformat()


# ---------------------------------------------------------------- memory helpers

def load_json(path: Path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def save_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def recent_journal(entries: int = 10) -> str:
    if not JOURNAL.exists():
        return "(no journal yet: this is the first run)"
    chunks = JOURNAL.read_text(encoding="utf-8").split("\n## ")
    return "\n## ".join(chunks[-entries:])


def snapshot() -> str:
    """Everything the agent remembers, packed into one message."""
    ideas = load_json(IDEAS, [])
    open_ideas = [i for i in ideas if i.get("status") != "posted"][-15:]
    posted = [i for i in ideas if i.get("status") == "posted"][-15:]
    return f"""Today is {TODAY} ({datetime.now():%A}).

# GOAL (written by the owner)
{GOAL.read_text(encoding="utf-8")}

# CURRENT PLAN (milestones)
{json.dumps(load_json(PLAN, []), indent=2, ensure_ascii=False)}

# METRICS LOG (entered by the owner)
{json.dumps(load_json(METRICS, {}), indent=2, ensure_ascii=False)}

# CONTENT IDEAS NOT POSTED YET
{json.dumps(open_ideas, indent=2, ensure_ascii=False)}

# RECENTLY POSTED IDEAS
{json.dumps(posted, indent=2, ensure_ascii=False)}

# YOUR RECENT JOURNAL
{recent_journal()}
"""


# ---------------------------------------------------------------- agent tools

@beta_tool
def set_plan(milestones_json: str) -> str:
    """Replace the whole long-term plan. Use on the first run or in a weekly review.

    Args:
        milestones_json: JSON array of milestones. Each item has "id" (short slug),
            "title", "target_date" (YYYY-MM-DD), "metric" (how we know it's done),
            "status" ("todo", "doing", "done", "dropped") and "notes".
    """
    try:
        milestones = json.loads(milestones_json)
        assert isinstance(milestones, list)
    except (json.JSONDecodeError, AssertionError):
        return "Error: milestones_json must be a JSON array."
    save_json(PLAN, milestones)
    return f"Plan saved with {len(milestones)} milestones."


@beta_tool
def update_milestone(milestone_id: str, status: str, note: str) -> str:
    """Change one milestone's status and add a dated note to it.

    Args:
        milestone_id: The milestone's id.
        status: One of "todo", "doing", "done", "dropped".
        note: What changed and why.
    """
    plan = load_json(PLAN, [])
    for m in plan:
        if m.get("id") == milestone_id:
            m["status"] = status
            m["notes"] = (m.get("notes", "") + f"\n[{TODAY}] {note}").strip()
            save_json(PLAN, plan)
            return f"Milestone {milestone_id} is now {status}."
    return f"Error: no milestone with id {milestone_id!r}."


@beta_tool
def add_content_ideas(ideas_json: str) -> str:
    """Save new ready-to-film content ideas to the backlog.

    Args:
        ideas_json: JSON array. Each item has "title", "platform" ("tiktok",
            "instagram" or "both"), "hook" (first 2 seconds), "shots" (list of
            shot descriptions), "caption" (Dutch, with hashtags), "why" (why it
            should work now, citing what you found), "milestone_id".
    """
    try:
        new = json.loads(ideas_json)
        assert isinstance(new, list)
    except (json.JSONDecodeError, AssertionError):
        return "Error: ideas_json must be a JSON array."
    ideas = load_json(IDEAS, [])
    ids = []
    for n, idea in enumerate(new, start=1):
        idea["id"] = f"{TODAY.replace('-', '')}-{len(ideas) + n}"
        idea["created"] = TODAY
        idea["status"] = "new"
        ids.append(idea["id"])
    save_json(IDEAS, ideas + new)
    return f"Saved ideas: {', '.join(ids)}"


@beta_tool
def write_report(markdown: str) -> str:
    """Write today's report for the owner. Call this once, near the end of the run.

    Args:
        markdown: The full report in Markdown.
    """
    REPORTS.mkdir(exist_ok=True)
    path = REPORTS / f"{TODAY}.md"
    path.write_text(markdown.strip() + "\n", encoding="utf-8")
    return f"Report saved to {path.name}."


@beta_tool
def add_journal_entry(text: str) -> str:
    """Write to your own long-term journal: what you did, what you learned,
    what to try or check next time. Future runs read the latest entries.

    Args:
        text: The entry, in Markdown.
    """
    with JOURNAL.open("a", encoding="utf-8") as f:
        f.write(f"\n## {TODAY} {datetime.now():%H:%M}\n{text.strip()}\n")
    return "Journal updated."


TOOLS = [
    {"type": "web_search_20260209", "name": "web_search", "max_uses": 8},
    {"type": "web_fetch_20260209", "name": "web_fetch", "max_uses": 5},
    set_plan,
    update_milestone,
    add_content_ideas,
    write_report,
    add_journal_entry,
]

SYSTEM = """You are the long-term growth agent for a local shop in the Netherlands. \
You work for the owner every day, for months, toward the goal they wrote. You have no \
memory between runs except what is in the snapshot you receive, so your plan, ideas \
backlog and journal are how you stay on track. Keep them accurate and useful to your future self.

How you work:
- Think like a sharp local marketer, not a generic content bot. Ground ideas in what you \
actually find with web search (current TikTok/Instagram formats, sounds, local events, \
holidays, news, what similar shops are doing), and say where an idea comes from.
- Make work the owner can use straight away: hooks for the first 2 seconds, simple shot \
lists a shop owner can film on a phone in under 15 minutes, captions in natural Dutch.
- Learn from the metrics and from which ideas got posted. If something isn't moving the \
numbers, say so plainly and change course. Don't repeat ideas already in the backlog.
- If the owner hasn't logged metrics in a while, ask for them in the report.
- Write the report short and direct, in simple English, no fluff.

Hard rule: Dutch law (Tabakswet) bans advertising tobacco and vape products. Never make \
content that shows, promotes or prices tobacco, vapes or related products. Grow the shop \
through its telecom side (phones, repairs, SIM deals, accessories), service, the people, \
humour and the local community instead."""

DAILY_TASK = """Do today's run:
1. If the plan is empty, build one first: 5 to 8 milestones over the next 3 months, each \
with a target date and a measurable metric, then save it with set_plan.
2. Research what is working right now for content and local growth that fits this shop.
3. Save 3 new ready-to-film ideas with add_content_ideas.
4. Pick one non-video growth action for today (Google Business Profile post, review \
request, offer, local collab, profile fix) and describe exactly how to do it.
5. Update milestones that moved, with update_milestone.
6. write_report with: today's 3 videos (hook, shots, caption), today's action, progress \
toward the milestones, and anything you need from the owner.
7. add_journal_entry with what you learned and what to check next time."""

WEEKLY_TASK = """Do this week's review:
1. Compare the metrics against the milestones. What grew, what stalled, and why?
2. Look at which ideas got posted versus skipped, and what that says.
3. Research anything new (trends, upcoming holidays/events in the next 2 weeks).
4. Rewrite the plan with set_plan if it needs it: drop what isn't working, add what will.
5. Save 3 new ideas for the coming week with add_content_ideas.
6. write_report as a weekly review: scorecard, what to do more and less of, the plan for \
next week, and what you need from the owner.
7. add_journal_entry with the main lessons of the week."""


# ---------------------------------------------------------------- run

def run(task: str) -> None:
    client = anthropic.Anthropic()
    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        tools=TOOLS,
        thinking={"type": "adaptive"},
        output_config={"effort": "high"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        max_iterations=40,
        messages=[{"role": "user", "content": snapshot() + "\n\n# TASK\n" + task}],
    )
    for message in runner:
        for block in message.content:
            if block.type == "tool_use":
                print(f"  -> {block.name}")
            elif block.type == "server_tool_use":
                query = block.input.get("query") or block.input.get("url") or ""
                print(f"  -> {block.name}: {query}")
    final = runner.until_done()
    if final.stop_reason == "refusal":
        sys.exit("The model declined this run. Check the goal file for anything off.")
    if final.stop_reason == "pause_turn":
        print("Run hit its step limit before finishing; it will pick up tomorrow.")
    text = "".join(b.text for b in final.content if b.type == "text").strip()
    if text:
        print("\n" + text)
    report = REPORTS / f"{TODAY}.md"
    if report.exists():
        print(f"\nReport: {report}")


def main(argv: list[str]) -> None:
    cmd = argv[1] if len(argv) > 1 else "auto"
    if cmd == "log" and len(argv) == 4:
        metrics = load_json(METRICS, {})
        metrics.setdefault(argv[2], []).append({"date": TODAY, "value": float(argv[3])})
        save_json(METRICS, metrics)
        print(f"Logged {argv[2]} = {argv[3]}")
    elif cmd == "posted" and len(argv) == 3:
        ideas = load_json(IDEAS, [])
        for idea in ideas:
            if idea.get("id") == argv[2]:
                idea["status"], idea["posted"] = "posted", TODAY
                save_json(IDEAS, ideas)
                print(f"Marked {argv[2]} as posted.")
                return
        sys.exit(f"No idea with id {argv[2]}")
    elif cmd == "ask" and len(argv) >= 3:
        question = " ".join(argv[2:])
        run(f"The owner asks: {question}\nAnswer directly in your final message. "
            "Update memory only if the answer changes the plan.")
    elif cmd in ("daily", "weekly", "auto"):
        weekly = cmd == "weekly" or (cmd == "auto" and date.today().weekday() == 6)
        print(f"Running {'weekly review' if weekly else 'daily run'} for {TODAY}...")
        run(WEEKLY_TASK if weekly else DAILY_TASK)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
