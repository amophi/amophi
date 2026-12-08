#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""README 에 쓰는 배지를 assets/badges/ 에 SVG 로 만든다.

    python tools/badges.py             전부 다시 만들고 README 를 검사한다
    python tools/badges.py --offline   네트워크 없이 만든다 (값을 읽어 오는 배지는 그대로 둔다)
    python tools/badges.py --check     만들지 않고 README 만 검사한다 (그림은 모두 저장소 안의 파일이어야 한다)

파이썬 표준 라이브러리만 쓴다.

배지 더하기
    기술 배지   아래 TECH 에 (파일 이름, 글자, 바탕색, 아이콘, 아이콘 색) 한 줄을 더한다.
    아이콘      icons.json 에 simple-icons(https://simpleicons.org, CC0) 의 24x24 path 를 이름으로 넣는다.
    README      ![글자](assets/badges/<파일 이름>.svg) 로 쓴다.

글자는 glyphs.json 에 담은 DejaVu Sans 윤곽선으로 그린다. 보는 기기에 그 글꼴이 없어도 같은 모양이고,
배지 서버를 거치지 않으므로 서버가 느릴 때 그림이 깨지지 않는다.
"""
import html
import json
import math
import re
import sys
import urllib.request
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
OUT = ROOT / "assets" / "badges"
GLYPHS = json.loads((TOOLS / "glyphs.json").read_text(encoding="utf-8"))
ICONS = json.loads((TOOLS / "icons.json").read_text(encoding="utf-8"))
UPM = GLYPHS["unitsPerEm"]
CAP = GLYPHS["capHeight"] / UPM

# 기술 배지: 파일 이름, 글자, 바탕색, 아이콘, 아이콘 색
TECH = [
    ("kotlin", "Kotlin", "7F52FF", "kotlin", "FFFFFF"),
    ("csharp", "C#", "512BD4", "dotnet", "FFFFFF"),
    ("cpp", "C++", "00599C", "cplusplus", "FFFFFF"),
    ("python", "Python", "3776AB", "python", "FFFFFF"),
    ("java", "Java", "437291", "openjdk", "FFFFFF"),
    ("javascript", "JavaScript", "F7DF1E", "javascript", "000000"),
    ("typescript", "TypeScript", "3178C6", "typescript", "FFFFFF"),
    ("android", "Android", "34A853", "android", "FFFFFF"),
    ("jetpack-compose", "Jetpack Compose", "4285F4", "jetpackcompose", "FFFFFF"),
    ("dotnet-wpf", ".NET WPF", "512BD4", "dotnet", "FFFFFF"),
    ("vscode-extension", "VS Code Extension", "007ACC", None, None),
    ("react", "React", "20232A", "react", "61DAFB"),
    ("nextjs", "Next.js", "000000", "nextdotjs", "FFFFFF"),
    ("nodejs", "Node.js", "5FA04E", "nodedotjs", "FFFFFF"),
    ("spring-boot", "Spring Boot", "6DB33F", "springboot", "FFFFFF"),
    ("supabase", "Supabase", "3FCF8E", "supabase", "FFFFFF"),
    ("postgresql", "PostgreSQL", "4169E1", "postgresql", "FFFFFF"),
    ("mysql", "MySQL", "4479A1", "mysql", "FFFFFF"),
    ("mariadb", "MariaDB", "003545", "mariadb", "FFFFFF"),
    ("prisma", "Prisma", "2D3748", "prisma", "FFFFFF"),
    ("onnx-runtime", "ONNX Runtime", "005CED", "onnx", "FFFFFF"),
    ("tensorflow", "TensorFlow", "FF6F00", "tensorflow", "FFFFFF"),
    ("unity", "Unity", "000000", "unity", "FFFFFF"),
    ("photon", "Photon", "004480", None, None),
    ("git", "Git", "F05032", "git", "FFFFFF"),
    ("github-actions", "GitHub Actions", "2088FF", "githubactions", "FFFFFF"),
    ("figma", "Figma", "F24E1E", "figma", "FFFFFF"),
    ("notion", "Notion", "000000", "notion", "FFFFFF"),
]

# 연결 배지: 파일 이름, 왼쪽 글자(없으면 None), 오른쪽 글자, 왼쪽 (바탕, 글자), 오른쪽 (바탕, 글자), 아이콘
LINK = [
    ("link-portfolio", "Portfolio", "amophi.github.io", ("555555", "FFFFFF"), ("0969DA", "FFFFFF"), None),
    ("link-gmail", "Gmail", "nawwhod@gmail.com", ("555555", "FFFFFF"), ("EA4335", "FFFFFF"), "gmail"),
    ("link-sovis", None, "SOVIS-Team", None, ("3182F6", "FFFFFF"), "github"),
    ("link-mevi", None, "MEVI-TEAM", None, ("8250DF", "FFFFFF"), "github"),
]

# 값을 읽어 오는 배지: 파일 이름, 왼쪽 글자, 오른쪽 바탕색, 값을 읽는 함수
SV_RELEASES = "https://api.github.com/repos/SOVIS-Team/SoundVisualizer-%s/releases?per_page=100&page=%d"
OPEN_VSX_API = "https://open-vsx.org/api/amophi/android-panel"


def read_json(url):
    request = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "readme-badges"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def release_downloads(platform, extension):
    """SoundVisualizer 의 모든 릴리스에서 설치 파일(.apk 또는 .zip)을 내려받은 횟수를 더한다 (팀 사이트의 '누적 다운로드'와 같은 셈)"""
    total = 0
    for page in range(1, 11):
        releases = read_json(SV_RELEASES % (platform, page))
        if not releases:
            break
        for release in releases:
            for asset in release.get("assets", []):
                if str(asset.get("name", "")).lower().endswith(extension):
                    total += int(asset.get("download_count", 0))
    return count_text(total) + " downloads"


def download_count():
    return count_text(int(read_json(OPEN_VSX_API)["downloadCount"])) + " downloads"


LIVE = [
    ("live-sv-android-downloads", "Android", "34A853", lambda: release_downloads("Android", ".apk")),
    ("live-sv-windows-downloads", "Windows", "0078D4", lambda: release_downloads("Windows", ".zip")),
    ("live-open-vsx", "Open VSX", "C160EF", download_count),
]


def count_text(n):
    """1306 -> 1.3k, 13060 -> 13k"""
    for limit, unit in ((1_000_000, "M"), (1_000, "k")):
        if n >= limit:
            scaled = n / limit
            text = "%.1f" % (math.floor(scaled * 10) / 10) if scaled < 10 else "%d" % scaled
            return text.replace(".0", "") + unit
    return str(n)


def num(value):
    text = ("%.2f" % value).rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


TOKEN = re.compile(r"[MLQZ]|-?\d+(?:\.\d+)?")


def place(outline, scale, left, baseline):
    """글꼴 단위 윤곽선을 배지 좌표로 옮긴다."""
    out = []
    is_x = True
    for token in TOKEN.findall(outline):
        if token in "MLQZ":
            out.append(token)
            is_x = True
            continue
        value = left + float(token) * scale if is_x else baseline - float(token) * scale
        if out[-1] not in "MLQZ":
            out.append(" ")
        out.append(num(value))
        is_x = not is_x
    return "".join(out)


def run(text, weight, size, left, baseline, spacing=0.0):
    """글자 줄의 path 데이터와 폭을 돌려준다."""
    table = GLYPHS[weight]
    scale = size / UPM
    pen = left
    parts = []
    for char in text:
        if char not in table:
            raise ValueError("glyphs.json 에 없는 글자: %r" % char)
        advance, outline = table[char]
        if outline:
            parts.append(place(outline, scale, pen, baseline))
        pen += advance * scale + spacing
    return "".join(parts), pen - spacing - left


def icon(name, left, top, size, color):
    if name not in ICONS:
        raise ValueError("icons.json 에 없는 아이콘: %s" % name)
    return '<path fill="#%s" transform="translate(%s %s) scale(%s)" d="%s"/>' % (
        color, num(left), num(top), ("%.5f" % (size / 24)).rstrip("0"), ICONS[name])


def ink_on(color):
    """바탕색 위에 올릴 글자색"""
    r, g, b = (int(color[i:i + 2], 16) for i in (0, 2, 4))
    return "333333" if (0.299 * r + 0.587 * g + 0.114 * b) / 255 >= 0.69 else "FFFFFF"


def svg(width, height, title, body):
    label = html.escape(title, quote=True)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img" '
            'aria-label="%s"><title>%s</title>%s</svg>\n') % (width, height, width, height, label, label, body)


def tech_badge(text, color, icon_name, icon_color):
    """높이 28, 대문자 굵은 글자 한 칸"""
    height, size, spacing, margin, icon_size = 28, 10, 1.25, 12, 14
    baseline = (height + CAP * size) / 2
    body = []
    left = margin
    if icon_name:
        body.append(icon(icon_name, 9, (height - icon_size) / 2, icon_size, icon_color))
        left = 9 + icon_size + 9
    outline, width = run(text.upper(), "bold", size, left, baseline, spacing)
    total = math.ceil(left + width + margin)
    body.insert(0, '<rect width="%d" height="%d" fill="#%s"/>' % (total, height, color))
    body.append('<path fill="#%s" d="%s"/>' % (ink_on(color), outline))
    return svg(total, height, text, "".join(body))


def flat_badge(left_text, right_text, left_colors, right_colors, icon_name=None):
    """높이 20, 왼쪽 이름 칸(없어도 됨)과 오른쪽 값 칸"""
    height, size, pad, gap, icon_size = 20, 11, 6, 4, 14
    baseline = (height + CAP * size) / 2
    right_bg, right_ink = right_colors
    body = []
    pen = pad
    split = 0
    if left_text is not None:
        left_bg, left_ink = left_colors
        if icon_name:
            body.append(icon(icon_name, pen, (height - icon_size) / 2, icon_size, left_ink))
            pen += icon_size + gap
        outline, width = run(left_text, "regular", size, pen, baseline)
        body.append('<path fill="#%s" d="%s"/>' % (left_ink, outline))
        split = math.ceil(pen + width + pad)
        pen = split + pad
    elif icon_name:
        body.append(icon(icon_name, pen, (height - icon_size) / 2, icon_size, right_ink))
        pen += icon_size + gap
    outline, width = run(right_text, "regular", size, pen, baseline)
    body.append('<path fill="#%s" d="%s"/>' % (right_ink, outline))
    total = math.ceil(pen + width + pad)
    rects = '<rect x="%d" width="%d" height="%d" fill="#%s"/>' % (split, total - split, height, right_bg)
    if split:
        rects = '<rect width="%d" height="%d" fill="#%s"/>' % (split, height, left_colors[0]) + rects
    title = right_text if left_text is None else "%s: %s" % (left_text, right_text)
    return svg(total, height, title, rects + "".join(body))


def write(name, content, changed):
    path = OUT / (name + ".svg")
    if not path.exists() or path.read_text(encoding="utf-8") != content:
        path.write_text(content, encoding="utf-8", newline="\n")
        changed.append(name)


def build(offline):
    OUT.mkdir(parents=True, exist_ok=True)
    changed, failed = [], []
    made = set()
    for name, text, color, icon_name, icon_color in TECH:
        write(name, tech_badge(text, color, icon_name, icon_color), changed)
        made.add(name)
    for name, left_text, right_text, left_colors, right_colors, icon_name in LINK:
        write(name, flat_badge(left_text, right_text, left_colors, right_colors, icon_name), changed)
        made.add(name)
    for name, left_text, color, read_value in LIVE:
        made.add(name)
        if offline:
            continue
        try:
            value = read_value()
        except Exception as error:  # 값을 못 읽으면 있던 그림을 그대로 둔다
            failed.append("%s (%s)" % (name, error))
            continue
        write(name, flat_badge(left_text, value, ("555555", "FFFFFF"), (color, ink_on(color))), changed)
    extra = sorted(p.stem for p in OUT.glob("*.svg") if p.stem not in made)
    print("배지 %d개, 바뀐 것 %d개%s" % (len(made), len(changed), ": " + ", ".join(changed) if changed else ""))
    if failed:
        print("값을 읽지 못해 그대로 둔 배지: " + "; ".join(failed))
    if extra:
        print("목록에 없는 파일: " + ", ".join(extra))


IMAGE_RE = re.compile(r'!\[[^\]]*\]\(([^)\s]+)\)|<img\b[^>]*?\bsrc="([^"]+)"|<source\b[^>]*?\bsrcset="([^"]+)"')
LINK_RE = re.compile(r'(?<!!)\[[^\]]*\]\(([^)\s]+)\)|<a\b[^>]*?\bhref="([^"]+)"')
OUTSIDE = re.compile(r"[a-z][a-z0-9+.-]*:|//", re.I)


def check():
    """README 의 그림이 모두 저장소 안의 파일인지, 저장소 안을 가리키는 링크가 있는 파일인지 확인한다."""
    problems = []
    for readme in sorted(ROOT.glob("README*.md")):
        text = readme.read_text(encoding="utf-8")
        for match in IMAGE_RE.finditer(text):
            if match.group(3):  # srcset 은 쉼표로 나뉜 후보마다 주소가 맨 앞에 있다
                addresses = [part.split()[0] for part in match.group(3).split(",") if part.strip()]
            else:
                addresses = [match.group(1) or match.group(2)]
            for address in addresses:
                if OUTSIDE.match(address):
                    problems.append("%s: 바깥 주소의 그림 %s" % (readme.name, address))
                elif not (ROOT / address).is_file():
                    problems.append("%s: 없는 그림 파일 %s" % (readme.name, address))
        for match in LINK_RE.finditer(text):
            address = match.group(1) or match.group(2)
            if OUTSIDE.match(address) or address.startswith("#"):
                continue
            if not (ROOT / address.split("#")[0]).exists():
                problems.append("%s: 없는 파일로 가는 링크 %s" % (readme.name, address))
    for line in problems:
        print(line)
    print("README 검사: %s" % ("문제 %d건" % len(problems) if problems else "통과"))
    return not problems


def main(arguments):
    unknown = [a for a in arguments if a not in ("--offline", "--check")]
    if unknown:
        print(__doc__)
        return 2
    if "--check" not in arguments:
        build("--offline" in arguments)
    return 0 if check() else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
