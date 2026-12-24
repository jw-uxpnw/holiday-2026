#!/usr/bin/env python3
"""
Generates the matching US Letter (8.5 x 11 in) print-ready Holiday Card PDF
with a static, non-expiring vector SVG QR code, clean readable URL,
all 10 finished family paintings, and the holiday note from site/content.json.
"""
import argparse, base64, json, os, subprocess, sys
import qrcode
import qrcode.image.svg

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def img_to_data_uri(path):
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def make_qr_svg(url):
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)
    factory = qrcode.image.svg.SvgPathImage
    svg_img = qr.make_image(image_factory=factory)
    svg_bytes = svg_img.to_string(encoding="unicode")
    # Tint QR path to deep spruce ink (#133837) for rich editorial print look
    svg_bytes = svg_bytes.replace('fill="#000000"', 'fill="#133837"')
    if 'viewBox' not in svg_bytes:
        # qrcode SvgPathImage includes viewBox; ensure responsive sizing
        pass
    return svg_bytes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="", help="Override permanent URL encoded in the QR code")
    parser.add_argument("--out", default="print/holiday-card-2026-letter.pdf", help="Output PDF path")
    args = parser.parse_args()

    with open("site/content.json") as f:
        content = json.load(f)
    with open("site/data/photos.json") as f:
        photos = json.load(f)

    url = args.url.strip() or content["meta"]["siteUrl"]
    display_url = url.replace("https://", "").replace("http://", "").rstrip("/")

    qr_svg = make_qr_svg(url)

    # Build 10 portrait cards (5x2 gallery strip) using embedded base64 thumbs so Chrome prints 100% offline-reliably
    portrait_html = []
    for p in photos["portraits"][:10]:
        src = img_to_data_uri(os.path.join("site", p["final"]["web"]))
        portrait_html.append(f"""
          <figure class="art-tile">
            <div class="art-img"><img src="{src}" alt="{p['name']}" /></div>
            <figcaption>{p['name']}</figcaption>
          </figure>
        """)

    note_paras = "\n".join(f"<p>{p}</p>" for p in content["hero"]["noteParagraphs"])
    signoff = content["hero"]["noteSignoff"].replace("\n", "<br/>")
    headline = content["hero"]["headline"].replace("\n", "<br/>")

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Holiday Card 2026 — {content['meta']['from']}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Fraunces:ital,opsz,wght@0,9..144,500..700;1,9..144,500..600&family=Newsreader:ital,wght@0,400..500;1,400&display=swap" rel="stylesheet" />
  <style>
    @page {{
      size: letter portrait;
      margin: 0;
    }}
    * {{ box-sizing: border-box; -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; }}
    html, body {{
      margin: 0;
      padding: 0;
      width: 8.5in;
      height: 11in;
      background: #f4ece0;
      color: #1e1815;
      font-family: "DM Sans", -apple-system, sans-serif;
      overflow: hidden;
    }}
    .sheet {{
      width: 8.5in;
      height: 11in;
      padding: 0.42in;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      background: #f4ece0;
      position: relative;
    }}
    .frame-border {{
      flex: 1;
      border: 1.5pt solid #1b4d4b;
      border-radius: 8pt;
      background: #fbf7f0;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      position: relative;
    }}
    /* Header Banner */
    .card-hero {{
      background: #133837;
      color: #f4ece0;
      padding: 0.30in 0.38in 0.28in;
      border-bottom: 4pt solid #b82a24;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.25in;
      position: relative;
    }}
    .eyebrow {{
      margin: 0 0 5pt;
      font-size: 7.5pt;
      font-weight: 700;
      letter-spacing: 0.16em;
      text-transform: uppercase;
      color: #f0cf8c;
    }}
    .card-hero h1 {{
      margin: 0;
      font-family: "Fraunces", Georgia, serif;
      font-size: 29pt;
      line-height: 1.02;
      font-weight: 700;
      color: #fff8ee;
      letter-spacing: -0.02em;
    }}
    .hero-right-stamp {{
      text-align: right;
      flex-shrink: 0;
      border: 1pt solid rgba(240, 207, 140, 0.45);
      border-radius: 6pt;
      padding: 8pt 12pt;
    }}
    .hero-right-stamp .from-lbl {{
      display: block;
      font-size: 6.8pt;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: #f0cf8c;
      margin-bottom: 3pt;
    }}
    .hero-right-stamp .from-names {{
      font-family: "Fraunces", Georgia, serif;
      font-style: italic;
      font-size: 14pt;
      color: #fff8ee;
    }}

    /* 10-Portrait Gallery Showcase */
    .art-section {{
      padding: 0.22in 0.32in 0.16in;
      background: #f4ece0;
      border-bottom: 1pt solid rgba(30, 24, 21, 0.14);
    }}
    .art-section-head {{
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      margin-bottom: 0.12in;
    }}
    .art-section-head h2 {{
      margin: 0;
      font-family: "Fraunces", Georgia, serif;
      font-size: 12.5pt;
      color: #133837;
    }}
    .art-section-head span {{
      font-size: 7.5pt;
      font-weight: 700;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: #b82a24;
    }}
    .art-grid {{
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 0.11in;
    }}
    .art-tile {{
      margin: 0;
      background: #fbf7f0;
      padding: 4pt 4pt 5pt;
      border-radius: 4pt;
      border: 0.75pt solid rgba(30, 24, 21, 0.14);
      box-shadow: 0 2pt 6pt rgba(24, 20, 16, 0.08);
    }}
    .art-img {{
      width: 100%;
      aspect-ratio: 4 / 5;
      overflow: hidden;
      border-radius: 2pt;
      background: #e5dac7;
    }}
    .art-img img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }}
    .art-tile figcaption {{
      margin-top: 3.5pt;
      text-align: center;
      font-family: "Newsreader", Georgia, serif;
      font-style: italic;
      font-size: 8.5pt;
      color: #463e37;
    }}

    /* Bottom Two-Column Note + QR Block */
    .bottom-spread {{
      flex: 1;
      padding: 0.24in 0.34in 0.22in;
      display: grid;
      grid-template-columns: 1.25fr 0.75fr;
      gap: 0.28in;
      align-items: center;
      background: #fbf7f0;
    }}
    .note-col .note-kicker {{
      margin: 0 0 6pt;
      font-size: 7.5pt;
      font-weight: 700;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: #b82a24;
    }}
    .note-col p {{
      margin: 0 0 6pt;
      font-family: "Newsreader", Georgia, serif;
      font-size: 9.8pt;
      line-height: 1.44;
      color: #241d19;
    }}
    .note-signoff {{
      margin-top: 7pt;
      font-family: "Fraunces", Georgia, serif;
      font-style: italic;
      font-size: 11.8pt;
      color: #b82a24;
      line-height: 1.28;
    }}
    .inside-list {{
      margin-top: 12pt;
      padding-top: 9pt;
      border-top: 1pt dashed rgba(27, 77, 75, 0.28);
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 4pt 10pt;
      font-size: 7.8pt;
      color: #133837;
      font-weight: 600;
    }}
    .inside-list span::before {{
      content: "✦ ";
      color: #d89b3c;
    }}

    /* QR Panel */
    .qr-panel {{
      background: #f4ece0;
      border: 1.5pt solid #133837;
      border-radius: 8pt;
      padding: 0.16in;
      text-align: center;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 7pt;
    }}
    .qr-top-lbl {{
      font-size: 7.2pt;
      font-weight: 700;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: #b82a24;
    }}
    .qr-box {{
      width: 1.72in;
      height: 1.72in;
      background: #ffffff;
      padding: 6pt;
      border-radius: 6pt;
      border: 1pt solid rgba(19, 56, 55, 0.22);
      display: grid;
      place-items: center;
    }}
    .qr-box svg {{
      width: 100%;
      height: 100%;
      display: block;
    }}
    .qr-url {{
      font-size: 7.5pt;
      font-weight: 700;
      color: #133837;
      white-space: nowrap;
      letter-spacing: -0.01em;
      background: #fbf7f0;
      padding: 4pt 9pt;
      border-radius: 999px;
      border: 0.75pt solid rgba(19, 56, 55, 0.25);
    }}
    .qr-help {{
      margin: 0;
      font-size: 7.4pt;
      line-height: 1.35;
      color: #5b5149;
    }}
  </style>
