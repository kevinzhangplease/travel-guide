#!/usr/bin/env python3
"""Builds the prompt to paste into an AI (for example Gemini) that writes the guide script for one video pack.

The numbers (time slots, word targets) are worked out here from the video pack, so nobody has to do arithmetic.
Usage:
  python3 tools/make_prompt.py tours/acropolis/video.txt --for acropolis --title "Athens and the Acropolis, the general tour" \
      [--interests "..."] [--tone "..."] [--focus tours/acropolis/focus-general.txt] > prompt.txt
The focus file is optional: one line per stop, "H:MM:SS | what to cover at this stop".
The page's computer voice speaks about 14.5 characters a second; at about 6 characters a word and a short pause
between sentences that is about 2.3 words a second, which is the number used below.
"""
import argparse, math, re, sys

WPS = 2.3          # words the voice speaks per second, pauses included
LEAD, TAIL = 2, 3  # seconds before the first passage of a stop, and kept free at its end
AIM = 0.90         # aim to fill this share of the usable time, so a slower voice does not run into the next stop

def secs(t): return sum(int(x) * m for x, m in zip(t.split(':'), (3600, 60, 1)))
def clock(s): return f'{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}'

def budget(dur):
    """Word budget for a stop that lasts dur seconds: (target, lowest acceptable, highest acceptable, hard maximum)."""
    usable = dur - LEAD - TAIL
    cap = math.floor(usable * WPS * 0.97)
    target = round(usable * AIM * WPS)
    return target, round(target * 0.93), min(round(target * 1.07), cap), cap

def read_pack(path):
    meta, stops = {}, []
    for line in open(path, encoding='utf-8').read().splitlines():
        if line.startswith('# '):
            f = [x.strip() for x in line[2:].split(' | ')]
            stops.append({'t': secs(f[0]), 'time': f[0], 'name': f[1]})
        elif not stops and not line.startswith('== '):
            m = re.match(r'^(\w+):\s*(.*)$', line)
            if m and m[1] != 'say': meta[m[1]] = m[2].strip()
    return meta, stops

def read_focus(path):
    out = {}
    if path:
        for line in open(path, encoding='utf-8').read().splitlines():
            if ' | ' in line and not line.startswith(';'):
                t, text = line.split(' | ', 1)
                out[secs(t.strip())] = text.strip()
    return out

