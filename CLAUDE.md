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
- MAPS ARE PAUSED: Kevin is only working on scripts. Do not look up coordinates, add map pins or do any map work until he says so. New tours have no coordinates and the page hides the map.
- Never send Kevin's or his family's personal information (name, email, address, workplace, anything
  identifying) to any website, API, form, header or URL. Git commits use a generic identity
  (`travel-guide` / `noreply@example.com`). If a service needs an identifier, use a generic project label.
- Never spend money or start anything that costs money without his written confirmation in chat.
- Do not retype or hand-copy large files or data. Use scripts or copy commands, then verify
  (counts, hashes). Put judgment work (writing, design) on the AI and mechanical work (sorting,
  counting, coordinates, format checks) on tools.
- Never hyphenate words at line breaks in any document produced.

## Current files
- `index.html`: the home page. Reads `tours/index.txt` (one `folder/script` per line, e.g. `prague/general`), reads each video pack and script header, and lists the tours with links to `tour.html?tour=prague/general`.
- `tour.html`: the player (HTML, CSS and JS in one file). Reads `?tour=folder/script`, loads `tours/folder/video.txt` and `tours/folder/script.txt`, and joins the words to the stops by stop time. Nothing about Prague is left in its code. Leaflet 1.9.4 is loaded from jsDelivr with integrity hashes. Map tiles: OpenStreetMap standard tiles (dark mode inverts them with a CSS filter). Walking lines come from the free foot routing service (see below).
- `tours/index.txt`: the list of tours the home page shows. Add a line when a new script is added (no automatic scan yet).
- `tours/prague/video.txt`: the video pack. Header keys: `video`, `title`, `channel`, `end` (total video length, H:MM:SS; gives the last stop a real end time, else the page assumes 150 s), `filmed`, `city` (stops whose area equals the city show the country instead), `country`, `district`, `lang`, `farewell`, `headline`, `blurb`, and any number of `say: "written" > "spoken"` lines (pronunciation for the computer voice, earlier lines win). Then `== Part title` and stop lines `# H:MM:SS | English name | local name | area | lat,lng | kind` where kind is `osm`, `derived` or `approx`.
- `tours/prague/general.txt`: a script. Header: `for`, `title`, `interests`, `tone`. Then `# H:MM:SS | English name` stop headers (the time must equal a stop time in the video pack) and passages `H:MM:SS text`.
- `tours/acropolis/video.txt`: video pack for https://www.youtube.com/watch?v=WHl2fyeoRKo (7 stops, `end: 0:47:05`). Coordinates from OpenStreetMap search. Stop 2 (History of Athens, 1:56) is the midpoint between the Theatre and the Odeon (`derived`); stop 6 (Panoramic views, 24:53) is a guess 80 m east of the Parthenon (`approx`). The last chapter runs 22 minutes, so more chapter marks inside it would improve it. The pack carries 25 `say:` lines (Greek names).
- `tours/acropolis/general.txt`: the script, written by Gemini from the prompt, checked and tidied with `tools/check_script.py` (67 passages, 7 stops, 0 problems). It is listed in `tours/index.txt`. Known: Gemini wrote only about 60 percent of the requested length (3,883 of about 5,776 words, 28 of 47 minutes of speech), so stops 2 to 7 are short of their budget. One edit by hand: "twenty eight columns" became "many of its columns" because no source gives that number. A follow up message for Gemini (stops to expand, with exact word numbers) is made with `--followup`.
- `tours/rome/`: a quick test tour for video `uOJkVLwnCNI` (Rome, Prowalk Tours, `end: 3:50:43`) with two scripts, `general.txt` (58 passages, 0:00 to 28:30) and `planner.txt` (city planner interests, 65 passages, 0:00 to 32:00). Kevin pasted both (Gemini style: `00:MM:SS` line, then the text on the next line, one passage every 30 s); they were pulled out of the chat log and converted by script, then checked word for word against the paste. The video has no chapters, so the stops (15 and 18) are my inference from each script's content. The two scripts disagree about where the walker is in the video (Trevi Fountain at 28:30 in one, 32:00 in the other), so at most one can line up with the footage: not verified (YouTube is blocked here). Hence `stops: own` (see below): each script carries its own stop list and the pack has none. There are NO coordinates, so the page hides the map. `interests` and `tone` are my assumptions. Known: many passages need 31 to 36 s of speech in a 30 s slot (planner is wordier); the page speeds the voice up by up to 30 percent and otherwise lets the next passage wait, so both were left as pasted. Long dashes in the text are harmless for speech. Facts are not checked. `tools/check_script.py` only knows the plain `# time | name` header and pack stops, so check own-stops scripts on a stripped copy (headers cut to time and name, `==` lines removed) with a temporary pack made from those headers.
- Script chooser: when `tours/index.txt` lists more than one script for the same folder, `tour.html` shows a "Script: ..." dropdown at the top of the right hand column (`#scripts`, filled by `scriptChooser()`). The label is the optional script header key `label:` (else `title:`). Choosing one reloads the page with that script and stores the current video time as that tour's resume position, so the cover offers "Carry on from ...".
- `stops: own` (script header key): the stop list is read from the script itself (`# H:MM:SS | name | local name | area | lat,lng | kind` and `== Part` lines, same fields as the pack) instead of the video pack. Use it when two scripts for one video place the walker differently. The home page only prints "N stops" when the pack lists stops.
- `tours/acropolis/focus-general.txt`: per stop notes for the prompt builder (not used by the website).
- `tools/prompt-screenshots.txt`: a fixed prompt (fill the four `ENTER HERE` lines at the top: video link, chapters or "none", viewer interest plus who is watching, tone; Kevin's own persona and instruction lines sit at the top. Kevin uses the Gemini app. His choices: guide says "we", Canadian spelling and metric, legends welcome if told as legends, an even mix of on screen and background, a 15 to 30 s welcome, 20 minute pieces) for the screenshot flow. The screenshots (one every 10 s) are only for Gemini's own timeline: the script does NOT have one piece per screenshot. It asks for three code blocks per 30 minute piece: a scene log (for review, not read by the site), the script in `stops: own` format, and `say:` lines. Timing is free: passage times can be any second, a subject that holds the screen (a church for 3 min) gets a few flowing paragraphs of up to 250 words, streets are talked about too (no "leave it quiet" rule, Kevin's call: quiet only where natural), `still` scenes get one deeper story. Hard rules: words <= 2.3 x seconds until the next passage - 2, max 250 words a passage, no more than 2 min of silence. Chapters are optional: if given, every chapter start becomes a stop at exactly that time. No coordinates, so no map until stop names are geocoded by hand. `tools/check_script.py` does not yet understand this format (it wants pack stops and a per stop word budget).
- `tours/lauterbrunnen/video.txt`: video pack for `Bq4rmeIvJbs` (Lauterbrunnen, The Traveler). Header only: no stops (the script will bring its own, `stops: own`), no coordinates (maps paused), and no `end:` yet, because the IFrame API length trick returned 0 for this video (it still works for the Rome video). Not in `tours/index.txt` until a script exists.
- `try.html` ("Try a script", linked from the home page): Kevin pastes Gemini's whole reply (chatter included, piece after piece). It sorts every line into header / scene / say / part / stop / passage, repairs the known slips (`00:MM:SS` hours, text on the line under its time, broken paragraphs, bold marks, code fences, the old three block layout), lists the lines it ignored, checks timing with the page's own speech model (error when a passage would still fall behind with the voice 30 percent faster, warning when it only speeds up, note for quiet over 2 min, warning over 250 words, stops under 60 s, times not going up), and builds the tidied file. "Play it with the video" stores `{pack, script}` in localStorage `prague-preview` and opens `tour.html?preview`. The video is recognised from the `video:` line or the link box against `tours/videos.txt` (city, language and say lines come from that pack); otherwise a minimal pack is made. It also shows publishing steps (Download, GitHub upload, add a line to `tours/index.txt`). The pasted text is kept in localStorage `prague-try-raw`. The page shows no personal details (no GitHub user name).
- `tours/videos.txt`: every video folder, one per line (try.html uses it to recognise a video). Add a line for each new video pack.
- Preview mode in `tour.html`: `?preview` loads the pack and script from localStorage instead of files, hides the script chooser, and points the cover link back to try.html. Also new: `say:` lines are read from anywhere in a script (longest first, before the pack's), `scene:` lines are skipped, and when a pack has no `end:` the length comes from the YouTube player (`getDuration`) on load.
- Logo and icon: every page's favicon is a white walking figure on the red square; `tour.html` has a "Walking tours" logo at the top left (`a.home`) back to the home page; the home page and try.html plates carry the same figure.
- Prompt output (one block per piece): header lines (now seven, with `video:`), then `scene:` lines, then stops and passages, then `say:` lines. Pieces are pasted underneath each other in one file.
- `tools/make_prompt.py`: builds the prompt to paste into an AI (Gemini) from a video pack. It works out each stop's time slot and word budget (voice speed 2.3 words a second, aim at 90 percent of the slot minus a 5 s margin, never above 97 percent). Run `python3 tools/make_prompt.py tours/acropolis/video.txt --for acropolis --title "..." --focus tours/acropolis/focus-general.txt > prompt.txt`. Needs `end:` in the pack.
- `tools/check_script.py`: checks an AI's reply against a video pack with the page's own speaking speed (14.5 characters a second plus 0.35 s a sentence): header lines, every stop present with the exact name, passage format, times ascending, each passage fits before the next one, word budget per stop, stray formatting. `--clean-out` strips code fences and moves `say:` lines to `--say-out` (paste those into the video pack), `--retime` respaces the passages of a stop where one overruns (words untouched), `--followup` writes the message to send back to the AI. Run it from the repo root as `python3 tools/check_script.py tours/<video>/video.txt reply.txt`. Calibrated on Prague: 0 errors (Prague talks only about 17 percent of the time, so its word budget warnings are expected).
- `tools/split_tour.py`: one-off converter that made the split from the old single file (now removed).
- The saved resume position is per tour (`prague-pos-<folder>/<script>` in localStorage); voice and speed settings are shared by all tours.

## Walking lines (done)
For each leg the page asks `https://routing.openstreetmap.de/routed-foot/route/v1/foot/` for the street path, keeps the answer in localStorage (`prague-routes1`, keyed by the two coordinates), fetches the next leg ahead of time, and falls back to a straight line if the request fails or the answer is absurd. Only landmark coordinates are sent. No line across a part boundary (film cut). Legs of 120 m or less whose route is more than twice as long stay straight, because the router walks round the edge of open squares (`SHORT_HOP` and `DETOUR` in `tour.html`).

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
1. Done: walking line that follows streets.
2. Multi-tour structure: done. Loader, home page, tour list, `end:` key, prompt builder (`tools/make_prompt.py`) and checker (`tools/check_script.py`) all work as command line tools that Claude runs. Possible later: a browser page `make.html` so Kevin can do both himself. Workflow for a new video: video pack (coordinates from OpenStreetMap only, length via the IFrame API trick below), `focus-<script>.txt`, make the prompt, Kevin gets the script from Gemini, check it, send back a follow up for stops outside budget, tidy with `--clean-out --retime`, move `say:` lines, add to `tours/index.txt`, test, push.
3. Better voice (see below).

## Voice
Browser voices are poor on Kevin's Edge (only older Microsoft voices, no "Natural" ones, Edge is up to date).
Option being considered: pre-generate audio with the open-source Kokoro model (`pip install kokoro-onnx soundfile`; model files `kokoro-v1.0.int8.onnx` and `voices-v1.0.bin` from the kokoro-onnx GitHub release `model-files-v1.0`), then have the page play the files, keeping browser speech as a fallback. It ran at about 1.8 times real time on two CPU cores. About 40 minutes of speech and about 20 MB of audio per tour.
Kevin heard four samples (George, Emma, Heart, Michael). He said not to worry about the voice for now and has not picked one.

## Known approximations in the Prague data
Prague Castle (stop 17) and Panoramic views (18) are viewpoint guesses; "A short history" (4) and "Horse carriages" (5) sit on Old Town Square; Charles Bridge (11), The Vltava (12) and Národní Street (33) are interpolated points. Treat these as improvable.

## Finding a video's length
YouTube blocks this cloud machine for its watch page (error 429) and for a bare embed (error 153). What works: a tiny local page that embeds the video with the YouTube IFrame API, loaded in the pre-installed Chromium, then `player.getDuration()` in `onReady` (a later play error 150 is this machine, not the video; the Prague video gives the same). Prague measured 13768 s (3:49:28); its pack has no `end:` yet, so its last stop and the short tour note use the 150 s guess.

## Testing notes
Playwright tests with a mock YouTube player and speech engine existed in an earlier workspace and are not in this repo. Real map tiles and routing can be checked on the live site or locally.
