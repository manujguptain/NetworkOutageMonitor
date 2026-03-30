# Triple-Hop Network Auditor

A bespoke, lightweight network diagnostic tool designed to catch and isolate micro-outages (5–50 seconds) across a complex local network.

## The "Vibe Coding" Story
This tool wasn't found on a search engine or GitHub. It was "vibe coded" in 10 minutes through a conversation with Gemini. 

Instead of settling for generic speed tests that miss intermittent drops, I described my specific network architecture—Mesh, Router, and ISP—and had the AI build a custom auditor to identify exactly which "hop" was failing. This is a demonstration of the shift toward **Personal Software**.

## How it Works
The script pings three distinct points in your network chain simultaneously:
1. **Hop 1 (Local):** Your Mesh/Wi-Fi Node.
2. **Hop 2 (Bridge):** Your Main ISP Router.
3. **Hop 3 (World):** An external DNS (Google).

If a drop occurs, the script uses isolation logic to log the exact **Point of Failure**.

## Setup Instructions

### 1. Configure your IPs
Open `app.py` and replace the placeholder text with your actual network gateways. To find these:
1. Open your terminal (CMD on Windows).
2. Type `tracert 8.8.8.8`.
3. **Hop 1** is your `MESH_IP`.
4. **Hop 2** is your `ROUTER_IP`.

### 2. Run the tool
```bash
pip install flask
python app.py

Visit http://localhost:5000 to see your live dashboard.
