import os, json, zipfile
from PIL import Image, ImageOps, ImageDraw

# Exact clockwise table order verified from contact sheets
RING = ["Elena", "Jesse", "Jolene", "Marisa", "Dave", "Amparo", "Jonas", "Tasha", "Dustin", "Jim"]

# Map every raw file (folder -> filename -> (role, subject, override_round))
# Folder names in raw-drive (note typo 'Amapro' -> 'Amparo')
FOLDER_TO_ARTIST = {
    "Amapro": "Amparo",
    "Candid": "Candid",
    "Dave": "Dave",
    "Dustin": "Dustin",
    "Elena": "Elena",
    "Jesse": "Jesse",
    "Jim": "Jim",
    "Jolene": "Jolene",
    "Jonas": "Jonas",
    "Marisa": "Marisa",
    "Tasha": "Tasha",
}

# Verified visually from sheet_1..sheet_4
FILE_MAP = {
    "Amapro": {
        "IMG_1324.HEIC": ("round", "Amparo", None),
        "IMG_1335.HEIC.png": ("round", "Dave", None),
        "IMG_1336.HEIC": ("round", "Marisa", None),
        "IMG_1337.HEIC.png": ("round", "Jolene", None),
        "IMG_1339.HEIC.png": ("round", "Elena", None),
        "IMG_1348.HEIC": ("round", "Jim", None),
        "IMG_1349.HEIC.png": ("round", "Dustin", None),
        "IMG_1350.HEIC": ("round", "Tasha", None),
        "IMG_8202.PNG": ("reference", "Amparo", 0),
    },
    "Candid": {
        "IMG_1325.HEIC": ("candid", "Candid", 1),
        "IMG_1326.HEIC": ("candid", "Candid", 2),
        "IMG_1327.HEIC": ("candid", "Candid", 3),
        "IMG_1328.HEIC": ("candid", "Candid", 4),
        "IMG_1329.HEIC": ("candid", "Candid", 5),
        "IMG_1330.HEIC": ("candid", "Candid", 6),
        "IMG_1331.HEIC": ("candid", "Candid", 7),
        "IMG_1332.HEIC": ("candid", "Candid", 8),
        "IMG_1333.HEIC": ("candid", "Candid", 9),
        "IMG_1334.HEIC": ("candid", "Candid", 10),
        "IMG_1340.HEIC": ("candid", "Candid", 11),
        "IMG_1341.HEIC": ("candid", "Candid", 12),
        "IMG_1342.HEIC": ("candid", "Candid", 13),
        "IMG_1343.HEIC": ("candid", "Candid", 14),
        "IMG_1344.HEIC": ("candid", "Candid", 15),
        "IMG_1345.HEIC": ("candid", "Candid", 16),
        "IMG_1346.HEIC": ("candid", "Candid", 17),
        "IMG_3804.heic": ("candid", "Candid", 18),
        "IMG_3805.heic": ("candid", "Candid", 19),
        "IMG_3806.heic": ("candid", "Candid", 20),
        "IMG_3808.heic": ("candid", "Candid", 21),
        "IMG_3809.heic": ("candid", "Candid", 22),
    },
    "Dave": {
        "IMG_3346.HEIC.png": ("round", "Dave", 1),
        "IMG_3347.HEIC": ("round", "Marisa", None),
        "IMG_3348.HEIC": ("round", "Jolene", None),
        "IMG_3349.HEIC": ("round", "Jesse", None),
        "IMG_3350.HEIC": ("round", "Elena", None),
        "IMG_3351.HEIC": ("round", "Jim", None),
        "IMG_3352.HEIC.png": ("round", "Dustin", None),
        "IMG_3353.HEIC.png": ("round", "Tasha", None),
        "IMG_3355.HEIC.png": ("round", "Jonas", None),
        "IMG_3356.HEIC.png": ("round", "Amparo", None),
        "IMG_8199.PNG": ("reference", "Dave", 0),
    },
    "Dustin": {
        "IMG_6337.HEIC.jpeg": ("round", "Dustin", None),
        "IMG_6338.HEIC.jpeg": ("round", "Tasha", None),
        "IMG_6339.HEIC.jpeg": ("round", "Jonas", None),
        "IMG_6340.HEIC.jpeg": ("round", "Amparo", None),
        "IMG_6341.HEIC.jpeg": ("round", "Dave", None),
        "IMG_6342.HEIC.jpeg": ("round", "Marisa", None),
        "IMG_6343.HEIC.jpeg": ("round", "Jolene", None),
        "IMG_6344.HEIC.jpeg": ("round", "Jesse", None),
        "IMG_6345.HEIC.jpeg": ("round", "Elena", None),
        "IMG_6347.HEIC.jpeg": ("round", "Jim", None),
        "IMG_8191.PNG": ("reference", "Dustin", 0),
    },
    "Elena": {
        "IMG_8194.PNG": ("reference", "Elena", 0),
        "IMG_8948.heic": ("round", "Elena", 1),
        "IMG_8949.heic": ("round", "Jim", None),
        "IMG_8950.heic": ("round", "Dustin", None),
        "IMG_8951.heic": ("round", "Tasha", None),
        "IMG_8952.heic": ("round", "Jonas", None),
        "IMG_8953.heic": ("round", "Amparo", None),
        "IMG_8954.heic": ("round", "Dave", None),
        "IMG_8955.heic": ("round", "Marisa", None),
        "IMG_8956.heic": ("round", "Jolene", None),
        "IMG_8957.heic": ("round", "Elena", 10),
    },
    "Jesse": {
        "IMG_3817.HEIC": ("round", "Jesse", None),
        "IMG_3821.HEIC": ("round", "Elena", None),
        "IMG_3826.HEIC": ("round", "Jim", None),
        "IMG_3829.HEIC": ("round", "Dustin", None),
        "IMG_3830.HEIC": ("round", "Tasha", None),
        "IMG_3833.HEIC": ("round", "Jonas", None),
        "IMG_3836.HEIC": ("round", "Amparo", None),
        "IMG_3837.HEIC": ("round", "Dave", None),
        "IMG_3840.HEIC": ("round", "Marisa", None),
        "IMG_3841.HEIC": ("round", "Jolene", None),
        "IMG_8203.PNG": ("reference", "Jesse", 0),
    },
    "Jim": {
        "20261223_182929.jpg": ("round", "Jim", None),
        "1000017120.jpg": ("round", "Dustin", None),
        "1000017121.jpg": ("round", "Tasha", None),
        "1000017122.jpg": ("round", "Jonas", None),
        "1000017123.jpg": ("round", "Amparo", None),
        "1000017124.jpg": ("round", "Dave", None),
        "1000017125.jpg": ("round", "Marisa", None),
        "1000017126.jpg": ("round", "Jolene", None),
        "1000017127.jpg": ("round", "Jesse", None),
        "IMG_8206.PNG": ("reference", "Jim", 0),
    },
    "Jolene": {
        "1000028495.jpg": ("round", "Jolene", None),
        "1000028496.jpg": ("round", "Jesse", None),
        "1000028498.jpg": ("round", "Elena", None),
        "1000028499.jpg": ("round", "Jim", None),
        "1000028500.jpg": ("round", "Dustin", None),
        "1000028501.jpg": ("round", "Tasha", None),
        "1000028502.jpg": ("round", "Jonas", None),
        "1000028503.jpg": ("round", "Amparo", None),
        "1000028504.jpg": ("round", "Dave", None),
        "IMG_8207.PNG": ("reference", "Jolene", 0),
    },
    "Jonas": {
        "IMG_0180.heic": ("round", "Jonas", None),
        "IMG_0181.heic": ("round", "Amparo", None),
        "IMG_0182.heic": ("round", "Dave", None),
        "IMG_0183.heic": ("round", "Marisa", None),
        "IMG_0184.heic": ("round", "Jolene", None),
        "IMG_0185.heic": ("round", "Jesse", None),
        "IMG_0186.heic": ("round", "Elena", None),
        "IMG_0187.heic": ("round", "Jim", None),
        "IMG_0188.heic": ("round", "Dustin", None),
        "IMG_0189.heic": ("round", "Tasha", None),
        "IMG_8201.PNG": ("reference", "Jonas", 0),
    },
    "Marisa": {
        "IMG_3810.HEIC.png": ("round", "Marisa", None),
        "IMG_3811.HEIC.png": ("round", "Jolene", None),
        "IMG_3812.HEIC.png": ("round", "Jesse", None),
        "IMG_3813.HEIC.png": ("round", "Elena", None),
        "IMG_3814.HEIC.png": ("round", "Jim", None),
        "IMG_3815.HEIC.png": ("round", "Dustin", None),
        "IMG_3817.HEIC.png": ("round", "Jonas", None),
        "IMG_3818.HEIC.png": ("round", "Amparo", None),
        "IMG_3819.HEIC.png": ("round", "Dave", None),
        "IMG_8190.PNG": ("reference", "Marisa", 0),
    },
    "Tasha": {
        "IMG_8200.PNG": ("reference", "Tasha", 0),
        "IMG_8208.heic": ("round", "Tasha", None),
        "IMG_8209.heic": ("round", "Jonas", None),
        "IMG_8215.HEIC": ("round", "Amparo", None),
        "IMG_8216.HEIC": ("round", "Dave", None),
        "IMG_8217.HEIC": ("round", "Marisa", None),
        "IMG_8218.HEIC": ("round", "Jolene", None),
        "IMG_8219.HEIC": ("round", "Jesse", None),
        "IMG_8220.HEIC": ("round", "Elena", None),
        "IMG_8221.HEIC": ("round", "Jim", None),
        "IMG_8222.HEIC": ("round", "Dustin", None),
    },
}

