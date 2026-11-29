"""Draw responsive profile artwork using the standard library."""

import json
from collections import defaultdict
from datetime import date, timedelta
from html import escape
from math import log1p
from pathlib import Path

from anonymous_activity import validate_activity

ROOT = Path(__file__).resolve().parents[1]
PALETTES = {
    'light': {'bg': '#f2f7fa', 'panel': '#e6eff4', 'ink': '#102238', 'muted': '#435b71', 'accent': '#086b57', 'line': '#b9cbd7'},
    'dark': {'bg': '#0b1421', 'panel': '#101f2e', 'ink': '#edf4fc', 'muted': '#a4b6cb', 'accent': '#79ffe1', 'line': '#304657'},
}
BG = 'var(--bg)'
PANEL = 'var(--panel)'
INK = 'var(--ink)'
MUTED = 'var(--muted)'
ACCENT = 'var(--accent)'
LINE = 'var(--line)'
HERO_INTRO = 'Reacher. I build SaaS, iOS apps, and tools. Open-source fixes for Convex, OOXML, and emf-converter.'
HERO_MOTION = '''@media (prefers-reduced-motion:no-preference){
.calendar-week{
  transform-box:fill-box;
  transform-origin:center bottom;
  animation:show-week 600ms cubic-bezier(.23,1,.32,1) var(--delay) both;
}
@keyframes show-week{
  from{opacity:.26;transform:scaleY(.9)}
  to{opacity:1;transform:scaleY(1)}
}
}'''


def svg(width, height, title, description, content, styles=''):
    light, dark = (';'.join(f'--{key}:{value}' for key, value in palette.items()) for palette in PALETTES.values())
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>
<style>
:root{{{light}}}
@media (prefers-color-scheme:dark){{:root{{{dark}}}}}
text{{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;font-variant-numeric:tabular-nums}}
.code{{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}}
{styles}
</style>
<rect width="{width}" height="{height}" rx="12" fill="{BG}"/>
{content}</svg>'''


def text(x, y, value, size, fill, weight=400, anchor='start', code=False):
    font = ' class="code"' if code else ''
    return f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}"{font}>{escape(str(value))}</text>'


def wordmark(label, x, baseline, width, fill, marks):
    item = marks[label]
    scale = width / item['width']
    return f'<path d="{item["path"]}" transform="translate({x} {baseline}) scale({scale:.6f} {-scale:.6f})" fill="{fill}"/>'


def workspace(x, y):
    command = text(91, 188, 'git diff', 21, INK, code=True)
    return f'''<g transform="translate({x} {y})">
<rect width="396" height="256" rx="8" fill="{PANEL}" stroke="{LINE}"/>

<!-- Browser window -->
<rect x="24" y="24" width="220" height="132" rx="8" fill="{BG}" stroke="{LINE}" stroke-width="1.5"/>
<path d="M24 49 H244 M80 49 V156" stroke="{LINE}"/>
<path d="M37 37 h0 M46 37 h0 M55 37 h0" stroke="{MUTED}" stroke-width="4" stroke-linecap="round"/>
<rect x="95" y="32" width="88" height="10" rx="3" fill="{PANEL}"/>
<path d="M36 68 H65 M36 88 H57 M36 108 H62 M36 128 H54" stroke="{MUTED}" stroke-width="3" opacity=".5" stroke-linecap="round"/>
<path d="M96 66 H146" stroke="{MUTED}" stroke-width="4" stroke-linecap="round"/>
<path d="M96 92 H227 M96 112 H227 M96 132 H227" stroke="{LINE}"/>
<path d="M96 125 L122 115 L148 119 L174 97 L200 105 L226 85" fill="none" stroke="{ACCENT}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>

<!-- Phone -->
<rect x="271" y="32" width="101" height="184" rx="15" fill="{BG}" stroke="{LINE}" stroke-width="1.5"/>
<path d="M311 45 H332" stroke="{LINE}" stroke-width="4" stroke-linecap="round"/>
<rect x="282" y="63" width="79" height="55" rx="7" fill="{PANEL}" stroke="{LINE}"/>
<path d="M292 94 H308 L316 79 L326 103 L334 94 H351" fill="none" stroke="{ACCENT}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
<rect x="282" y="130" width="79" height="26" rx="5" fill="{PANEL}"/>
<rect x="282" y="163" width="79" height="26" rx="5" fill="{PANEL}"/>
<path d="M291 143 H332 M291 176 H344" stroke="{MUTED}" stroke-width="3" opacity=".6" stroke-linecap="round"/>
<path d="M309 203 H334" stroke="{LINE}" stroke-width="3" stroke-linecap="round"/>
<path d="M244 93 H271" stroke="{ACCENT}" stroke-dasharray="2 4"/>

