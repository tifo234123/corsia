# Corsia mock-up

A clickable, single-file mock-up of the Corsia clinical workspace. All patients, staff and results are invented sample data.

The visual direction is heavy frosted glass in two appearances. **Dark** uses smoky graphite panes with light ink. **Light** uses milky white panes with dark ink. In both, a large rounded window floats over an original landscape backdrop drawn in inline SVG: a night aurora over hills for dark and a morning valley for light. Pop-up menus, tooltips, toasts and dialogs keep the refracting "liquid glass" lens (the `#lens` SVG filter) in both appearances.

## Files

| Path | What it is |
| --- | --- |
| `base.html` | The app: tokens, layout, views, chart engine. Edit this. |
| `parts/{hub,run,reader}.{css,js}` | AI-agent modules: agents hub, agent-at-work run viewer, results reader. |
| `build.py` | Inserts the modules into the `/* @@AGENT_CSS@@ */` and `/* @@AGENT_JS@@ */` slots of `base.html`. |
| `index.html` | Built output. Commit it after every change. |
| `shots/` | Reference screenshots (see the list below). |

## Build

```sh
cd apps/mockup
python build.py index.html            # all modules
python build.py index.html hub run    # a subset
```

Open `index.html` directly in a browser. No server is needed.

## Appearance (theme)

- **In the app:** click the account button at the bottom of the sidebar, then choose **Appearance → Match system / Light / Dark**. The change applies immediately, without a reload, and charts redraw with the colours tuned for that appearance.
- **Saved:** the choice is stored in `localStorage` under `corsia-theme` (`light` or `dark`). Choosing Match system removes the key.
- **Default:** Match system, which follows `prefers-color-scheme` and keeps following it while the page is open.
- **URL:** `?theme=light`, `?theme=dark` or `?theme=system` overrides the saved choice for that page load only and is not saved. Use it for screenshots.
- **How it works:** a small script in `<head>` sets `<html data-theme="light|dark" data-theme-pref="system|light|dark">` before first paint, so the page never flashes the wrong appearance. All colours come from tokens in `[data-skin="glass"]` (dark), `[data-skin="glass"][data-theme="light"]` (light) and the matching `:not([data-skin-preview])` blocks, which hold the translucent live veils.

### Token groups

| Group | Tokens |
| --- | --- |
| Surfaces | `--pane-side`, `--pane-main`, `--pane-blur`, `--card`, `--raised`, `--control`, `--inset`, `--menu`, `--fill`, `--fill-2`, `--fill-3`, `--well` |
| Glass detail | `--sheen` (top highlight gradient), `--spec` (specular top edge), `--rim` (window hairline), `--hairline`, `--sel` and `--sel-shadow` (selected capsules), `--shadow-card`, `--shadow-ctl`, `--shadow-float`, `--shadow-win` |
| Ink | `--ink`, `--ink-2`, `--ink-3`, `--accent-ink`, `--bad-ink`, `--warn-ink`, `--ok-ink`, `--teal-ink`, `--violet-ink`, `--on-accent`, `--on-bad` |
| Charts | `--s1`, `--s2`, `--s3`, `--s5`, `--s7` (series), `--grid`, `--axis`, `--xh` (crosshair), `--dot-ring`, `--ring-track` |
| Pop-ups | `--pop-bg`, `--pop-sheen`, `--pop-shadow`, `--mi-hover`, `--sep`, `--scrim` |
| Fallbacks | `--solid-app`, `--solid-side`, `--solid-card`, `--solid-composer`, `--solid-bubble`, `--solid-menu`, `--solid-line` |

Text tokens are tuned for at least 4.5:1 against the palest light pane and the brightest dark pane over the backdrop. Chart series are tuned per appearance and stay at least 3:1 as graphics.

### Fallbacks