# Wait: notice in Marisa's folder IMG_3816 is absent (she didn't take Tasha's), and in Amapro IMG_1338/Jesse and Jonas weren't photographed.
# All .HEIC.png files need 90° clockwise rotation (ROTATE_270 in PIL)
def needs_cw_rotation(fname):
    return fname.endswith(".HEIC.png")

def compute_round(subject, artist, override):
    if override is not None:
        return override
    # Canvas starts at subject (round 1), moves clockwise in RING
    return ((RING.index(artist) - RING.index(subject)) % len(RING)) + 1

site_web = "site/assets/photos/web"
site_thumb = "site/assets/photos/thumbs"
site_full = "site/assets/photos/full"
os.makedirs(site_web, exist_ok=True)
os.makedirs(site_thumb, exist_ok=True)
os.makedirs(site_full, exist_ok=True)
os.makedirs("site/assets/downloads", exist_ok=True)

records = []
count = 0

for folder, fmap in FILE_MAP.items():
    artist = FOLDER_TO_ARTIST[folder]
    for orig_name, (role, subject, override_r) in fmap.items():
        src = os.path.join("work/converted", folder, orig_name + ".jpg")
        assert os.path.exists(src), f"Missing {src}"
        rnum = compute_round(subject, artist, override_r) if role == "round" else override_r

        slug_sub = subject.lower()
        slug_art = artist.lower()
        if role == "reference":
            clean_name = f"{slug_sub}-00-reference.jpg"
        elif role == "candid":
            clean_name = f"candid-{rnum:02d}.jpg"
        else:
            clean_name = f"{slug_sub}-round-{rnum:02d}-by-{slug_art}.jpg"

        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            if needs_cw_rotation(orig_name):
                im = im.transpose(Image.Transpose.ROTATE_270)
            # Full downloadable (max 1650px, quality 84 - crisp print quality & fast ZIP under 50MB!)
            im_full = im.copy()
            im_full.thumbnail((1650, 1650), Image.Resampling.LANCZOS)
            full_path = os.path.join(site_full, clean_name)
            im_full.save(full_path, "JPEG", quality=84, optimize=True, progressive=True)

            # Web lightbox size (max 1200px, quality 84)
            im_web = im.copy()
            im_web.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
            web_path = os.path.join(site_web, clean_name)
            im_web.save(web_path, "JPEG", quality=84, optimize=True, progressive=True)

            # Thumb (max 520px, quality 80)
            im_th = im.copy()
            im_th.thumbnail((520, 520), Image.Resampling.LANCZOS)
            th_path = os.path.join(site_thumb, clean_name)
            im_th.save(th_path, "JPEG", quality=80, optimize=True, progressive=True)

            w, h = im_full.size
            records.append({
                "file": clean_name,
                "role": role,
                "subject": subject,
                "artist": artist,
                "round": rnum,
                "width": w,
                "height": h,
                "web": f"assets/photos/web/{clean_name}",
                "thumb": f"assets/photos/thumbs/{clean_name}",
                "full": f"assets/photos/full/{clean_name}",
                "orig": f"{folder}/{orig_name}",
            })
            count += 1

