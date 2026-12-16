import pandas as pd
from collections import defaultdict
from html import escape
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse, parse_qs

BASE_DIR = Path(__file__).resolve().parent


def text_value(value):
    return "" if pd.isna(value) else str(value).strip()


def learning_page_path(value):
    """Use a site-relative HTML file inside learning/, or leave the cell blank."""
    value = text_value(value)
    if not value:
        return ""
    parsed = urlparse(value)
    path = PurePosixPath(value)
    if (parsed.scheme or parsed.netloc or parsed.query or parsed.fragment
            or "\\" in value or path.is_absolute() or ".." in path.parts
            or not path.parts or path.parts[0] != "learning"
            or path.suffix.lower() != ".html"):
        raise ValueError(f"Invalid Learning page: {value!r}. Use learning/filename.html.")
    if not (BASE_DIR / value).is_file():
        raise FileNotFoundError(f"Learning page not found: {value}")
    return value


def learning_link(entry):
    if not entry["learning_page"]:
        return ""
    path = escape(entry["learning_page"], quote=True)
    label = escape(f"Learn more about {entry['term']}", quote=True)
    return f'<a class="learning-link" href="{path}" aria-label="{label}">Learn more</a>'


def get_youtube_id(url):
    if not url or pd.isna(url):
        return None

    url = str(url).strip()
    parsed = urlparse(url)

    if "youtu.be" in parsed.netloc:
        return parsed.path.strip("/")

    if "youtube.com" in parsed.netloc:
        if parsed.path == "/watch":
            return parse_qs(parsed.query).get("v", [None])[0]
        if parsed.path.startswith("/shorts/"):
            return parsed.path.split("/shorts/")[1].split("/")[0]
        if parsed.path.startswith("/embed/"):
            return parsed.path.split("/embed/")[1].split("/")[0]

    return None


def build_entry(row):
    link = text_value(row["YouTube Link"]) or None
    video_id = get_youtube_id(link)
    thumbnail = f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg" if video_id else None

    pub_date = row["Publication Date"] if "Publication Date" in row and pd.notna(row["Publication Date"]) else None
    pub_date_display = pub_date.strftime("%d %b %Y") if pub_date is not None else ""

    return {
        "organ": text_value(row["Organ"]),
        "term": text_value(row["Term"]),
        "variant": text_value(row["Variant/Detail"]),
        "link": link,
        "note": text_value(row["Notes"]),
        "thumbnail": thumbnail,
        "pub_date": pub_date_display,
        "learning_page": learning_page_path(row.get("Learning page", ""))
    }


def generate_glossary():
    df = pd.read_excel(BASE_DIR / "SonoVerse.xlsx")

    df["Publication Date"] = pd.to_datetime(
        df["Publication Date"],
        errors="coerce"
    )

    df_alpha = df.sort_values(
        by=["Organ", "Term"],
        ascending=[True, True]
    )

    df_visual = df.sort_values(
        by=["Organ", "Publication Date"],
        ascending=[True, True]
    )

    grouped_alpha = defaultdict(list)
    grouped_visual = defaultdict(list)

    for _, row in df_alpha.iterrows():
        entry = build_entry(row)
        grouped_alpha[entry["organ"]].append(entry)

    for _, row in df_visual.iterrows():
        entry = build_entry(row)
        grouped_visual[entry["organ"]].append(entry)

    organs = sorted(set(grouped_alpha.keys()) | set(grouped_visual.keys()))

    html = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>SonoVerse Glossary</title>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