- `prefers-reduced-transparency: reduce` and `forced-colors: active` swap every pane, card, composer and pop-up to the solid tokens of the current appearance and hide the backdrop.
- **Reduce transparency** in the account menu, or `?solid=1`, does the same for testing.
- `html[data-native-glass]` (set by the desktop shell when the OS supplies the window material) drops the drawn backdrop and the pane blur so the native material shows through.

## URL parameters

The view comes from the URL hash: `#summary`, `#patient`, `#ward`, `#labs`, `#chat`, `#analytics`, `#apps`, `#agents`, `#run`, `#reader`.

| Parameter | Effect |
| --- | --- |
| `theme=light\|dark\|system` | Appearance for this load (not saved). |
| `role=doctor\|nurse\|pharmacist\|director` | Preview as a role. Combine with `view=<id>` to open a view for that role. |
| `view=<id>` | Opens a view. Only read together with `role=`; otherwise use the hash. |
| `tab=overview\|vitals\|labs\|meds` | Opens the patient chart on a tab. |
| `thread=<id>` | Opens Messages on a thread, for example `thread=bed7`. |
| `cmd=bar` / `cmd=p0`…`p3` | Opens the command bar, or one of its four plans (0-based). |
| `ask=<text>` | Sends a question to the patient Copilot. |
| `chatmsg=<text>` | Sends a chat message. |
| `click=<css selector>` | Clicks an element after load, for example `click=%23me` opens the account menu. |
| `hover=<chart id>` | Focuses a chart to show its tooltip. |
| `ground=mist\|stripes\|text` | Replaces the backdrop with a test ground for checking legibility. |
| `solid=1` | Reduce transparency. |
| `ai=off` | Shows the "AI unavailable" state. Rules-based alerts (NEWS2) stay on. |
| `how=1` | Opens the "How decisions work" panel. |
| `runstep=<n>` | Agent at work: jump to step *n* (16 is the approval gate). |
| `rdsel=<n>`, `rdhow=1`, `rdf=all\|you\|read` | Results reader: selected document, open "How it reads", queue filter. |

## Screenshots

Taken with headless Edge through the DevTools protocol at an exact viewport: 1440 × 900 at 1× for desktop and 390 × 844 at 2× for phone. Every view below exists in `light-*.png` and `dark-*.png`.

| File | URL |
| --- | --- |
| `shots/{light,dark}-summary.png` | `index.html?theme=…#summary` |
| `shots/{light,dark}-patient.png` | `#patient` |
| `shots/{light,dark}-vitals.png` | `?tab=vitals` |
| `shots/{light,dark}-ward.png` | `#ward` |
| `shots/{light,dark}-results.png` | `#labs` |
| `shots/{light,dark}-messages.png` | `#chat` |
| `shots/{light,dark}-analytics.png` | `#analytics` |
| `shots/{light,dark}-connected-apps.png` | `#apps` |
| `shots/{light,dark}-agents.png` | `#agents` |
| `shots/{light,dark}-agent-at-work.png` | `?runstep=16#run` |
| `shots/{light,dark}-results-reader.png` | `#reader` |
| `shots/{light,dark}-command-bar.png` | `?cmd=bar` |
| `shots/{light,dark}-dialog-orders.png` | `?click=%5Bdata-dialog%3Dorders%5D#patient` |
| `shots/{light,dark}-account-menu.png` | `?click=%23me` (shows the Appearance setting) |
| `shots/{light,dark}-phone.png` | `#patient` at 390 × 844 |

A quick shot without DevTools:

```sh
msedge --headless=new --disable-gpu --allow-file-access-from-files --virtual-time-budget=4000 \
  --window-size=1440,900 --screenshot=out.png "file:///…/apps/mockup/index.html?theme=light#summary"
```

Headless Edge will not make a viewport narrower than about 492 px. For phone widths, emulate the device metrics through the DevTools protocol (`Emulation.setDeviceMetricsOverride`).

## Assets

The backdrops, icons and glass treatment are original drawings in CSS and SVG. No platform wallpapers, icon sets or system fonts are bundled. The UI font is Geist, loaded from Google Fonts, with system fallbacks.
