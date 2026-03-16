#!/usr/bin/env python3
"""CLI for LinkedIn content ROI tracker."""
import argparse, sys
from tracker.core import Tracker

def cmd_log(args):
    t = Tracker(db_path=args.db)
    pid = t.log(args.topic, fmt=args.format, word_count=args.words or 0, tags=args.tags, url=args.url)
    print(f"Logged post #{pid}: \"{args.topic}\"")
    print(f"  Update metrics in ~48h: lcr update {pid} --impressions N --likes N --comments N")

def cmd_update(args):
    t = Tracker(db_path=args.db)
    r = t.update(args.post_id, impressions=args.impressions or 0, likes=args.likes or 0,
                 comments=args.comments or 0, shares=args.shares or 0,
                 profile_views=args.profile_views or 0, new_follows=args.follows or 0)
    print(f"Updated post #{args.post_id}: {r['engagement_rate']}% engagement, score {r['engagement_score']}")

def cmd_insights(args):
    t = Tracker(db_path=args.db)
    i = t.insights()
    if not i["total_posts"]:
        print("No posts with metrics yet."); return
    print(f"=== {i['total_posts']} posts analyzed ===")
    print(f"Avg impressions: {i['avg_impressions']}  |  Avg engagement: {i['avg_engagement']}%")
    if i["by_format"]:
        print("\nBy format:")
        for r in i["by_format"]:
            print(f"  {r['format']}: {r['posts']} posts, {r['avg_imp']} imp, {r['avg_eng']}% eng")
    if i["by_day"]:
        print("\nBest days:")
        for r in i["by_day"][:3]:
            print(f"  {r['day']}: {r['avg_eng']}% engagement ({r['posts']} posts)")
    if i["by_tag"]:
        print("\nTop tags:")
        for t, v in list(i["by_tag"].items())[:5]:
            print(f"  #{t}: {v['avg_eng']}% eng, {v['avg_imp']} imp ({v['posts']} posts)")
    if i["top_posts"]:
        print("\nTop posts:")
        for p in i["top_posts"][:3]:
            print(f"  #{p['id']} {p['date']} \"{p['topic'][:40]}\" -- {p['impressions']} imp, {p['eng_rate']}%")

def cmd_history(args):
    t = Tracker(db_path=args.db)
    for p in t.history(limit=args.limit):
        m = f" | {p['impressions']} imp, {p['eng_rate']}%" if p['impressions'] else " | (no metrics)"
        print(f"  #{p['id']}  {p['date']}  [{p['format']}]  \"{p['topic'][:40]}\"{m}")

def cmd_import(args):
    t = Tracker(db_path=args.db)
    n = t.import_csv(args.file)
    print(f"Imported {n} posts from {args.file}")

def cmd_export(args):
    t = Tracker(db_path=args.db)
    if args.output:
        t.export_csv(args.output); print(f"Exported to {args.output}")
    else:
        print(t.export_csv())

def main():
    p = argparse.ArgumentParser(prog="lcr", description="LinkedIn Content ROI Tracker")
    p.add_argument("--db", help="Database path")
    sub = p.add_subparsers(dest="cmd")

    s = sub.add_parser("log", help="Log a post")
    s.add_argument("--topic", required=True); s.add_argument("--format", default="text")
    s.add_argument("--words", type=int); s.add_argument("--tags"); s.add_argument("--url")
    s.set_defaults(func=cmd_log)

    s = sub.add_parser("update", help="Update metrics")
    s.add_argument("post_id", type=int); s.add_argument("--impressions", type=int)
    s.add_argument("--likes", type=int); s.add_argument("--comments", type=int)
    s.add_argument("--shares", type=int); s.add_argument("--profile-views", type=int)
    s.add_argument("--follows", type=int)
    s.set_defaults(func=cmd_update)

    s = sub.add_parser("insights", help="What's working"); s.set_defaults(func=cmd_insights)
    s = sub.add_parser("history", help="Recent posts"); s.add_argument("--limit", type=int, default=20); s.set_defaults(func=cmd_history)
    s = sub.add_parser("import-csv", help="Import LinkedIn CSV"); s.add_argument("file"); s.set_defaults(func=cmd_import)
    s = sub.add_parser("export", help="Export CSV"); s.add_argument("output", nargs="?"); s.set_defaults(func=cmd_export)

    args = p.parse_args()
    if not args.cmd: p.print_help(); sys.exit(1)
    args.func(args)

if __name__ == "__main__": main()
