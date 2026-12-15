#!/usr/bin/env python3
"""Checks (and can tidy) the guide script an AI wrote for a video pack.

What it checks, with the same speaking speed the page uses (14.5 characters a second, 0.35 s between sentences):
  - the four header lines, and every stop of the video pack present once, in order, with the exact name
  - passage lines are "H:MM:SS text", times ascend and stay inside their stop
  - every passage can be spoken before the next one starts (or before its stop ends)
  - how much of each stop's time is filled, and whether the word count is inside the prompt's budget
  - stray formatting: markdown, brackets, bars, dashes, web addresses, odd symbols

Usage:
  python3 tools/check_script.py tours/acropolis/video.txt reply.txt [--end H:MM:SS]
      [--clean-out tours/acropolis/general.txt] [--say-out say.txt] [--retime] [--followup message.txt]
--clean-out writes the script without code fences and without say: lines (those go to --say-out).
--retime respaces the passages of any stop where one does not fit, keeping all the words as they are.
--followup writes a message to paste back to the AI, listing each stop whose word count is outside the budget and by how much.
Exit status 1 if anything needs fixing."""
import argparse, math, re, sys
from make_prompt import budget, read_pack, secs, clock, LEAD, TAIL

CPS, PAUSE = 14.5, 0.35       # the page's own numbers (CPS and the pause it adds per sentence)
TIGHT = 0.97                  # a passage that fills more than this share of its gap is called tight (a warning)

def speak_time(text):
    sentences = re.findall(r'[^.!?]+[.!?]+\s*', text) or [text]
    return sum(len(x) / CPS + PAUSE for x in sentences)

def parse(raw):
    """Splits a raw reply into the script lines and the say: lines, dropping code fences."""
    script, say = [], []
    for line in raw.splitlines():
        if line.strip().startswith('```'): continue
        if line.startswith('say:'): say.append(line.rstrip())
        else: script.append(line.rstrip())
    return script, say

def read_script(lines, pack_stops):
    head, stops, cur = {}, [], None
    for n, line in enumerate(lines, 1):
        if not line.strip(): continue
        m = re.match(r'^# (\d+:\d\d:\d\d) \| (.+)$', line)
        if m:
            cur = {'time': m[1], 't': secs(m[1]), 'name': m[2].strip(), 'passages': [], 'line': n}; stops.append(cur); continue
        m = re.match(r'^(\w+): (.*)$', line)
        if m and cur is None: head[m[1]] = m[2]; continue
        m = re.match(r'^(\d+:\d\d:\d\d) (\S.*)$', line)
        if m and cur is not None:
            cur['passages'].append({'t': secs(m[1]), 'time': m[1], 'text': m[2], 'line': n}); continue
        stops.append({'bad': line, 'line': n, 'passages': [], 'time': '', 't': -1, 'name': ''}) if cur is None else cur.setdefault('bad_lines', []).append((n, line))
    return head, stops

SUSPECT = [(r'[*_`~^\\{}<>|]', 'markdown or code symbol'), (r'[\[\]]', 'square bracket'), (r'[\u2013\u2014\u2012\u2015]', 'long dash (use a comma or full stop)'),
           (r'https?://|www\.', 'web address'), (r'^\s*[-•·▪●]\s', 'bullet at the start'), (r'\([Pp]ause|\[|\(sound|\(music', 'stage direction'),
           (r'[^\x00-\x7F\u00C0-\u024F\u2018\u2019\u201C\u201D]', 'unusual symbol'), (r'  ', 'double space'), (r'\t', 'tab')]