TEMPLATE = """You are writing the spoken script for an audio guide that plays over a walking video. Read this whole message before you start.

THE VIDEO
"@TITLE@" by @CHANNEL@. Link: https://www.youtube.com/watch?v=@VIDEO@
It is a continuous first person walking video with no commentary of its own. The viewer watches it while a computer voice reads your script aloud, and the written script scrolls beside it. If you are able to watch the video at that link, do, and use what you see to decide what to point out. If you cannot, work only from what is reliably true about each place, and do not describe specific things on screen ("on your left", "the man in the red shirt") because you cannot know them.

THE LISTENER AND THE VOICE
Listener: @INTERESTS@.
Tone: @TONE@.
Write in British English with plain words and mostly short sentences, so it sounds natural when read aloud. Speak directly to one person who is walking with you ("you"). Be accurate: do not invent facts, dates, names or quotes. If you are not sure of something, leave it out or soften it ("about", "traditionally", "according to legend"). Avoid anything that goes out of date: ticket prices, opening hours, crowds, the current state of restoration work. Never say "in this video" or "welcome to the video". Talk as if you are standing there.

THE STOPS
The video is divided into @COUNT@ stops. Times are exact. The video is @LENGTH@ long. The "focus" lines say what is worth covering about the place. They are not a description of what the camera shows.

@STOPS@

Total: about @TOTALWORDS@ words, about @TOTALMIN@ minutes of speech.

HOW MUCH TO WRITE (the most important rule)
The guide should talk for nearly the whole of every stop, so the amount of text for each stop has to match the length of that stop. The computer voice speaks about @WPS@ words per second, pauses included. For every stop I have given a target number of words, an acceptable range and a hard maximum. Stay inside the range. Go over the maximum never: speech that runs past the start of the next stop falls behind the video. Writing too little is a smaller problem than writing too much. Before you give your final answer, count the words of every stop and fix any that are outside the range.

HOW TO TIME EACH PASSAGE
Split each stop into passages. A passage is one paragraph of 3 to 6 sentences, roughly 35 to 100 words (15 to 45 seconds of speech).
- The first passage of a stop starts @LEAD@ seconds after the stop's start time.
- Each following passage starts when the previous one would have finished being spoken, plus a short pause: next start = previous start + (words in previous passage divided by @WPS@) seconds + pause. Spread any spare time as pauses between passages, so that the last passage of a stop ends about @TAIL@ seconds before the next stop starts.
- Write times as H:MM:SS with a one digit hour and two digit minutes and seconds (0:07:42, 0:12:05). Round to whole seconds. Times must increase all the way through.
- Do the arithmetic carefully. A program will check your timing afterwards and send problems back to me.

OUTPUT FORMAT (a program reads this, so follow it exactly)
Reply with ONE plain text code block containing the whole script, laid out exactly like this:

@EXAMPLE@

Rules for the code block:
- The first four lines (for, title, interests, tone) are copied exactly as shown.
- After them, a blank line, then the stops in order. One blank line before each stop header and no other blank lines.
- A stop header is "# " + the start time + " | " + the name, copied exactly from the stops above. Include every stop, in order. Do not add, rename, merge, split or skip stops.
- Each passage is ONE line: the time, one space, then the text. Never break a passage over two lines.
- Plain text only: no markdown, no bold or italics, no bullets, no headings, no emoji, no square brackets, no stage directions such as (pause), no sound effects, no web addresses, no coordinates, no footnotes. Do not use the vertical bar character inside a passage. Avoid dashes: use a comma or a full stop instead.
- Write numbers the way a listener should hear them: years as digits with BC or AD (447 BC, AD 161), small numbers as words.
- The last passage of the last stop is a warm goodbye.

AFTER THE CODE BLOCK
Add a second code block with pronunciation help for the computer voice. It lists any Greek or other unusual names from your script that a voice might get wrong, one per line, in exactly this form (respell using plain English syllables):
say: "Propylaea" > "Pro-pih-lee-ah"
Put longer names before shorter ones, and give no more than 25 lines.

IF THE ANSWER IS TOO LONG
If you cannot fit everything in one reply, stop at the end of a complete stop and say which stop you reached. I will answer "continue", and you carry on with the next stop in the same format, without repeating the first four lines.

If I have pasted the video's transcript or notes below this line, use them only to understand what is on screen and do not copy their wording.
"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pack'); ap.add_argument('--for', dest='tour', required=True)
    ap.add_argument('--title', required=True)
    ap.add_argument('--interests', default='a general visitor who wants a bit of everything')
    ap.add_argument('--tone', default='warm, lightly humorous, plain English')
    ap.add_argument('--focus')
    a = ap.parse_args()
    meta, stops = read_pack(a.pack)
    if 'end' not in meta: sys.exit('The video pack has no end: line (the total length). Add it first, the last stop needs it.')
    end, focus = secs(meta['end']), read_focus(a.focus)
    blocks, total_words = [], 0
    for i, s in enumerate(stops):
        nxt = stops[i + 1]['t'] if i + 1 < len(stops) else end
        dur = nxt - s['t']; usable = dur - LEAD - TAIL
        if usable < 10: sys.exit(f"Stop {s['name']} is only {dur} s long: too short to write for.")
        target, lo, hi, cap = budget(dur)
        total_words += target
        b = [f'STOP {i + 1} of {len(stops)}', f'  Header line: # {s["time"]} | {s["name"]}',
             f'  Time slot: {s["time"]} to {clock(nxt)} ({dur // 60} min {dur % 60} s, {dur} seconds)',
             f'  Write: about {target} words (acceptable {lo} to {hi}, never more than {cap})']
        if s['t'] in focus: b.append(f'  Focus: {focus[s["t"]]}')
        blocks.append('\n'.join(b))
    ex = [f'for: {a.tour}', f'title: {a.title}', f'interests: {a.interests}', f'tone: {a.tone}', '']
    for s in stops[:2]:
        ex += [f'# {s["time"]} | {s["name"]}', f'{clock(s["t"] + LEAD)} First passage, all on one line.',
               f'{clock(s["t"] + LEAD + 14)} Second passage, all on one line.', '']
    ex.append('(and so on for every stop)')
    mins = round(total_words / WPS / 60)
    out = TEMPLATE
    for k, v in {'TITLE': meta.get('title', ''), 'CHANNEL': meta.get('channel', ''), 'VIDEO': meta['video'],
                 'INTERESTS': a.interests, 'TONE': a.tone, 'COUNT': str(len(stops)), 'LENGTH': f'{secs(meta["end"]) // 60} minutes {secs(meta["end"]) % 60} seconds',
                 'STOPS': '\n\n'.join(blocks), 'TOTALWORDS': f'{total_words:,}', 'TOTALMIN': str(mins),
                 'WPS': str(WPS), 'LEAD': str(LEAD), 'TAIL': str(TAIL), 'EXAMPLE': '\n'.join(ex)}.items():
        out = out.replace(f'@{k}@', v)
    left = re.findall(r'@[A-Z]+@', out)
    if left: sys.exit(f'unfilled placeholders: {left}')
    sys.stdout.write(out)

if __name__ == '__main__':
    main()