<!-- Terminal -->
<rect x="48" y="154" width="207" height="74" rx="8" fill="{BG}" stroke="{LINE}" stroke-width="1.5"/>
<path d="M66 176 l6 6 -6 6" fill="none" stroke="{ACCENT}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
{command}
<path d="M66 206 H232" stroke="{LINE}"/>
<path d="M67 206 H132 M139 206 H179" stroke="{MUTED}" stroke-width="2" opacity=".56" stroke-linecap="round"/>
</g>'''


def hero_description(activity):
    days = activity.get('days', [])
    if not days:
        return f'{HERO_INTRO} No contribution calendar available.'
    first, last = min(days)[0], max(days)[0]
    return (
        f'{HERO_INTRO} GitHub contribution calendar from {first} through {last}, with {active_days(days)}. '
        'Each bar represents one day. Bar heights use a logarithmic scale.'
    )


def active_days(days):
    count = sum(contributions > 0 for _, contributions in days)
    return f"{count} active {'day' if count == 1 else 'days'}"


def daily_band(days, width, top, height, peak, first_day, mobile):
    left, right = 20, width - 57
    bottom = top + height
    start, end = days[0][0], days[-1][0]
    step = (right - left) / ((end - start).days + 1)
    bar_width = min(step * .72, 4)
    ceiling = max(peak, 10)
    scale = height / log1p(ceiling)
    label_size = 19 if mobile else 15
    month_spacing = 64 if mobile else 58
    parts = []

    last_y = bottom + 24
    for count in (0, 10, 100, 500):
        y = bottom - log1p(count) * scale
        if count > ceiling or last_y - y < label_size:
            continue
        parts.append(f'<path d="M{left} {y:.2f} H{right}" stroke="{LINE}"/>')
        parts.append(text(width - 19, f'{y + 5:.2f}', count, label_size, MUTED, anchor='end'))
        last_y = y

    weeks = defaultdict(list)
    last_label = -width
    label_month = start.year * 12 + start.month
    for index, (day, count) in enumerate(days):
        position = left + (day - start).days * step
        x = position + (step - bar_width) / 2
        y = bottom - log1p(count) * scale
        # A day with zero contributions leaves a one-pixel mark on the baseline.
        bar_height = bottom - y if count else 1
        color = ACCENT if count else LINE
        opacity = 1 if not count or count == peak else .78
        week = (day - first_day).days // 7
        weeks[week].append(
            f'<rect data-date="{day.isoformat()}" data-count="{count}" x="{x:.2f}" y="{y:.2f}" '
            f'width="{bar_width:.2f}" height="{bar_height:.2f}" fill="{color}" opacity="{opacity}"/>'
        )
        month = day.year * 12 + day.month
        month_tick = day.day == 1 and month - label_month >= 2
        has_room = position - last_label >= month_spacing and position < right - 34
        if index == 0 or (month_tick and has_room):
            label = day.strftime('%b ’%y' if index == 0 or day.month == 1 else '%b')
            parts.append(text(f'{position:.2f}', bottom + 25, label, label_size, MUTED))
            last_label = position
            label_month = month

    for week, bars in weeks.items():
        delay = min(week * 22, 1188)
        parts.append(f'<g class="calendar-week" style="--delay:{delay}ms">' + '\n'.join(bars) + '</g>')
    return '\n'.join(parts)


def contribution_timeline(days, x, y, width, mobile):
    bands = []
    if days:
        # Keep individual days distinct at mobile width by wrapping once.
        midpoint = (len(days) + 1) // 2
        bands = [days[:midpoint], days[midpoint:]] if mobile and len(days) > 1 else [days]
    plot_height = 70 if mobile else 105
    band_stride = plot_height + 43
    panel_height = 84 + len(bands) * band_stride if bands else 106
    parts = [
        f'<g transform="translate({x} {y})">',
        f'<rect width="{width}" height="{panel_height}" rx="8" fill="{PANEL}" stroke="{LINE}"/>',
        text(20, 33, 'Past year on GitHub', 23 if mobile else 25, INK, 600),
    ]
    if days:
        parts.append(text(width - 19, 33, active_days(days), 19, ACCENT, 600, 'end'))
        parts.append(text(20, 59, 'One bar per day · log scale', 19, MUTED))
        peak = max(count for _, count in days)
        for index, band in enumerate(bands):
            parts.append(daily_band(band, width, 80 + index * band_stride, plot_height, peak, days[0][0], mobile))
    else:
        parts.append(text(20, 70, 'No contribution calendar available', 19, MUTED))
    parts.append('</g>')
    return '\n'.join(parts), panel_height


def hero(marks, activity, mobile=False, animated=True):
    width = 440 if mobile else 900
    x = 24 if mobile else 38
    title_y = 117 if mobile else 162
    parts = [
        wordmark('REACHER', x, 72 if mobile else 110, 320 if mobile else 352, INK, marks),
        text(x, title_y, 'I build SaaS, iOS apps,', 39, INK, 500),
        text(x, title_y + 44, 'and tools.', 39, INK, 500),
        text(x, title_y + 83, 'Open-source fixes for Convex,', 21, MUTED),
        text(x, title_y + 111, 'OOXML, and emf-converter.', 21, MUTED),
    ]
    if not mobile:
        parts.append(workspace(468, 38))
    inset = 22 if mobile else 38
    chart_y = 251 if mobile else 322
    days = sorted((date.fromisoformat(day), count) for day, count in activity['days'])
    chart, chart_height = contribution_timeline(days, inset, chart_y, width - 2 * inset, mobile)
    parts.append(chart)
    styles = HERO_MOTION if animated else ''
    return svg(width, chart_y + chart_height + inset, 'Reacher', hero_description(activity), '\n'.join(parts), styles)


def activity_chart(activity, mobile=False):
    totals = defaultdict(int)
    for iso_day, count in activity['days']:
        day = date.fromisoformat(iso_day)
        totals[day - timedelta(days=day.weekday())] += count
    width, height = (440, 208) if mobile else (900, 222)
    inset = 24 if mobile else 38
    left, right, top, bottom = inset, width - inset, 70, height - 46
    peak = max(totals.values(), default=0)
    parts = [text(left, 40, 'Activity by week', 23, INK, 600), text(right, 40, 'Past year', 19, MUTED, anchor='end')]
    if totals:
        first, last = min(totals), max(totals)
        weeks = (last - first).days // 7 + 1
        step = (right - left) / weeks
        for fraction in (.25, .5, .75, 1):
            y = bottom - (bottom - top) * fraction
            parts.append(f'<path d="M{left} {y} H{right}" stroke="{LINE}" opacity=".65"/>')
        bar_width = max(step - (2 if mobile else 3), 0.5)
        for index in range(weeks):
            week = first + timedelta(weeks=index)
            value = totals.get(week, 0)
            x = left + (index + .5) * step
            if value:
                bar_height = max((bottom - top) * value / peak, 1)
                parts.append(f'<rect x="{x-bar_width/2:.2f}" y="{bottom-bar_height:.2f}" width="{bar_width:.2f}" height="{bar_height:.2f}" rx="1" fill="{ACCENT if value == peak else MUTED}" opacity="{1 if value == peak else .66}"/>')
            if index % (13 if mobile else 9) == 0 and index < weeks - 3:
                parts.append(text(x, bottom + 26, week.strftime('%b'), 21 if mobile else 18, MUTED))
        parts.append(f'<path d="M{left} {bottom+1} H{right}" stroke="{LINE}"/>')
    else:
        parts.append(text(left, 104, 'No activity to display', 19, MUTED))
    return svg(width, height, 'GitHub contribution calendar', 'Each bar adds up the daily counts shown in GitHub for one calendar week.', '\n'.join(parts))


def build_visuals(prs, activity, destination=ROOT / 'assets/brand'):
    if any(pr['repository']['isPrivate'] or pr['repository']['owner']['login'].casefold() == 'primerch' for pr in prs):
        raise ValueError('Artwork accepts only public upstream pull requests')
    validate_activity(activity)
    marks = json.loads((ROOT / 'assets/brand/wordmarks.json').read_text())
    destination.mkdir(parents=True, exist_ok=True)
    for mobile in (False, True):
        suffix = '-mobile' if mobile else ''
        (destination / f'hero{suffix}.svg').write_text(hero(marks, activity, mobile))
        (destination / f'hero-static{suffix}.svg').write_text(hero(marks, activity, mobile, animated=False))
        (destination / f'activity{suffix}.svg').write_text(activity_chart(activity, mobile))


if __name__ == '__main__':
    prs = json.loads((ROOT / 'data/contributions.json').read_text())
    activity = json.loads((ROOT / 'data/activity.json').read_text())
    build_visuals(prs, activity)
    print('Rendered responsive artwork using anonymous contribution counts')
