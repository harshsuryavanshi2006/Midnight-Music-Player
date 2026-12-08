# ✦ MIDNIGHT — Personal Music Player

**Discover. Stream. Vibe. Your Late-Night Soundscape.**

MIDNIGHT is a cozy, dark-themed personal music player built with Python (Flask) and a custom web interface. Search tracks on YouTube Music, stream audio smoothly, watch the vinyl spin and soundwaves react in real time, and keep your playlists and liked songs saved to your account.

---

## ✦ About MIDNIGHT

Managing playlists, streaming tracks, and keeping an aesthetic listening space shouldn't feel cluttered or heavy.

MIDNIGHT brings everything together in a warm, dark-mode interface:

- Stream music directly from YouTube Music through a Flask audio proxy.
- Save playlists, liked songs, and recent listening history to individual user accounts.
- Enjoy a visually immersive listening experience with animated vinyl and live audio visualizations.

## ✨ Features

- **🎵 YouTube Music Search & Streaming (`ytmusicapi` + `yt-dlp`):**  
  Search songs, artists, and albums from the top bar and stream audio in-app without manually downloading files.

- **🌊 Live Audio Visuals (Web Audio API + CSS):**  
  Animated spinning vinyl record, subtle album-cover pulse, and a real-time frequency bar visualizer with gentle reflection.

- **📚 Playlists, Liked Songs & History:**  
  Create, rename, and delete playlists, save liked tracks, view recent listening history, and browse grouped albums and artists.

- **🔐 User Accounts & OAuth (`SQLite` + `Authlib`):**  
  Per-user storage in `midnight.db` with local username/password sign-in and optional Google and GitHub OAuth login.

- **🎛️ Full Playback Controls:**  
  Play/pause (`Space` shortcut), next/previous tracks, shuffle, repeat, interactive seek bar, volume slider, and queue view.

- **🌙 Curated Moods & Home Hub:**  
  Quick-launch mood mixes, recently played cards, and artist tracks right on the home screen.

## 🛠️ Tech Stack

| Technology | Purpose |
| :--- | :--- |
| **Python & Flask** | Backend server, session authentication, and audio stream proxy |
| **HTML5 / CSS3 / JavaScript** | Responsive dark UI, animations, and Web Audio API visuals |
| **ytmusicapi** | Searching YouTube Music tracks, artists, and metadata |
| **yt-dlp & Requests** | Resolving audio stream URLs and forwarding byte ranges |
| **SQLite** | Storing user accounts, hashed passwords, and personal libraries |
| **Authlib & Werkzeug** | Optional Google/GitHub OAuth and secure password hashing |

## 🔄 How It Works

```text
User searches for a song or clicks a mood card
       │
       ▼
Flask backend queries ytmusicapi and caches results
       │
       ▼
User plays a track → yt-dlp resolves the audio stream URL
       │
       ▼
Audio streams through /api/stream/<vid>
       │
       ▼
Web Audio API drives the live visualizer
       │
       ▼
Playlists, likes and recent tracks are saved to SQLite
(midnight.db)
```

## 📁 Project Structure

```text
midnight/
├── app.py              # Flask server, authentication, streaming and SQLite
├── index.html          # MIDNIGHT UI, authentication, player and visualizer
├── midnight.db         # Auto-created database for users and saved libraries
└── README.md           # Project documentation
```

## 🚀 Getting Started

### Prerequisites

Make sure you have the following installed:

- **Python 3.10+**
- **pip** (Python package manager)

### 1. Clone the Repository

```bash
git clone https://github.com/harshsuryavanshi2006/midnight.git
cd midnight
```

### 2. Install Dependencies

```bash
pip install flask requests ytmusicapi yt-dlp authlib
```

### 3. Configure Environment Variables (Optional for OAuth)

Set these environment variables if you want Google or GitHub login enabled.

**PowerShell:**

```powershell
$env:MIDNIGHT_SECRET="your-secret-key"
$env:GOOGLE_CLIENT_ID="your-google-client-id"
$env:GOOGLE_CLIENT_SECRET="your-google-client-secret"
$env:GITHUB_CLIENT_ID="your-github-client-id"
$env:GITHUB_CLIENT_SECRET="your-github-client-secret"
```

Configure the corresponding OAuth applications and callback URLs in their provider dashboards before enabling social login.

### 4. Run the Application

```bash
python app.py
```

The application runs locally at:

`http://127.0.0.1:5055`

### 5. Keep Streamer Updated (If Needed)

```bash
pip install -U yt-dlp
```

## 🎯 Project Objectives

- Build a clean, distraction-free personal music player with strong visual polish.
- Keep music search and audio streaming responsive through simple in-memory caching.
- Support multiple users with isolated playlists, liked songs, and listening history.
- Create an immersive listening experience through real-time audio visualizations.
- Structure the backend so it can later be hosted online or adapted into a desktop application.

## 💡 Key Learnings

- **Web Audio API & Real-Time Visualization:** Using `AnalyserNode` frequency data to drive responsive visual effects while maintaining smooth UI rendering.
- **Session Management & Database Persistence:** Hashing passwords with Werkzeug, managing Flask sessions, and maintaining SQLite user data.
- **Audio Streaming & Range Requests:** Forwarding HTTP `Range` headers to support smooth playback seeking through the browser audio element.
- **API Integration:** Working with YouTube Music metadata and resolving audio streams through Python libraries.

## 🔮 Future Enhancements

- **☁️ Cloud Deployment & PWA:** Add `manifest.json` and host on a cloud platform for easy phone home-screen access.
- **📝 Lyrics & Equalizer:** Fetch synced or plain lyrics and introduce customizable equalizer presets.
- **🖥️ Desktop Packaging:** Wrap the application in a standalone desktop window for one-click launching without a browser tab.

## 📌 Project Status

- 🟢 **Active Development**
- 🎵 Core search, streaming, playlists, accounts, and live visuals are reported as working locally.
- 🚀 Cloud deployment and additional enhancements are planned.

## 👨‍💻 Developer

Made with passion by **Harsh Suryavanshi**.

[GitHub Profile](https://github.com/harshsuryavanshi2006)

---

*MIDNIGHT is a personal learning and development project. Music availability and playback depend on third-party services and their respective terms of use.*
