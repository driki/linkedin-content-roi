# linkedin-content-roi

**You're posting into the void.**

You spend 30 minutes crafting a LinkedIn post. You hit publish. You check back in two days and see... some likes. Was it good? Was it worth the time? Should you write more like it or try something different?

You have no idea. Nobody does. LinkedIn's built-in analytics tell you impressions and reactions, but they don't tell you what's actually working across your posts. They don't tell you that your Tuesday posts get 3x the engagement of your Friday posts, or that posts under 150 words consistently outperform your long-form essays, or that your "lessons learned" posts drive 5x more profile views than your "hot takes."

**linkedin-content-roi tracks your posts and tells you what's working.**

## What you'll learn

After 10-15 posts, you'll have answers to questions like:

- Which **topics** drive the most engagement per impression?
- Which **format** (text, image, carousel, video) gets the best results?
- What **day and time** should you post?
- What **post length** performs best?
- Which **tags/themes** attract your target audience?

It looks like this:

```
=== 47 posts analyzed ===
Avg impressions: 1,240  |  Avg engagement: 3.8%

By format:
  carousel: 12 posts, 2,100 imp, 5.2% eng
  text_image: 18 posts, 1,400 imp, 4.1% eng
  text: 17 posts, 680 imp, 2.1% eng

Best days:
  tuesday: 4.7% engagement (14 posts)
  wednesday: 3.9% engagement (11 posts)

Top tags:
  #data: 4.2% eng, 1,800 imp (8 posts)
  #building: 3.9% eng, 1,200 imp (12 posts)
```

## Quick start

```bash
git clone https://github.com/driki/linkedin-content-roi.git
cd linkedin-content-roi

# Log a post
python cli.py log --topic "why we switched to Postgres" --format text_image --words 142 --tags "engineering,databases"

# 48 hours later, add the metrics from LinkedIn
python cli.py update 1 --impressions 1200 --likes 34 --comments 8 --shares 3

# After a few posts, see what's working
python cli.py insights
```

## How it works

Every post gets logged with metadata (topic, format, word count, tags, day of week). When you add metrics 48 hours later, the tool computes a weighted engagement score that values comments (5x) and follows (10x) over likes (1x) -- because a comment means someone cared enough to type, and a follow means you earned a recurring audience member.

Over time, patterns emerge. The `insights` command slices your data every way that matters and surfaces what's actually driving results.

All data lives in a local SQLite database. Nothing leaves your machine.

## Commands

| Command | What it does |
|---------|-------------|
| `log` | Record a post with topic, format, tags, word count |
| `update` | Add metrics (impressions, likes, comments, shares, follows) |
| `insights` | See what's working across all your posts |
| `history` | List recent posts |
| `import-csv` | Bulk import from LinkedIn's analytics export |
| `export` | Export all data as CSV |

## Why this exists

I was posting on LinkedIn weekly and had no idea what was working. LinkedIn's analytics show you numbers per post, but they don't show you patterns across posts. I built this in an afternoon, logged two months of posts, and immediately saw that my "process" posts got 3x the engagement of my "opinion" posts. That one insight changed my entire content strategy.

The tool is simple on purpose. No dashboards, no accounts, no SaaS. Just a CLI and a local database. Log your posts, add your metrics, and let the data tell you what to do.

## Author

**Matt MacDonald** -- building public record intelligence infrastructure. I post about data pipelines, government transparency, and AI automation.

[LinkedIn](https://www.linkedin.com/in/mattmacdonald2/) | [GitHub](https://github.com/driki)

## License

MIT
