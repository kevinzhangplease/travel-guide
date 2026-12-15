# travel-guide: instructions for Claude Code

## What this is
A static website (no build step, no backend) that plays a YouTube walking-tour video, shows a spoken
guide script on the right that follows the video's clock, and shows a map above the script with the
current stop and the previous three. Live site: https://travel-guide-ebon.vercel.app/
Every push to `main` on GitHub deploys automatically through Vercel. Check the deployment before saying it is live.

## Who you are working for
Kevin is not a programmer. Explain in plain English with real-world analogies, say what goes in, what
rule is applied and what comes out. Give step-by-step directions for anything he has to do himself.
Be concise, push back where something is a bad idea, and never just agree.

## Hard rules
- Never send Kevin's or his family's personal information (name, email, address, workplace, anything
  identifying) to any website, API, form, header or URL. Git commits use a generic identity
  (`travel-guide` / `noreply@example.com`). If a service needs an identifier, use a generic project label.
- Never spend money or start anything that costs money without his written confirmation in chat.
- Do not retype or hand-copy large files or data. Use scripts or copy commands, then verify
  (counts, hashes). Put judgment work (writing, design) on the AI and mechanical work (sorting,
  counting, coordinates, format checks) on tools.
- Never hyphenate words at line breaks in any document produced.

## Current files
- `index.html`: the whole player (HTML, CSS and JS in one file). Leaflet 1.9.4 is loaded from jsDelivr with integrity hashes. Map tiles: OpenStreetMap standard tiles. Dark mode inverts them with a CSS filter.
- `script.txt`: the live Prague script (old single-file format). Stop header: `# H:MM:SS | English name | local name | area | lat,lng | kind`, where kind is `osm`, `derived` or `approx`. Passages: `H:MM:SS text`. Part titles: `== Part title`.
- `tours/prague/video.txt` and `tours/prague/general.txt`: the SAME content split into the new two-layer format (see below). Not used by the site yet. Round trip was verified: 35 stops, 99 passages, 3 parts, identical to `script.txt`.
- `tools/split_tour.py`: one-off converter that made the split.

## Plan (agreed with Kevin)
One site, many tours. Two layers per video:
1. Video pack (`video.txt`): video id, title, channel, chapter stops with times and verified coordinates, part titles. Made once per video.
2. Scripts (e.g. `general.txt`, later `history.txt`, `architecture.txt`): header (`for`, `title`, `interests`, `tone`), then `# time | name` stop headers and timed passages. The loader joins a script to its video pack by stop time.
Reason: coordinates are found once per video; each new interest only needs new text.
To build:
- Home page listing tours, and loading a tour by URL.
- Prompt builder: from a video pack plus interests, produces a prompt to paste into any AI. Include a word budget per stop (stop length in seconds x about 14.5 characters per second, leaving room), the exact output format, and a reminder that the AI must not invent coordinates.
- Checker for the AI's reply: every stop present, times ascending, passages fit their time slot, no stray formatting.
- Kevin pastes AI output into a file in `tours/<video>/` (drag and drop in GitHub's web page works) and the site updates itself.
Coordinates are NEVER taken from an AI. Find them with OpenStreetMap search (Nominatim) and check distances and speeds between consecutive stops.

## Next tasks, in order
1. Walking line that follows streets. Plan: the page asks the free foot-routing service
   (`https://routing.openstreetmap.de/routed-foot/route/v1/foot/lng,lat;lng,lat?overview=full&geometries=geojson`)
   for each leg, caches the answer in `localStorage`, and falls back to today's straight line if the request fails.
   Send only landmark coordinates. Keep the break where the film cuts (no line from stop 26 Yellow penguins to 27 National Museum, and none across a part boundary).
2. Build the multi-tour structure above.
3. Better voice (see below).

## Voice
Browser voices are poor on Kevin's Edge (only older Microsoft voices, no "Natural" ones, Edge is up to date).
Option being considered: pre-generate audio with the open-source Kokoro model (`pip install kokoro-onnx soundfile`; model files `kokoro-v1.0.int8.onnx` and `voices-v1.0.bin` from the kokoro-onnx GitHub release `model-files-v1.0`), then have the page play the files, keeping browser speech as a fallback. It ran at about 1.8 times real time on two CPU cores. About 40 minutes of speech and about 20 MB of audio per tour.
Kevin heard four samples (George, Emma, Heart, Michael). He said not to worry about the voice for now and has not picked one.

## Known approximations in the Prague data
Prague Castle (stop 17) and Panoramic views (18) are viewpoint guesses; "A short history" (4) and "Horse carriages" (5) sit on Old Town Square; Charles Bridge (11), The Vltava (12) and Národní Street (33) are interpolated points. Treat these as improvable.

## Testing notes
Playwright tests with a mock YouTube player and speech engine existed in an earlier workspace and are not in this repo. Real map tiles and routing can be checked on the live site or locally.