def check(pack_stops, end, head, stops, say_count=0):
    errors, warns, rows = [], [], []
    for k in ('for', 'title', 'interests', 'tone'):
        if k not in head: errors.append(f'Header line "{k}:" is missing.')
    want = [(s['time'], s['name']) for s in pack_stops]
    got = [(s['time'], s['name']) for s in stops if 'bad' not in s]
    for s in stops:
        if 'bad' in s: errors.append(f'Line {s["line"]}: text before the first stop header: {s["bad"][:60]!r}')
    for w in want:
        if w not in got:
            near = [g for g in got if g[0] == w[0] or g[1] == w[1]]
            errors.append(f'Stop missing or renamed: {w[0]} | {w[1]}' + (f'   (found instead: {near[0][0]} | {near[0][1]})' if near else ''))
    for g in got:
        if g not in want and not any(g[0] == w[0] or g[1] == w[1] for w in want): errors.append(f'Unknown stop in the script: {g[0]} | {g[1]}')
    if len(got) != len(set(got)): errors.append('A stop header appears more than once.')
    by = {(s['time'], s['name']): s for s in stops if 'bad' not in s}
    for i, ps in enumerate(pack_stops):
        s = by.get((ps['time'], ps['name']))
        if not s: continue
        nxt = pack_stops[i + 1]['t'] if i + 1 < len(pack_stops) else end
        dur = nxt - ps['t']; p = s['passages']
        for ln, bad in s.get('bad_lines', []): errors.append(f'Line {ln}: not a passage ("H:MM:SS text") or header: {bad[:60]!r}')
        if not p: errors.append(f'{ps["name"]}: no passages.'); continue
        if p[0]['t'] < ps['t']: errors.append(f'{ps["name"]}: first passage ({p[0]["time"]}) starts before the stop does ({ps["time"]}).')
        speak = [speak_time(x['text']) for x in p]
        bad_fit = []
        for j, x in enumerate(p):
            where = f'{ps["name"]}, passage at {x["time"]} (line {x["line"]})'
            if j and x['t'] <= p[j - 1]['t']: errors.append(f'{where}: time does not go forward.')
            if x['t'] >= nxt: errors.append(f'{where}: starts after the stop has ended ({clock(nxt)}).')
            gap = (p[j + 1]['t'] if j + 1 < len(p) else nxt) - x['t']
            if gap > 0 and speak[j] > gap:
                bad_fit.append(j); errors.append(f'{where}: takes {speak[j]:.0f} s to speak but only {gap} s are available (over by {speak[j] - gap:.0f} s).')
            elif gap > 0 and speak[j] > gap * TIGHT: warns.append(f'{where}: tight, {speak[j]:.0f} s of {gap} s.')
            for rx, what in SUSPECT:
                if re.search(rx, x['text']): errors.append(f'{where}: contains a {what}.')
            w = len(x['text'].split())
            if w < 15 or w > 130: warns.append(f'{where}: {w} words (unusually {"short" if w < 15 else "long"}).')
        words = sum(len(x['text'].split()) for x in p); total = sum(speak)
        tgt, lo, hi, cap = budget(dur); window = dur - LEAD - TAIL
        flag = 'ok'
        if words > cap: flag = 'TOO LONG'; errors.append(f'{ps["name"]}: {words} words is over the hard maximum of {cap} (trim about {words - hi} words).')
        elif words > hi: flag = 'long'; warns.append(f'{ps["name"]}: {words} words, above the range {lo} to {hi}.')
        elif words < lo: flag = 'short'; warns.append(f'{ps["name"]}: {words} words, below the range {lo} to {hi} (fills {total / dur:.0%} of the stop).')
        if total > window: errors.append(f'{ps["name"]}: all passages need {total:.0f} s but the stop only has {window} s of usable time.')
        rows.append((ps['name'], dur, total, words, (lo, hi, cap), flag, bad_fit, total <= window))
    return errors, warns, rows

def retime(pack_stops, end, stops):
    """Respaces the passages of any stop where one does not fit, evenly, keeping the words. Returns the stop names changed."""
    changed = []
    by = {(s['time'], s['name']): s for s in stops if 'bad' not in s}
    for i, ps in enumerate(pack_stops):
        s = by.get((ps['time'], ps['name']))
        if not s or not s['passages']: continue
        nxt = pack_stops[i + 1]['t'] if i + 1 < len(pack_stops) else end
        p = s['passages']; speak = [speak_time(x['text']) for x in p]
        fits = all(speak[j] <= ((p[j + 1]['t'] if j + 1 < len(p) else nxt) - p[j]['t']) for j in range(len(p))) and p[0]['t'] >= ps['t']
        window = nxt - ps['t'] - LEAD - TAIL
        if fits or sum(speak) > window: continue   # fine already, or too long for any spacing (needs trimming)
        gap = (window - sum(speak)) / len(p); t = ps['t'] + LEAD; prev = None
        for j, x in enumerate(p):
            tt = round(t)
            if prev is not None and tt < prev[0] + math.ceil(prev[1]): tt = prev[0] + math.ceil(prev[1])
            x['t'] = tt; x['time'] = clock(tt); prev = (tt, speak[j]); t += speak[j] + gap
        changed.append(ps['name'])
    return changed

