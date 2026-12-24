#!/usr/bin/env python3
"""
Builds site/data/movies.json from work/movies/all_videos.json:
  - 2 Featured embedded classics (Christmas 1989 + longest Camping 1991)
  - Full searchable, categorized index of all 117 videos from 'Jesse's Early Family Movies'
    with clean titles, inferred descriptions, preview thumbnails, streaming & download links.
"""
import json, os, re
from PIL import Image

with open("work/movies/all_videos.json") as f:
    raw = json.load(f)

os.makedirs("site/assets/movies", exist_ok=True)
for src, dst in [
    ("work/movies/xmas89_2.jpg", "site/assets/movies/christmas-1989-poster.jpg"),
    ("work/movies/camp91_3_1.jpg", "site/assets/movies/camping-1991-3-poster.jpg"),
]:
    if os.path.exists(src):
        with Image.open(src) as im:
            im.convert("RGB").resize((854, 480), Image.Resampling.LANCZOS).save(dst, "JPEG", quality=88, optimize=True)


def clean_title(filename):
    base = re.sub(r"\.(mp4|avi|mov|m4v)$", "", filename, flags=re.I)
    base = base.replace("[1]", " (Alt)").replace("_", " ")
    fixes = [
        ("Westling", "Wrestling"),
        ("Aniversary", "Anniversary"),
        ("Danceing", "Dancing"),
        ("Huckelberry", "Huckleberry"),
        ("Swiming", "Swimming"),
        ("swiming", "Swimming"),
        ("HotelLoby", "Hotel Lobby"),
        ("DancePractice", "Dance Practice"),
        ("HangingLights", "Hanging Lights"),
        ("KidsDancing", "Kids Dancing"),
        ("Dustin'sConcert", "Dustin’s Concert"),
        ("HuckleberryPicking", "Huckleberry Picking"),
        ("BlowAwayVacation", "Blown Away Vacation"),
        ("BlownAwayVacation", "Blown Away Vacation"),
        ("hottube", "Hot Tub"),
        ("hottub", "Hot Tub"),
        ("Hottub", "Hot Tub"),
        ("w- Shari", "with Shari"),
        ("B-Day", "Birthday"),
        ("Davey Crocket", "Davy Crockett"),
        ("DanceParty", "Dance Party"),
    ]
    for old, new in fixes:
        base = base.replace(old, new)
    # No em-dashes or en-dashes; just clean natural titles
    base = re.sub(r"\s*[-–—]+\s*", " ", base)
    base = re.sub(r"\s+", " ", base).strip()
    if base == "MVI 6388":
        base = "Home Movie Clip (MVI 6388)"
    return base


def extract_year(name):
    m = re.search(r"(19[89]\d|20[0-2]\d)", name)
    return m.group(1) if m else ""


def categorize(name, folder):
    low = (name + " " + folder).lower()
    if any(k in low for k in ["christmas", "new year", "halloween", "sledding", "snow fort", "leavenworth"]):
        return "Holidays & Winter"
    if any(k in low for k in ["camping", "packwood", "deep lake", "steptoe", "davey", "rock in the pants"]):
        return "Camping & Packwood"
    if any(k in low for k in ["edmonton", "fairmont", "jasper"]):
        return "Canada Road Trip"
    if any(k in low for k in ["wrestling", "westling", "soccer", "baseball", "home run", "dance", "band", "concert", "talent", "play", "bart man", "whole new world", "news report", "scooter"]):
        return "Kids, Sports & Shows"
    return "Family & Milestones"


