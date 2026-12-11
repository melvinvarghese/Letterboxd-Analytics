# Letterboxd Analytics visual system

## Reference-led direction

The interface combines three relevant UI/UX Pro Max product patterns:

- **Analytics Dashboard:** data-dense dashboard structure, drill-down exploration and neutral supporting surfaces.
- **Video Streaming / OTT:** dark media environment, poster-led content discovery and brand-accented artwork.
- **Theater / Cinema:** cinematic atmosphere and dramatic imagery, adapted for a personal archive rather than a ticket-booking interface.

The selected direction is **Dark Cinema + Data-Dense Dashboard + Editorial Film Library**. The editorial hierarchy is used for storytelling; the analytics views retain the clarity and scan speed of a data dashboard. Heavy glass effects, parallax, auto-rotating carousels and decorative chart effects are intentionally excluded.

Taste-Skill principles applied: one consistent visual system, neutral-first surfaces, a single brand accent, deliberate spacing, strong text contrast, useful hover/focus feedback, restrained motion and reduced-motion support. Film posters are content, so their titles and metadata remain available as live text.

## Tokens

| Token | Value | Use |
|---|---|---|
| Background | `#0A0D0B` | Main canvas |
| Raised background | `#101411` | Toolbar and controls |
| Surface | `#141A16` | Panels |
| Elevated surface | `#1A211C` | Nested controls |
| Text | `#F1F5F1` | Primary text |
| Muted | `#A0AAA2` | Supporting text |
| Dim | `#6F7B72` | Secondary metadata |
| Accent | `#00E054` | Letterboxd-inspired green for active states and chart emphasis |
| Border | `#28332B` | Structure and separation |

The green is used sparingly; poster artwork provides most of the page's colour. It is an accent reference, not a claim of official Letterboxd branding or endorsement.

## Typography and density

- Inter/system sans-serif for the interface and editorial headings.
- System monospace for compact numeric metadata where appropriate.
- Tabular numerals for statistics.
- Responsive type scale and generous heading hierarchy; small metadata is never the only way to communicate meaning.
- A 4px-based spacing rhythm with larger section spacing to preserve the magazine feel.

## Interaction and accessibility

- No auto-playing carousel or motion-dependent information.
- Poster zoom and subtle card response on hover; visible keyboard focus.
- Search and filters work with keyboard-operable native controls.
- Charts expose text alternatives and labelled SVGs.
- Reduced-motion preference disables non-essential movement.
- Missing posters, empty history and failed data loading have explicit fallback states.