def followup(pack_stops, end, rows):
    """A message to send back to the AI that lists the stops that are too short or too long, with exact numbers."""
    lines = []
    for i, ps in enumerate(pack_stops):
        r = next((x for x in rows if x[0] == ps['name']), None)
        if not r or r[5] not in ('short', 'long', 'TOO LONG'): continue
        nxt = pack_stops[i + 1]['t'] if i + 1 < len(pack_stops) else end
        tgt, lo, hi, cap = budget(nxt - ps['t']); words = r[3]
        verb = f'add about {tgt - words} words' if words < lo else f'cut about {words - tgt} words'
        lines.append(f'- {ps["time"]} | {ps["name"]}: slot {nxt - ps["t"]} seconds. Now {words} words. Needed: {lo} to {hi} (aim for {tgt}). So {verb}.')
    if not lines: return 'Nothing to send back: every stop is inside its word budget.\n'
    return ("Thank you, the script reads well. A program has now counted the words, and some stops do not fill their time slots. "
            "The computer voice reads 2.3 words per second, so a stop that is too short leaves long silences.\n\n"
            "Please rewrite ONLY the stops listed below. Where a stop is short, add NEW material: more facts, stories, details and context about that place or subject, "
            "in the same voice. Do not pad, do not repeat what you or the neighbouring stops already said, and do not invent facts.\n\n"
            + '\n'.join(lines) + "\n\n"
            "Keep exactly the same format as before: ONE plain text code block that contains only those stops, each with its header line copied exactly, "
            "then one line per passage (H:MM:SS, one space, the text). The same timing rules apply: the first passage starts 2 seconds after the stop starts, "
            "each next passage starts when the previous one would have finished (words divided by 2.3 seconds, plus a short pause), and the last passage ends about "
            "3 seconds before the next stop begins. Count the words of every stop before you answer and stay inside the range.\n\n"
            "If you cannot fit all of them in one reply, do the stops in order, stop after a complete stop, tell me which one, and I will say \"continue\".\n")

def render(head, stops, pack_stops):
    out = [f'{k}: {head[k]}' for k in ('for', 'title', 'interests', 'tone') if k in head]
    for ps in pack_stops:
        s = next((x for x in stops if x.get('time') == ps['time'] and x.get('name') == ps['name']), None)
        if not s: continue
        out += ['', f'# {s["time"]} | {s["name"]}'] + [f'{x["time"]} {x["text"]}' for x in s['passages']]
    return '\n'.join(out) + '\n'

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('pack'); ap.add_argument('script')
    ap.add_argument('--end'); ap.add_argument('--clean-out'); ap.add_argument('--say-out'); ap.add_argument('--retime', action='store_true'); ap.add_argument('--followup')
    a = ap.parse_args()
    meta, pack_stops = read_pack(a.pack)
    endtxt = a.end or meta.get('end')
    if not endtxt: sys.exit('No total length: add end: to the video pack or pass --end H:MM:SS.')
    end = secs(endtxt)
    lines, say = parse(open(a.script, encoding='utf-8').read())
    head, stops = read_script(lines, pack_stops)
    if a.retime:
        ch = retime(pack_stops, end, stops)
        print('Respaced the passages of:', ', '.join(ch) if ch else 'no stop (none needed it, or the ones that fail are too long to fix by spacing)')
    errors, warns, rows = check(pack_stops, end, head, stops)
    print(f'{"stop":38s} {"slot":>6s} {"speech":>7s} {"fill":>5s} {"words":>6s}  budget (min-max, hard cap)')
    for name, dur, total, words, (lo, hi, cap), flag, bad, fits in rows:
        print(f'{name[:38]:38s} {dur:5d}s {total:6.0f}s {total / dur:5.0%} {words:6d}  {lo}-{hi}, {cap}   {flag}{"  (some passages overrun)" if bad else ""}')
    tw = sum(r[3] for r in rows); ts = sum(r[2] for r in rows)
    print(f'{"TOTAL":38s} {end:5d}s {ts:6.0f}s {ts / end:5.0%} {tw:6d}')
    print(f'\npronunciation lines found: {len(say)}')
    for w in warns: print('  warning:', w)
    for e in errors: print('  ERROR:  ', e)
    print(f'\n{len(errors)} problem(s), {len(warns)} warning(s).')
    if a.followup:
        open(a.followup, 'w', encoding='utf-8').write(followup(pack_stops, end, rows)); print('follow-up message written to', a.followup)
    if a.clean_out:
        open(a.clean_out, 'w', encoding='utf-8').write(render(head, stops, pack_stops)); print('clean script written to', a.clean_out)
    if a.say_out:
        open(a.say_out, 'w', encoding='utf-8').write('\n'.join(say) + '\n'); print('say lines written to', a.say_out)
    sys.exit(1 if errors else 0)

if __name__ == '__main__':
    main()