def infer_description(title, orig_name, folder, year, mb):
    low = orig_name.lower()
    if orig_name == "Christmas-1989.mp4":
        return "Christmas 1989 at home with organ music by the glowing tree, boxes of holiday lights, and living room memories on tape."
    if orig_name == "Camping - 1991-3.mp4":
        return "Peak 1991 summer camping by the trailer and river, climbing trees, and hanging out in the back of the van with the dog."
    if orig_name == "Camping - 1991-2.mp4":
        return "1991 summer camping by the trailer, picnic table critter boxes, and running around the sunny campground field."
    if orig_name == "Camping - 1991.mp4":
        return "The longest tape from the 1991 summer camping trip with van road trip scenes and campsite hangouts."
    if "hanginglights" in low:
        return "Putting up the holiday lights for Christmas 1989."
    if "kidsdancing" in low:
        return "The kids breaking out their dance moves during Christmas 1989."
    if "dustin'sconcert" in low:
        return "Dustin performing at his 1989 holiday school concert."
    if "christmas-1989-5-morning" in low:
        return "Christmas morning 1989 with presents, pajamas, and holiday excitement."
    if "christmas 1991" in low:
        return "Family Christmas celebration from 1991."
    if "christmas 1995" in low:
        part = "Part 2 of " if "-2" in low else ""
        return f"{part}Christmas 1995 with the family."
    if "new years eve 1995" in low:
        return "Ringing in the new year together on New Year’s Eve 1995."
    if "camping - 1991" in low:
        return "More footage from the 1991 family camping trip."
    if "lake ronan" in low:
        return "Summer 1993 camping along Lake Ronan."
    if "camping 1993" in low and "dance" in low:
        return "Campsite dancing and silliness from the 1993 camping trip."
    if "sing a rainbow" in low:
        return "Family sing-along (“Sing a Rainbow”) from the 1993 camping trip."
    if "camping 1993" in low:
        return "Highlights from the 1993 family camping trip."
    if "packwood" in low or folder == "Packwood":
        if "huckleberry" in low or "huckelberry" in low:
            return f"Picking wild huckleberries in Packwood{f' ({year})' if year else ''}."
        if "singing in van" in low:
            return "Road-trip sing-along in the van on the way to Packwood (1990)."
        if "hot tub" in low or "hottub" in low or "hottube" in low:
            return f"Cabin tour and hot tub fun at Packwood{f' ({year})' if year else ''}."
        if "elk droppings" in low:
            return "Trail discoveries and laughs in Packwood (1990)."
        if "laughing bridge" in low:
            return "Crossing Laughing Bridge during the 1991 Packwood trip."
        if "3 pretties" in low:
            return "Family fun at Packwood in 1991."
        if "talent show" in low:
            return "Homemade family talent show at the Packwood cabin."
        if "davey" in low:
            return "Classic Davy Crockett sing-along / skit from the Packwood tapes."
        if "rock in the pants" in low:
            return "Goofy family moment captured on the Packwood trip."
        if "packwood lake" in low:
            return "Scenic time out at Packwood Lake."
        return f"Cabin and woods home video from Packwood{f' ({year})' if year else ''}."
    if "edmonton" in low:
        if "waterpark" in low:
            return "Splashing around at the West Edmonton Mall Waterpark."
        if "swim" in low:
            return "Pool time on the Edmonton family road trip."
        if "hotel" in low:
            return "Exploring the hotel lobby and hanging out in Edmonton."
        if "rest stop" in low:
            return "Road-trip rest stop on the way to Edmonton."
        return "Highlights from the family road trip to Edmonton."
    if "jasper" in low:
        if "elk" in low:
            return "Spotting elk up close in Jasper National Park."
        return "Mountain scenery and stops through Jasper on the Canada road trip."
    if "fairmont" in low:
        if "swim" in low:
            return "Soaking and swimming at Fairmont Hot Springs."
        return "Family vacation footage from Fairmont Hot Springs."
    if "50th" in low:
        if "bob and alice" in low:
            return "Celebrating Bob & Alice’s 50th Wedding Anniversary."
        if "letters" in low:
            return "Reading anniversary letters for Grandma & Grandpa’s 50th."
        if "pictures" in low:
            return "Family photo session at Grandma & Grandpa’s 50th Anniversary."
        return "Celebrating Grandma & Grandpa’s 50th Wedding Anniversary."
    if "dick and debbie" in low:
        return f"Visiting Dick & Debbie{f' in {year}' if year else ''} with family."
    if "westling" in low:
        return "Dustin on the wrestling mat in 1989."
    if "band concert" in low:
        return "Jesse performing in his 1989 school band concert."
    if "soccer" in low:
        if "tasha" in low:
            return "Tasha out on the soccer field."
        if "awards" in low:
            return "Jesse’s soccer team awards ceremony."
        return f"Jesse playing youth soccer{f' ({year})' if year else ''}."
    if "home run" in low:
        return "Jesse smashing a home run on the ballfield."
    if "baseball" in low:
        who = "Dustin" if "dustin" in low else "Jesse"
        return f"{who} at bat and in the field during youth baseball."
    if "tasha" in low:
        if "news report" in low:
            return "Tasha anchoring her very own homemade news broadcast."
        if "halloween" in low:
            return "Tasha’s Halloween birthday celebration."
        if "talent" in low:
            return "Tasha’s talent show performance."
        if "dance" in low:
            return f"Tasha’s dance routine{f' ({year})' if year else ''}."
    if "bart man" in low:
        return "Peak early-90s “Do the Bartman” living-room performance."
    if "whole new world" in low:
        return "Kids singing along to “A Whole New World.”"
    if "hair cut" in low:
        return "Jesse getting a classic childhood haircut on camera."
    if "sledding" in low:
        return "Winter sledding hills and snow-day laughs."
    if "snow fort" in low:
        return "Building and hanging out in the backyard winter snow fort."
    if "leavenworth" in low:
        return "Family visit to the Bavarian village of Leavenworth."
    if "deep lake" in low:
        return "Summer 1991 lake day at Deep Lake."
    if "steptoe" in low:
        return "Early family trip up to Steptoe Butte."
    if "grandma fox" in low:
        return "Celebrating Grandma Fox’s birthday."
    if "grandma wilma" in low:
        return "Sweet moments with Grandma Wilma and the kids."
    if "painting the house" in low:
        return "All-hands family project painting the house."
    if "rainstorm" in low:
        return "A dramatic July summer rainstorm caught on camcorder."
    if "scooter" in low:
        return "Playful childhood backyard clip (“Scooter Bang Bang”)."
    if "blow" in low and "vacation" in low:
        return "The kids putting on their “Blown Away Vacation” play."
    if "danceparty" in low:
        return "Living-room family dance party."
    if "intro" in low:
        return "Opening reel intro from the family VHS transfer."
    return f"Digitized family home video{f' from {year}' if year else ''} ({mb:.0f} MB)."