</head>
<body>
  <div class="sheet">
    <div class="frame-border">
      <header class="card-hero">
        <div>
          <p class="eyebrow">Christmas 2026 · Amparo &amp; Jesse</p>
          <h1>{headline}</h1>
        </div>
        <div class="hero-right-stamp">
          <span class="from-lbl">With Love From</span>
          <span class="from-names">{content['meta']['from']}</span>
        </div>
      </header>

      <section class="art-section">
        <div class="art-section-head">
          <h2>Painting Party</h2>
          <span>Christmas 2026</span>
        </div>
        <div class="art-grid">
          {''.join(portrait_html)}
        </div>
      </section>

      <section class="bottom-spread">
        <div class="note-col">
          <p class="note-kicker">{content['hero']['noteTitle']}</p>
          {note_paras}
          <div class="note-signoff">{signoff}</div>
        </div>

        <aside class="qr-panel">
          <span class="qr-top-lbl">Scan to Watch &amp; Download</span>
          <div class="qr-box">{qr_svg}</div>
          <div class="qr-url">{display_url}</div>
          <p class="qr-help">Point your phone camera at the code or type the link above.<br/>Permanent family page — never expires.</p>
        </aside>
      </section>
    </div>
  </div>
</body>
</html>
"""

    os.makedirs("print", exist_ok=True)
    html_path = os.path.abspath("print/holiday-card-2026-letter.html")
    pdf_path = os.path.abspath(args.out)
    with open(html_path, "w") as f:
        f.write(html)

    # Render exact US Letter PDF via headless Chrome
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--print-to-pdf-no-header",
        f"--print-to-pdf={pdf_path}",
        f"file://{html_path}",
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(pdf_path):
        print("CHROME PDF ERR:", r.stderr)
        sys.exit(1)

    # Also render a crisp PNG preview so we can visually inspect the exact printed card!
    png_path = os.path.abspath("work/card_preview.png")
    cmd_png = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--window-size=816,1056",
        "--force-device-scale-factor=2",
        f"--screenshot={png_path}",
        f"file://{html_path}",
    ]
    subprocess.run(cmd_png, capture_output=True, text=True)

    kb = os.path.getsize(pdf_path) / 1024
    print(f"Generated US Letter PDF: {pdf_path} ({kb:.0f} KB) | QR -> {url}")


if __name__ == "__main__":
    main()
