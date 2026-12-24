#!/usr/bin/env python3
"""
Generates a clean, timeless US Letter (8.5 x 11 in) print-ready Holiday Card PDF:
  - Spruce header with "Merry Christmas / From Our Home to Yours / With love from Jesse & Amparo"
    and the framed pair of Jesse & Amparo's painted portraits
  - Generous, left-aligned Holiday Letter signed "Love you all,"
  - Clean static vector SVG QR code & readable permanent URL footer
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
    svg_bytes = svg_bytes.replace('fill="#000000"', 'fill="#133837"')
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

    amparo_p = next(p for p in photos["portraits"] if p["id"] == "amparo")
    jesse_p = next(p for p in photos["portraits"] if p["id"] == "jesse")
    amparo_uri = img_to_data_uri(os.path.join("site", amparo_p["final"]["web"]))
    jesse_uri = img_to_data_uri(os.path.join("site", jesse_p["final"]["web"]))

    note_greeting = content["hero"].get("noteGreeting", "Merry Christmas!")
    note_paras = "\n".join(f"<p>{p}</p>" for p in content["hero"]["noteParagraphs"])
    note_signoff = content["hero"].get("noteSignoff", "Love you all,\nJesse and Amparo").replace("\n", "<br/>")
    note_ps = content["hero"].get("notePS", "")
    hero_kicker = content["hero"].get("kicker", "Christmas 2026")
    hero_headline = content["hero"].get("headline", "Merry Christmas\nFrom Our Home to Yours").replace("\n", "<br/>")
    hero_subline = content["hero"].get("subline", "With love from Jesse & Amparo")

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Merry Christmas 2026 | Jesse &amp; Amparo</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Fraunces:ital,opsz,wght@0,9..144,500..700;1,9..144,400..600&family=Newsreader:ital,wght@0,400..500;1,400&display=swap" rel="stylesheet" />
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
      padding: 0.48in;
      display: flex;
      flex-direction: column;
      background: #f4ece0;
    }}
    .frame-border {{
      flex: 1;
      border: 1.5pt solid #1b4d4b;
      border-radius: 10pt;
      background: #fbf7f0;
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }}

    /* HEADER WITH JESSE & AMPARO PORTRAITS */
    .card-hero {{
      background: #133837;
      color: #f4ece0;
      padding: 0.34in 0.44in 0.32in;
      border-bottom: 4pt solid #b82a24;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.28in;
    }}
    .hero-text {{
      flex: 1;
    }}
    .eyebrow {{
      margin: 0 0 6pt;
      font-size: 7.8pt;
      font-weight: 700;
      letter-spacing: 0.18em;
      text-transform: uppercase;
      color: #f0cf8c;
    }}
    .card-hero h1 {{
      margin: 0;
      font-family: "Fraunces", Georgia, serif;
      font-size: 25.5pt;
      line-height: 1.08;
      font-weight: 700;
      color: #fff8ee;
      letter-spacing: -0.02em;
    }}
    .hero-sub {{
      margin: 9pt 0 0;
      font-family: "Fraunces", Georgia, serif;
      font-style: italic;
      font-size: 13.5pt;
      font-weight: 400;
      color: #f0cf8c;
    }}

    .hero-portraits {{
      display: flex;
      align-items: center;
      gap: 9pt;
      flex-shrink: 0;
    }}
    .hero-mini {{
      width: 0.94in;
      background: #fbf7f0;
      padding: 4.5pt 4.5pt 13pt;
      border-radius: 3.5pt;
      border: 1pt solid rgba(255, 255, 255, 0.35);
    }}
    .hero-mini:first-child {{ transform: rotate(-4deg); }}
    .hero-mini:last-child {{ transform: rotate(3.5deg) translateY(4pt); }}
    .hero-mini img {{
      width: 100%;
      aspect-ratio: 4 / 5;
      object-fit: cover;
      display: block;
      border-radius: 2pt;
    }}

    /* LETTER BODY */
    .letter-section {{
      flex: 1;
      padding: 0.26in 0.60in 0.24in;
      display: flex;
      flex-direction: column;
      justify-content: center;
      background: #fbf7f0;
      text-align: left;
    }}
    .letter-greeting {{
      margin: 0 0 9pt;
      font-family: "Fraunces", Georgia, serif;
      font-style: italic;
      font-size: 14.5pt;
      font-weight: 500;
      color: #b82a24;
    }}
    .letter-section p {{
      margin: 0 0 10pt;
      font-family: "Newsreader", Georgia, serif;
      font-size: 11.4pt;
      line-height: 1.48;
      color: #241d19;
    }}
    .letter-signoff {{
      margin-top: 3pt;
      font-family: "Fraunces", Georgia, serif;
      font-style: italic;
      font-size: 14pt;
      line-height: 1.28;
      font-weight: 500;
      color: #b82a24;
    }}
    .letter-ps {{
      margin: 9pt 0 0 !important;
      font-family: "Newsreader", Georgia, serif !important;
      font-style: italic;
      font-size: 10.3pt !important;
      line-height: 1.44 !important;
      color: #554b43 !important;
    }}

    /* CLEAN QR CODE FOOTER */
    .qr-footer {{
      background: #f4ece0;
      border-top: 1pt solid rgba(30, 24, 21, 0.14);
      padding: 0.28in 0.62in 0.30in;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.36in;
    }}
    .qr-copy {{
      flex: 1;
    }}
    .qr-kicker {{
      margin: 0 0 5pt;
      font-size: 7.8pt;
      font-weight: 700;
      letter-spacing: 0.15em;
      text-transform: uppercase;
      color: #b82a24;
    }}
    .qr-copy h2 {{
      margin: 0 0 7pt;
      font-family: "Fraunces", Georgia, serif;
      font-size: 16pt;
      font-weight: 650;
      color: #133837;
      line-height: 1.15;
    }}
    .qr-copy p {{
      margin: 0 0 11pt;
      font-family: "Newsreader", Georgia, serif;
      font-size: 10.2pt;
      line-height: 1.44;
      color: #4f463e;
    }}
    .qr-url {{
      display: inline-block;
      font-size: 9pt;
      font-weight: 700;
      color: #133837;
      white-space: nowrap;
      background: #fbf7f0;
      padding: 5pt 12pt;
      border-radius: 999px;
      border: 1pt solid rgba(19, 56, 55, 0.3);
    }}

    .qr-box {{
      width: 1.68in;
      height: 1.68in;
      flex-shrink: 0;
      background: #ffffff;
      padding: 6.5pt;
      border-radius: 8pt;
      border: 1.5pt solid #133837;
      display: grid;
      place-items: center;
    }}
    .qr-box svg {{
      width: 100%;
      height: 100%;
      display: block;
    }}
  </style>
</head>
<body>
  <div class="sheet">
    <div class="frame-border">
      <header class="card-hero">
        <div class="hero-text">
          <p class="eyebrow">{hero_kicker}</p>
          <h1>{hero_headline}</h1>
          <p class="hero-sub">{hero_subline}</p>
        </div>
        <div class="hero-portraits">
          <div class="hero-mini"><img src="{jesse_uri}" alt="Jesse" /></div>
          <div class="hero-mini"><img src="{amparo_uri}" alt="Amparo" /></div>
        </div>
      </header>

      <section class="letter-section">
        {f'<div class="letter-greeting">{note_greeting}</div>' if note_greeting else ''}
        {note_paras}
        <div class="letter-signoff">{note_signoff}</div>
        {f'<p class="letter-ps">{note_ps}</p>' if note_ps else ''}
      </section>

      <footer class="qr-footer">
        <div class="qr-copy">
          <p class="qr-kicker">Scan With Your Phone Camera</p>
          <h2>Open Your Holiday Gift</h2>
          <p>Point your camera at the code, or type the link below into any browser. Permanent family page, never expires.</p>
          <div class="qr-url">{display_url}</div>
        </div>
        <div class="qr-box">{qr_svg}</div>
      </footer>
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
