# iPhone Daily Wallpaper Automation

Automatically change your iPhone wallpaper every day from a collection of 100+ images.

## Quick Start

### Step 1: Get Your Images

Since the source URLs (X/Wakelet) block automated downloads, use the browser method:

1. Open [the Wakelet collection](https://wakelet.com/wake/dtYMuU_qMhErwtiFhzZRP) or [the X post](https://x.com/JJBAmanga/status/1883617155016524103)
2. Scroll through to load all images
3. Open Developer Tools (F12 or Cmd+Option+I)
4. Paste the contents of `browser_extract_images.js` into the Console
5. Save the output to `urls.txt`
6. Run:
   ```bash
   pip install -r requirements.txt
   python download_images.py urls.txt
   ```

Or manually save images to the `wallpapers/` folder.

### Step 2: Run the Server

**Local (for testing):**
```bash
python app.py
```

**Production (choose one):**

```bash
# Using gunicorn
gunicorn -w 2 -b 0.0.0.0:5000 app:app

# Using Docker (see below)
docker-compose up -d
```

### Step 3: Set Up iOS Shortcut

Create a shortcut that runs daily:

1. Open the **Shortcuts** app on iPhone
2. Tap **+** to create a new shortcut
3. Add these actions:

```
┌─────────────────────────────────────────────────┐
│ Get Contents of URL                             │
│ URL: http://YOUR_SERVER_IP:5000/wallpaper       │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ Set Wallpaper                                   │
│ Image: Contents of URL (from previous step)    │
│ Screen: Lock Screen and Home Screen             │
└─────────────────────────────────────────────────┘
```

4. Name it "Daily Wallpaper"
5. Go to **Automation** tab → **+** → **Time of Day**
6. Set time (e.g., 7:00 AM)
7. Select "Run Immediately"
8. Choose your "Daily Wallpaper" shortcut

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `/wallpaper` | Today's wallpaper (changes daily) |
| `/wallpaper/random` | Random wallpaper (changes each request) |
| `/wallpaper/<filename>` | Specific wallpaper by name |
| `/list` | List all available wallpapers |
| `/info` | Rotation info and current wallpaper |

## Deployment Options

### Option 1: Home Server / Raspberry Pi

Run on a local server that's always on:

```bash
# Install
git clone <this-repo>
cd iphoneautos
pip install -r requirements.txt

# Add your images
cp /path/to/images/* wallpapers/

# Run with systemd (create /etc/systemd/system/wallpaper.service)
gunicorn -w 2 -b 0.0.0.0:5000 app:app
```

### Option 2: Cloud Deployment (Free tiers available)

**Render.com:**
1. Push to GitHub
2. Connect repo on Render
3. Deploy as Web Service

**Railway.app:**
1. Push to GitHub
2. Connect on Railway
3. Deploy automatically

**Fly.io:**
```bash
flyctl launch
flyctl deploy
```

### Option 3: Docker

```dockerfile
# Dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "app:app"]
```

```yaml
# docker-compose.yml
version: '3'
services:
  wallpaper:
    build: .
    ports:
      - "5000:5000"
    volumes:
      - ./wallpapers:/app/wallpapers
    restart: unless-stopped
```

## Alternative: iCloud + Shortcuts (No Server)

If you don't want to run a server:

1. Save all images to iCloud Drive in a folder called "Wallpapers"
2. Create this Shortcut:

```
┌─────────────────────────────────────────────────┐
│ Get contents of folder                          │
│ Folder: iCloud Drive/Wallpapers                 │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ Get item from list                              │
│ Get: Item at Index                              │
│ Index: (see formula below)                      │
└─────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────┐
│ Set Wallpaper                                   │
│ Image: Item from List                           │
└─────────────────────────────────────────────────┘
```

**Formula for daily rotation:**
```
(Current Date formatted as "D") mod (Count of items) + 1
```

This uses the day of year to cycle through all images.

## Troubleshooting

**Images not loading?**
- Check that images are in `wallpapers/` folder
- Verify they're valid image files (jpg, png, webp)

**Shortcut not working?**
- Ensure your server is accessible from your phone
- For local servers, make sure you're on the same network
- Check the URL includes http:// or https://

**Want HTTPS?**
- Use a reverse proxy like Caddy or nginx
- Or deploy to a cloud platform that provides SSL

## How It Works

The server selects a wallpaper based on the day of year:

```
Day 1   → wallpapers[0]
Day 2   → wallpapers[1]
...
Day 100 → wallpapers[99]
Day 101 → wallpapers[0]  (cycles back)
```

This ensures:
- Same wallpaper all day (no random changes)
- Different wallpaper each day
- Cycles through all images before repeating
