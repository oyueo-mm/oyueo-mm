"""최근 1년의 GitHub 기여를 3D 지형으로 그린다. 표준 라이브러리만 사용한다.

GITHUB_TOKEN=... python scripts/contributions.py <login> <출력 폴더>
"""
import json
import math
import os
import sys
import urllib.request

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionCount}}}}}}"""

THEMES = {
    "light": {"bg": "#ffffff", "border": "#d1d9e0", "text": "#14202b", "muted": "#56616c", "empty": "#e6ebf0",
              "ramp": ["#b5e48c", "#76c893", "#34a0a4", "#1a759f", "#184e77"]},
    "dark": {"bg": "#0d1117", "border": "#30363d", "text": "#f0f6fc", "muted": "#9da7b3", "empty": "#1c232c",
             "ramp": ["#11566b", "#20948b", "#7abe78", "#f0c45c", "#f08054"]},
}
HX, HY = 13.2, 6.0  # 타일의 가로, 세로 반지름
WIDTH, HEIGHT = 834, 470


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-readme"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def shade(color, k):
    return "#" + "".join(f"{min(255, int(int(color[i:i + 2], 16) * k)):02x}" for i in (1, 3, 5))


def draw(cal, theme):
    t = THEMES[theme]
    weeks = cal["weeks"][-53:]
    days = [d for w in weeks for d in w["contributionDays"]]
    peak = max((d["contributionCount"] for d in days), default=0) or 1
    ox, oy = 7 * HX + 24, 96
    bars = []
    for w, week in enumerate(weeks):
        for d in week["contributionDays"]:
            n, y = d["contributionCount"], d["weekday"]
            level = math.sqrt(n / peak)
            h = 3 + 88 * level if n else 3
            color = t["ramp"][min(4, int(level * 5))] if n else t["empty"]
            cx, cy = ox + (w - y) * HX, oy + (w + y) * HY
            a, b = HX - 1, HY - 0.5
            bars.append((w + y, (
                f'<g style="animation-delay:{(w * 0.07 + y * 0.05):.2f}s">'
                f'<path d="M{cx - a:.1f} {cy - h:.1f}l{a:.1f} {b:.1f}v{h:.1f}l{-a:.1f} {-b:.1f}z" fill="{shade(color, .78)}"/>'
                f'<path d="M{cx + a:.1f} {cy - h:.1f}l{-a:.1f} {b:.1f}v{h:.1f}l{a:.1f} {-b:.1f}z" fill="{shade(color, .6)}"/>'
                f'<path d="M{cx:.1f} {cy - h - b:.1f}l{a:.1f} {b:.1f}l{-a:.1f} {b:.1f}l{-a:.1f} {-b:.1f}z" fill="{color}"/></g>')))
    bars.sort(key=lambda b: b[0])
    best = max(days, key=lambda d: d["contributionCount"])
    active = sum(d["contributionCount"] > 0 for d in days)
    font = "Pretendard,-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR',sans-serif"
    stats = [(f'{cal["totalContributions"]:,}', "지난 1년 기여"), (f"{active}일", "활동한 날"),
             (f'{best["contributionCount"]}회', f'최다 기록 {best["date"][5:].replace("-", ".")}')]
    text = "".join(
        f'<text x="{WIDTH - 32}" y="{58 + i * 66}" text-anchor="end" font-size="30" font-weight="700" fill="{t["text"]}">{v}</text>'
        f'<text x="{WIDTH - 32}" y="{80 + i * 66}" text-anchor="end" font-size="14" fill="{t["muted"]}">{k}</text>'
        for i, (v, k) in enumerate(stats))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" font-family="{font}">'
        f'<title>지난 1년 GitHub 기여 {cal["totalContributions"]}회</title>'
        '<style>.b g{animation:hop 7s ease-in-out infinite}@keyframes hop{0%,14%,100%{transform:none}7%{transform:translateY(-13px)}}'
        '@media(prefers-reduced-motion:reduce){.b g{animation:none}}</style>'
        f'<rect x="1" y="1" width="{WIDTH - 2}" height="{HEIGHT - 2}" rx="15" fill="{t["bg"]}" stroke="{t["border"]}"/>'
        f'<g class="b">{"".join(b[1] for b in bars)}</g>{text}</svg>')


def main():
    login, out = sys.argv[1:3]
    sample = os.environ.get("CONTRIB_JSON")
    cal = json.load(open(sample)) if sample else fetch(login, os.environ["GITHUB_TOKEN"])
    os.makedirs(out, exist_ok=True)
    for theme in THEMES:
        with open(os.path.join(out, f"contrib-{theme}.svg"), "w", encoding="utf-8") as f:
            f.write(draw(cal, theme))


if __name__ == "__main__":
    main()