# Group by subject in clean order
portraits = []
for person in ["Amparo", "Jesse", "Elena", "Dave", "Tasha", "Dustin", "Jim", "Jolene", "Marisa", "Jonas"]:
    ref = [r for r in records if r["subject"] == person and r["role"] == "reference"][0]
    stages = sorted([r for r in records if r["subject"] == person and r["role"] == "round"], key=lambda x: x["round"])
    portraits.append({
        "id": person.lower(),
        "name": person,
        "reference": ref,
        "stages": stages,
        "final": stages[-1] if stages else ref,
    })

candids = sorted([r for r in records if r["role"] == "candid"], key=lambda x: x["round"])

catalog = {
    "total_photos": count,
    "ring_order": RING,
    "portraits": portraits,
    "candids": candids,
}
with open("work/photo_catalog.json", "w") as f:
    json.dump(catalog, f, indent=2)

# Create downloadable ZIP of all normalized full-res photos organized into clean folders!
zip_path = "site/assets/downloads/painting-party-2026-photos.zip"
with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED) as zf:
    for p in portraits:
        # Reference + stages inside subject folder
        zf.write(os.path.join(site_full, p["reference"]["file"]), f"By-Portrait/{p['name']}/{p['reference']['file']}")
        for st in p["stages"]:
            zf.write(os.path.join(site_full, st["file"]), f"By-Portrait/{p['name']}/{st['file']}")
        # Also copy final masterpiece to a quick 'Finished-Masterpieces' folder inside the zip!
        if p["stages"]:
            zf.write(os.path.join(site_full, p["final"]["file"]), f"Finished-Masterpieces/{p['name']}-finished.jpg")
    for c in candids:
        zf.write(os.path.join(site_full, c["file"]), f"Party-Candids/{c['file']}")