featured = [
    {
        "id": "13BfhJ7OSCAnfLmpxwWHeAAZS29qFIMfc",
        "title": "Christmas 1989",
        "year": "1989",
        "duration": "3:15",
        "description": "Christmas 1989 at home with organ music by the glowing tree, boxes of holiday lights, and living room memories on tape.",
        "streamUrl": "assets/movies/christmas-1989.mp4",
        "downloadUrl": "assets/movies/christmas-1989.mp4",
        "downloadFilename": "Christmas-1989.mp4",
        "posterUrl": "assets/movies/christmas-1989-poster.jpg",
    },
    {
        "id": "1juQtvYtFDYVYeGkCd89VDs3ahGvs0leJ",
        "title": "Camping 1991 (Part 3)",
        "year": "1991",
        "duration": "2:05",
        "description": "Peak 1991 summer camping by the trailer and river, climbing trees, and hanging out in the back of the van with the dog.",
        "streamUrl": "assets/movies/camping-1991-3.mp4",
        "downloadUrl": "assets/movies/camping-1991-3.mp4",
        "downloadFilename": "Camping-1991-3.mp4",
        "posterUrl": "assets/movies/camping-1991-3-poster.jpg",
    },
]

catalog = []
for v in sorted(raw, key=lambda x: (categorize(x["name"], x.get("folder", "")), x["name"].lower())):
    fid = v["id"]
    orig = v["name"]
    folder = v.get("folder", "Main")
    mb = int(v.get("size", 0) or 0) / (1024 * 1024)
    title = clean_title(orig)
    year = extract_year(orig)
    cat = categorize(orig, folder)
    desc = infer_description(title, orig, folder, year, mb)

    local_poster = ""
    if fid == "13BfhJ7OSCAnfLmpxwWHeAAZS29qFIMfc":
        local_poster = "assets/movies/christmas-1989-poster.jpg"
    elif fid == "1juQtvYtFDYVYeGkCd89VDs3ahGvs0leJ":
        local_poster = "assets/movies/camping-1991-3-poster.jpg"

    catalog.append({
        "id": fid,
        "title": title,
        "origName": orig,
        "folder": folder,
        "category": cat,
        "year": year,
        "sizeMb": round(mb, 1),
        "description": desc,
        "poster": local_poster,
        "driveThumb": f"https://drive.google.com/thumbnail?id={fid}&sz=w640",
        "previewUrl": f"https://drive.google.com/file/d/{fid}/preview",
        "viewUrl": f"https://drive.google.com/file/d/{fid}/view",
        "downloadUrl": f"https://drive.google.com/uc?export=download&id={fid}",
    })

out = {
    "folderId": "1CiUQWwCYxknd3oNjVBDWkW_fc7jlPUyO",
    "folderUrl": "https://drive.google.com/drive/folders/1CiUQWwCYxknd3oNjVBDWkW_fc7jlPUyO",
    "totalVideos": len(catalog),
    "featured": featured,
    "categories": [
        "All",
        "Holidays & Winter",
        "Camping & Packwood",
        "Canada Road Trip",
        "Kids, Sports & Shows",
        "Family & Milestones",
    ],
    "videos": catalog,
}

with open("site/data/movies.json", "w") as f:
    json.dump(out, f, indent=2)

print(f"Indexed {len(catalog)} videos into site/data/movies.json!")
for c_name in out["categories"][1:]:
    n = sum(1 for x in catalog if x["category"] == c_name)
    print(f"  {c_name:24s}: {n}")
