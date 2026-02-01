from flask import Flask, Response
from feedgen.feed import FeedGenerator
from apscheduler.schedulers.background import BackgroundScheduler
import requests
import re
import json
from datetime import datetime, timezone
from pathlib import Path

app = Flask(__name__)

# Configuration
REPO_OWNER = "karpathy"
REPO_NAME = "nanochat"
CHECK_INTERVAL = 300  # 5 minutes (be nice to GitHub)
STORAGE_FILE = "leaderboard_feed.json"

class LeaderboardTracker:
    def __init__(self):
        self.load_state()
        
    def load_state(self):
        if Path(STORAGE_FILE).exists():
            with open(STORAGE_FILE, 'r') as f:
                self.data = json.load(f)
        else:
            self.data = {"entries": [], "last_rows": []}
    
    def save_state(self):
        with open(STORAGE_FILE, 'w') as f:
            json.dump(self.data, f, indent=2)
    
    def get_readme(self):
        """Fetch README from GitHub"""
        url = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/master/README.md"
        try:
            resp = requests.get(url, timeout=10)
            return resp.text if resp.status_code == 200 else None
        except Exception as e:
            print(f"Error fetching README: {e}")
            return None
    
    def extract_leaderboard_table(self, content):
        """Extract the Leaderboard table from README"""
        # Find the Leaderboard section
        pattern = r'## Leaderboard\s*\n\n(.*?)(?=\n##|\Z)'
        match = re.search(pattern, content, re.DOTALL)
        
        if not match:
            return []
        
        table_text = match.group(1).strip()
        
        # Parse markdown table rows (skip header and separator)
        lines = table_text.split('\n')
        rows = []
        for line in lines:
            if line.strip().startswith('|') and not line.strip().startswith('|---|'):
                # Skip the header row
                if 'Record time' not in line:
                    rows.append(line.strip())
        
        return rows
    
    def parse_row(self, row):
        """Parse a table row into structured data"""
        cells = [cell.strip() for cell in row.split('|')[1:-1]]  # Remove empty first/last
        if len(cells) >= 6:
            return {
                'rank': cells[0],
                'time': cells[1],
                'description': cells[2],
                'date': cells[3],
                'commit': cells[4],
                'contributors': cells[5]
            }
        return None
    
    def check_for_changes(self):
        """Check if new rows have been added to the leaderboard"""
        readme = self.get_readme()
        if not readme:
            return
        
        current_rows = self.extract_leaderboard_table(readme)
        
        # Detect new rows
        new_rows = []
        for row in current_rows:
            if row not in self.data["last_rows"]:
                new_rows.append(row)
        
        if new_rows:
            print(f"Detected {len(new_rows)} new leaderboard entry(ies)!")
            
            for row in new_rows:
                parsed = self.parse_row(row)
                if parsed:
                    # Create RSS entry
                    entry = {
                        "title": f"🏆 New Record #{parsed['rank']}: {parsed['time']} by {parsed['contributors']}",
                        "description": parsed['description'],
                        "details": parsed,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "link": f"https://github.com/{REPO_OWNER}/{REPO_NAME}#leaderboard"
                    }
                    self.data["entries"].insert(0, entry)
            
            # Keep last 50 entries
            self.data["entries"] = self.data["entries"][:50]
            self.data["last_rows"] = current_rows
            self.save_state()
    
    def generate_feed(self):
        """Generate RSS feed"""
        fg = FeedGenerator()
        fg.title(f"{REPO_NAME} Leaderboard")
        fg.link(href=f"https://github.com/{REPO_OWNER}/{REPO_NAME}")
        fg.description(f"RSS feed tracking new leaderboard entries in {REPO_OWNER}/{REPO_NAME}")
        fg.language('en')
        
        for entry in self.data["entries"]:
            fe = fg.add_entry()
            fe.title(entry["title"])
            
            # Create detailed content
            details = entry["details"]
            content = f"""
<h3>{entry['title']}</h3>
<ul>
    <li><strong>Time:</strong> {details['time']}</li>
    <li><strong>Description:</strong> {details['description']}</li>
    <li><strong>Date:</strong> {details['date']}</li>
    <li><strong>Commit:</strong> {details['commit']}</li>
    <li><strong>Contributors:</strong> {details['contributors']}</li>
</ul>
<p><a href="{entry['link']}">View on GitHub</a></p>
"""
            fe.content(content, type="html")
            fe.link(href=entry["link"])
            fe.published(datetime.fromisoformat(entry["timestamp"]))
            fe.guid(entry["timestamp"] + details['commit'])
        
        return fg.rss_str(pretty=True)

tracker = LeaderboardTracker()

@app.route('/feed.xml')
def feed():
    """RSS feed endpoint"""
    return Response(tracker.generate_feed(), mimetype='application/xml')

@app.route('/check')
def manual_check():
    """Manually trigger a check"""
    tracker.check_for_changes()
    return f"Check completed. Current entries: {len(tracker.data['entries'])}"

@app.route('/')
def index():
    """Simple status page"""
    return f"""
    <html>
    <head><title>nanochat Leaderboard RSS</title></head>
    <body>
        <h1>nanochat Leaderboard Tracker</h1>
        <p>Tracking the leaderboard table in karpathy/nanochat</p>
        <ul>
            <li><a href="/feed.xml">RSS Feed</a></li>
            <li><a href="/check">Manual Check</a></li>
        </ul>
        <p>Current entries in feed: {len(tracker.data['entries'])}</p>
        <p>Checking every {CHECK_INTERVAL} seconds</p>
    </body>
    </html>
    """

if __name__ == '__main__':
    # Start background scheduler
    scheduler = BackgroundScheduler()
    scheduler.add_job(tracker.check_for_changes, 'interval', seconds=CHECK_INTERVAL)
    scheduler.start()
    
    # Run initial check
    print("Running initial check...")
    tracker.check_for_changes()
    
    print(f"Starting server. RSS feed will be available at http://localhost:5000/feed.xml")
    print(f"Checking for updates every {CHECK_INTERVAL} seconds")
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=False)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
