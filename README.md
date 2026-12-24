# Holiday 2026 — Amparo & Jesse

A permanent, zero-slop holiday keepsake website, 1080p painting-party video montage, normalized downloadable photo archive, and print-ready US Letter QR card.

## Quick Updates (No HTML Editing Required)

Edit [`site/content.json`](site/content.json) to update:
- **Personal holiday note & sign-off** (`hero.noteParagraphs`, `hero.noteSignoff`)
- **Pizza name, video URL & recipe** (`pizza.*` — supports Google Drive, YouTube, Vimeo, or direct `.mp4` links; automatically wires up both streaming and download!)
- **Additional family videos** (`extraVideos[]` — paste a new object with `title`, `caption`, `streamUrl`, `downloadUrl`)
- **Spotify Holiday Mix & Favorites of 2026** (`playlists[]` — supports live Spotify embeds plus Apple Music, YouTube Music, universal links, and full tracklists)

### Rebuild the Print-Ready US Letter Card PDF (after editing `content.json` or URL)
```bash
.venv/bin/python scripts_build_card.py
# Or with a custom permanent URL:
.venv/bin/python scripts_build_card.py --url "https://jw-uxpnw.github.io/holiday-2026/"
```
Output: `print/holiday-card-2026-letter.pdf`

### Swap the Music Track on the Painting Party Video Montage
```bash
.venv/bin/python scripts_montage.py --music "/path/to/your-holiday-song.mp3"
```
Output: `site/assets/video/painting-party-2026.mp4`

## Deploy to GitHub Pages (Free & Permanent)

1. Create a public repo named `holiday-2026` under `github.com/jw-uxpnw` (no README needed).
2. Push this project:
   ```bash
   git remote add origin https://github.com/jw-uxpnw/holiday-2026.git
   git push -u origin main
   ```
3. In GitHub: **Settings → Pages → Source: GitHub Actions** (the included `.github/workflows/deploy-pages.yml` automatically publishes `site/` on every push!).
4. Live permanent URL: `https://jw-uxpnw.github.io/holiday-2026/`