zip_mb = os.path.getsize(zip_path) / (1024 * 1024)
print(f"Normalized {count} photos! ZIP size: {zip_mb:.1f} MB")

# Generate verification evolution sheet: 1 row per portrait showing Ref + all stages in chronological order!
tw, th = 140, 175
pad = 10
cols = 11
canvas_w = pad + cols * (tw + pad)
canvas_h = pad + len(portraits) * (th + 30 + pad)
sheet = Image.new("RGB", (canvas_w, canvas_h), (244, 236, 225))
draw = ImageDraw.Draw(sheet)

for row_i, p in enumerate(portraits):
    y = pad + row_i * (th + 30 + pad)
    draw.text((pad, y), f"{p['name'].upper()} ({len(p['stages'])} stages)", fill=(34, 27, 24))
    y_img = y + 18
    seq = [p["reference"]] + p["stages"]
    for col_i, item in enumerate(seq):
        x = pad + col_i * (tw + pad)
        with Image.open(os.path.join(site_thumb, item["file"])) as im:
            im.thumbnail((tw, th))
            ox = x + (tw - im.width) // 2
            oy = y_img + (th - im.height) // 2
            draw.rectangle([x, y_img, x + tw, y_img + th], fill=(225, 217, 205))
            sheet.paste(im, (ox, oy))
        lbl = "REF" if item["role"] == "reference" else f"R{item['round']} {item['artist'][:5]}"
        draw.text((x + 2, y_img + th + 2), lbl, fill=(34, 27, 24))

sheet.save("work/evolution_verify.jpg", quality=86)
print("Saved work/evolution_verify.jpg", sheet.size)
