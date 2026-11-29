---
name: Reacher GitHub profile
description: A public portfolio for SaaS, iOS apps, tools, and open-source work.
colors:
  midnight: "#0b1421"
  night-panel: "#101f2e"
  ice: "#edf4fc"
  slate: "#a4b6cb"
  mint: "#79ffe1"
  night-line: "#304657"
  paper: "#f2f7fa"
  day-panel: "#e6eff4"
  ink: "#102238"
  steel: "#435b71"
  forest: "#086b57"
  day-line: "#b9cbd7"
typography:
  wordmark:
    fontFamily: Space Grotesk
    fontWeight: 700
  statement:
    fontFamily: "-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
    fontSize: 39px
    fontWeight: 500
  description:
    fontFamily: "-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
    fontSize: 21px
    fontWeight: 400
rounded:
  panel: 12px
spacing:
  wide-inset: 38px
  narrow-inset: 24px
components:
  brand-panel:
    backgroundColor: "{colors.midnight}"
    textColor: "{colors.ice}"
    rounded: "{rounded.panel}"
  brand-panel-light:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.panel}"
---

# Design System: Reacher GitHub profile

## Overview

**Creative North Star — Products across platforms**

The profile introduces Reacher as a builder of SaaS, iOS apps, and other tools. The hero brings a browser window, a phone, and a terminal into one illustration. Project pages and upstream records are native links visitors can open directly.

Public copy is English. Product descriptions use approved public information, and metrics state their time window and privacy scope. Native headings and a short list keep the projects and upstream work readable on a phone.

## Colors

Mint and forest draw signals in the hero illustration and mark the busiest week in the contribution chart. Ice and ink carry primary text. Slate and steel carry supporting text. The Stats Extended cards retain their own matched light and dark palettes.

## Typography

The REACHER wordmark uses outlined Space Grotesk. Its license is in `assets/brand/OFL.txt`. The illustration uses a system sans for prose and a monospace face for the terminal command. Native Markdown exposes project names, links, and key totals as text.

## Layout

The desktop hero places the introduction beside the illustration on a 900 × 332 canvas. Phones and tablets where GitHub's sidebar narrows the README use a 440 × 512 canvas with the illustration below the introduction. The contribution chart has the same wide and narrow widths.

The custom artwork uses width-only `picture` sources and switches its palette inside the SVG. Stats Extended cards use theme-only sources. Artwork URLs include content hashes so the pictures and text refresh together.

## Elevation & Depth

Flat surfaces and quiet borders define the illustration. A line on the phone brightens once when motion is enabled. Reduced-motion mode shows the line at full contrast.

## Shapes

Each surface has recognizable geometry. The browser uses a wide frame with a tab bar. The phone uses a tall rounded frame. The foreground terminal uses a short command line.

## Components

The hero uses schematic windows. Contribution bars group GitHub's visible daily calendar into Monday-start weeks. The first and last weeks can be partial.

The overview shows the latest accepted changes and links to the full ledger. Co-authored commits have their own links and do not enter GitHub's merged PR total. The Stats Extended charts and counting method open in a native disclosure.

## Do's and Don'ts

### Do

- Do keep product descriptions faithful to the approved summaries.
- Do pair anonymous private counts with explicit privacy and time-window labels.
- Do keep merged PRs in the full history after they leave the homepage's latest entries.
- Do verify the actual GitHub page at desktop and narrow widths after changing picture markup.

### Don't

- Don't publish private repository identifiers, commit messages, paths, or code.
- Don't present contribution events as authored lines of code or language bytes as proficiency.
- Don't add fabricated ranks or achievements.
- Don't replace the last valid published charts with an error response.