body { font-family: Arial, sans-serif; background-color: #f0f4f8; margin: 0; padding: 0; text-align: center; }
header { background-color: #003366; padding: 40px 20px; color: white; display: flex; align-items: center; justify-content: center; gap: 20px; flex-wrap: wrap; }
h1 { margin: 0; font-size: 2.2em; }
.subtitle { font-size: 1.2em; color: #cce0ff; margin: 0; }
.logo { max-width: 100px; width: 100%; height: auto; }
.title-block { text-align: left; }

.controls { max-width: 900px; margin: 25px auto; padding: 0 15px; }
#searchInput, #organSelect, #viewMode {
    padding: 10px; width: 100%; font-size: 1em; margin: 8px 0;
    border: 1px solid #ccc; border-radius: 5px; box-sizing: border-box;
}

.view-note {
    color: #555;
    font-size: 0.9em;
    margin-top: 5px;
}

.section { margin-bottom: 45px; text-align: left; max-width: 1000px; margin-left: auto; margin-right: auto; padding: 0 15px; }
h2 { color: #003366; margin-top: 30px; }

ul { list-style: none; padding-left: 0; }
li { margin-bottom: 10px; font-size: 1em; }
li a { text-decoration: none; color: #0066cc; }
li a:hover { text-decoration: underline; }
.coming-list { color: gray; }
.learning-link {
    display: inline-block; padding: 5px 10px; margin-left: 10px;
    border: 1px solid #0066cc; border-radius: 5px;
    color: #0056ad; background: #edf5ff; font-size: 0.9em;
}
.learning-link:hover { background: #dcecff; text-decoration: none; }
.learning-link:focus-visible { outline: 3px solid #d99b18; outline-offset: 3px; }
.card .learning-link { display: inline-block; color: #0056ad; }
.card-learning { padding: 0 12px 12px; }
.card-learning .learning-link { margin-left: 0; }

.grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
    gap: 18px;
}

.card {
    background: white;
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 3px 10px rgba(0,0,0,0.12);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.card:hover {
    transform: translateY(-3px);
    box-shadow: 0 6px 16px rgba(0,0,0,0.18);
}

.card a { text-decoration: none; color: inherit; display: block; }

.thumb {
    width: 100%;
    aspect-ratio: 16 / 9;
    object-fit: cover;
    background: #d9e2ec;
}

.card-content { padding: 12px; }

.term {
    font-weight: bold;
    color: #003366;
    font-size: 1em;
    margin-bottom: 5px;
}

.variant {
    color: #444;
    font-size: 0.9em;
}

.date {
    color: #0066cc;
    font-size: 0.8em;
    margin-top: 5px;
}

.note {
    color: #666;
    font-size: 0.85em;
    margin-top: 6px;
}

.coming {
    opacity: 0.65;
}

.placeholder {
    width: 100%;
    aspect-ratio: 16 / 9;
    background: #d9e2ec;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #6b7280;
    font-size: 0.9em;
}

.hidden { display: none; }

@media (max-width: 768px) {
    h2 { font-size: 1.2em; }
    li { font-size: 0.95em; }
}
</style>

<script>
function updateViewMode() {
    var mode = document.getElementById("viewMode").value;
    var alphaView = document.getElementById("alphabeticalView");
    var visualView = document.getElementById("visualView");
    var viewNote = document.getElementById("viewNote");

    if (mode === "alphabetical") {
        alphaView.classList.remove("hidden");
        visualView.classList.add("hidden");
        viewNote.textContent = "Findings are grouped by organ and sorted alphabetically.";
    } else {
        alphaView.classList.add("hidden");
        visualView.classList.remove("hidden");
        viewNote.textContent = "Findings are grouped by organ and sorted by publication date.";
    }

    searchGlossary();
}

function searchGlossary() {
    var input = document.getElementById("searchInput").value.toLowerCase();
    var selectedOrgan = document.getElementById("organSelect").value;
    var activeView = document.querySelector(".view-container:not(.hidden)");
    var sections = activeView.querySelectorAll(".section");

    sections.forEach(function(section) {
        var organ = section.getAttribute("data-organ");
        var items = section.querySelectorAll(".search-item");
        var sectionVisible = false;

        items.forEach(function(item) {
            var text = item.textContent.toLowerCase();
            var match = (text.includes(input) && (selectedOrgan === "all" || selectedOrgan === organ));
            item.style.display = match ? "" : "none";
            if (match) sectionVisible = true;
        });

        section.style.display = sectionVisible ? "" : "none";
    });
}

window.onload = function() {
    updateViewMode();
};
</script>
</head>

<body>
<header>
    <img src="sonoverse_icon_only1.png" alt="SonoVerse Logo" class="logo">
    <div class="title-block">
        <h1>SonoVerse</h1>
        <p class="subtitle">Visual Ultrasound Glossary</p>
    </div>
</header>

<div class="controls">
<select id="viewMode" onchange="updateViewMode()">
<option value="alphabetical">Alphabetical list</option>
<option value="visual">Visual cards with YouTube previews</option>
</select>

<div id="viewNote" class="view-note"></div>

<select id="organSelect" onchange="searchGlossary()">
<option value="all">Filter by organ (All)</option>
'''

    for organ in organs:
        html += f"<option value='{escape(organ, quote=True)}'>{escape(organ)}</option>"

    html += '''
</select>
<input type="text" id="searchInput" onkeyup="searchGlossary()" placeholder="Search for terms...">
</div>
'''

    # Alphabetical old-style view
    html += '<div id="alphabeticalView" class="view-container">'

    for organ in organs:
        html += f"<div class='section' data-organ='{escape(organ, quote=True)}'><h2>{escape(organ)}</h2><ul>"

        for entry in grouped_alpha[organ]:
            display = escape(f"{entry['term']} – {entry['variant']}")
            learn_html = learning_link(entry)

            if entry["link"]:
                html += f"""
<li class="search-item">
<a href="{escape(entry['link'], quote=True)}" target="_blank" rel="noopener">{display}</a>
{learn_html}
</li>
"""
            else:
                html += f"""
<li class="search-item coming-list">
{display} (coming soon)
{learn_html}
</li>
"""

        html += "</ul></div>"

    html += "</div>"

    # Visual card view
    html += '<div id="visualView" class="view-container hidden">'

    for organ in organs:
        html += f"<div class='section' data-organ='{escape(organ, quote=True)}'><h2>{escape(organ)}</h2><div class='grid'>"

        for entry in grouped_visual[organ]:
            term = escape(entry["term"], quote=True)
            variant = escape(entry["variant"])
            note = escape(entry["note"])
            link = entry["link"]
            thumbnail = entry["thumbnail"]
            pub_date = entry["pub_date"]
            learn_html = learning_link(entry)
            learn_card = f'<div class="card-learning">{learn_html}</div>' if learn_html else ""

            date_html = f'<div class="date">Published: {pub_date}</div>' if pub_date else ""

            if link:
                html += f"""
<div class="card search-item">
<a href="{escape(link, quote=True)}" target="_blank" rel="noopener">
    <img class="thumb" src="{thumbnail}" alt="{term} video preview">
    <div class="card-content">
        <div class="term">{term}</div>
        <div class="variant">{variant}</div>
        {date_html}
        <div class="note">{note}</div>
    </div>
</a>
{learn_card}
</div>
"""
            else:
                html += f"""
<div class="card coming search-item">
    <div class="placeholder">Coming soon</div>
    <div class="card-content">
        <div class="term">{term}</div>
        <div class="variant">{variant}</div>
        {date_html}
        <div class="note">{note}</div>
    </div>
    {learn_card}
</div>
"""

        html += "</div></div>"

    html += "</div>"
    html += "</body></html>"

    output = BASE_DIR / "glossary.html"
    temporary = output.with_suffix(".html.tmp")
    temporary.write_text(html, encoding="utf-8")
    temporary.replace(output)
    print(f"Generated {output.name}: {len(df)} entries.")


if __name__ == "__main__":
    generate_glossary()
