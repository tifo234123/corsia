# Corsia web app

Corsia is a workspace for hospital staff: doctors, nurses, pharmacists and managers. This folder holds the web app. It is a single HTML file with no build tools and no dependencies.

**Not for clinical use.** This version contains no patient data and connects to no hospital system. Its chat sends your questions to an AI provider you choose and shows the answer. It can't see any patient, and every answer is marked as AI-generated and unchecked. The AI suggests; people decide.

What works today:

- **Chat** and **Ask Corsia** (Ctrl K / ⌘K) talk to the AI provider you set up in Settings.
- **Settings**: AI provider (any of the providers below) and a data source address, both stored in this browser only.
- Every other view (Summary, Patients, Ward board, Results, Analytics, Connected apps, AI agents, Agent at work, Results reader) shows an empty state that says what will appear there and how it gets filled. Nothing in them is invented.
- Appearance (Match system / Light / Dark), Reduce transparency, and a role picker (Doctor, Nurse, Pharmacist, Director) that changes the navigation only. The role is remembered under `corsia-role`.

## Open it

Either open `index.html` directly in a browser, or serve the folder:

```sh
cd apps/web
python -m http.server 8000      # then open http://localhost:8000
```

## Set up the AI provider

1. Open **Settings…** from the account button at the bottom of the sidebar, or press **Open Settings** in the chat.
2. Pick a **Provider**. It fills in the base URL.
3. Paste your **API key**. Ollama and LM Studio need none.
4. Press **Check & load models**. Corsia calls `GET {base}/models` and fills the Model list, or says in plain words what went wrong.
5. Pick a **Model** and press **Save**.

| Provider | Base URL | Where to get a key |
| --- | --- | --- |
| OpenAI | `https://api.openai.com/v1` | platform.openai.com/api-keys |
| Anthropic | `https://api.anthropic.com/v1` | console.anthropic.com/settings/keys |
| Google Gemini | `https://generativelanguage.googleapis.com/v1beta/openai` | aistudio.google.com/apikey |
| Mistral | `https://api.mistral.ai/v1` | console.mistral.ai/api-keys |
| Groq | `https://api.groq.com/openai/v1` | console.groq.com/keys |
| OpenRouter | `https://openrouter.ai/api/v1` | openrouter.ai/keys |
| xAI | `https://api.x.ai/v1` | console.x.ai |
| DeepSeek | `https://api.deepseek.com/v1` | platform.deepseek.com/api_keys |
| NVIDIA NIM | `https://integrate.api.nvidia.com/v1` | build.nvidia.com |
| Ollama (this computer) | `http://localhost:11434/v1` | No key. Start it with `OLLAMA_ORIGINS=*` so the browser may connect. |
| LM Studio | `http://localhost:1234/v1` | No key. Start the local server and turn on CORS. |
| Custom | any OpenAI-compatible server, for example vLLM serving MedGemma | Only if your server asks for one. |

How requests are sent:

- **OpenAI-compatible providers** (all except Anthropic): `POST {base}/chat/completions` with `Authorization: Bearer <key>`. The header is left out when there is no key.
- **Anthropic** uses its native API: `POST {base}/messages` with the headers `x-api-key`, `anthropic-version: 2023-06-01`, `anthropic-dangerous-direct-browser-access: true` and `content-type: application/json`, and a body of `{model, max_tokens: 1024, system, messages}`. The model defaults to `claude-sonnet-5-5`. For every other provider, pick the model after **Check**.
- Replies stream in when the provider streams. **Stop** cancels the request.
- The base URL is under **Advanced**, and always shown for Custom.

### Your key and your questions

- Settings are stored in `localStorage` on this device only: `corsia-ai` holds `{provider, base, key, model}` and `corsia-data` holds `{fhir}`. **Remove key** deletes `corsia-ai`.
- The key is sent only in a request header, only to the base URL you saved. It is never logged and never put in a URL.
- The conversation is kept in memory only. **New chat** or reloading the page clears it.
- What you type goes to the provider you picked, under that provider's terms. Don't type patient-identifiable information.
- The browser talks to the provider directly, so the provider must allow browser requests (CORS). Most hosted providers above do. Local servers need it switched on, as noted in the table.

### What the AI is told

The system prompt (in `parts/ai.js`) says that Corsia is an assistant for hospital staff, that no patient record is connected so it cannot see any patient's data and must not invent any, that it gives general information and says when it is unsure, and that clinical decisions belong to qualified staff. Replies are rendered as escaped text with minimal formatting (paragraphs, **bold**, lists, inline code). No HTML from the model is ever inserted into the page.

## Data source

**Settings → Data source** takes one field, the FHIR server base URL, and stores it in `corsia-data`. Reading from FHIR arrives in a later version; nothing is loaded yet, and the app never pretends otherwise.

## Files

| Path | What it is |
| --- | --- |
| `base.html` | The app: tokens, glass styling, layout, views, chart engine, dialogs, chat and Settings. Edit this. |
| `parts/ai.js` | AI provider core with no DOM: provider presets, request building, response and stream parsing, plain-language errors, safe text rendering. |
| `parts/hub.{css,js}` | The AI agents view. |
| `build.py` | Inserts the parts into the `/* @@AGENT_CSS@@ */` and `/* @@AGENT_JS@@ */` slots of `base.html`. |
| `index.html` | Built output. Commit it after every change. |
| `tests/ai.test.js` | Tests for `parts/ai.js`, including requests against a local mock provider. |

## Build and test

```sh
cd apps/web
python build.py index.html            # all parts
python build.py index.html ai hub     # the same, named
node --test tests/ai.test.js          # Node 18 or later, no install needed
```

## URL parameters

The view comes from the URL hash: `#summary`, `#patient`, `#ward`, `#labs`, `#chat`, `#analytics`, `#apps`, `#agents`, `#run`, `#reader`.

| Parameter | Effect |
| --- | --- |
| `theme=light\|dark\|system` | Appearance for this load (not saved). |
| `solid=1` | Reduce transparency for this load. |

## Appearance (theme)

The look is heavy frosted glass in two appearances. **Dark** uses smoky graphite panes with light ink. **Light** uses milky white panes with dark ink. In both, a large rounded window floats over an original landscape backdrop drawn in inline SVG. Pop-up menus, tooltips, toasts and dialogs keep the refracting "liquid glass" lens (the `#lens` SVG filter).

- **In the app:** account button → **Appearance → Match system / Light / Dark**. The change applies immediately, and charts redraw with the colours tuned for that appearance.
- **Saved:** in `localStorage` under `corsia-theme` (`light` or `dark`). Match system removes the key.
- **Default:** Match system, which follows `prefers-color-scheme` live.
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
- **Test the glass over** in the account menu swaps the backdrop for bright stripes or printed text, to check legibility.
- `html[data-native-glass]` (set by the desktop shell when the OS supplies the window material) drops the drawn backdrop and the pane blur so the native material shows through.

## Chart engine

`base.html` keeps a small SVG chart engine (line, range, bars, grouped and stacked bars) with keyboard reading, a crosshair and tooltips. A view registers a spec in `C` and renders `chartDiv(id)`; the router mounts it. No view draws a chart yet, because Corsia shows no numbers until a data source supplies real ones.

## Assets

The backdrops, icons and glass treatment are original drawings in CSS and SVG. No platform wallpapers, icon sets or system fonts are bundled. The UI font is Geist, loaded from Google Fonts, with system fallbacks.
