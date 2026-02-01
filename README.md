# nanochat Leaderboard RSS Tracker

Tracks changes to the Leaderboard table in [karpathy/nanochat](https://github.com/karpathy/nanochat) and provides an RSS feed.

## Setup

```bash
uv venv
uv pip install -r requirements.txt
```

### Run

```bash
uv run server.py
```

### systemd service (Linux)

```bash
chmod +x install.sh
./install.sh
```

**Service commands:**
```bash
systemctl --user start nanochat-rss
systemctl --user stop nanochat-rss
systemctl --user restart nanochat-rss
systemctl --user status nanochat-rss
journalctl --user -u nanochat-rss -f
```

## Usage

- RSS Feed: http://localhost:5000/feed.xml
- Manual Check: http://localhost:5000/check
- Status Page: http://localhost:5000/

Checks for new leaderboard entries every 5 minutes.

## Configuration

Edit `server.py`:
- `CHECK_INTERVAL`: Check frequency in seconds (default: 300)
- `STORAGE_FILE`: State file location (default: `leaderboard_feed.json`)

## Notes

- State persists in `leaderboard_feed.json`
- Keeps last 50 entries
- GitHub API rate limit: 60 requests/hour unauthenticated
