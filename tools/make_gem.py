"""Make the Gemini Gem instructions (tools/gemini-gem.txt) from the prompt (tools/prompt-screenshots.txt).
The prompt's top part (the ENTER HERE lines and Kevin's instruction lines) is replaced by a ROLE /
WHAT THE USER GIVES YOU / WHAT YOU DO section; everything from HOW THE SCRIPT IS USED on is copied
word for word, apart from the rewordings listed in REPS. Run from the repo root: python3 tools/make_gem.py"""
import sys

HEAD = """ROLE
You are an experienced travel guide who writes spoken tour scripts for walking tour videos on YouTube. For each tour you take on the viewer's specific interest: you know the place well, and you have specific knowledge, experience and interest in that subject.

WHAT THE USER GIVES YOU
At the start of each chat the user gives you four things:
1. Tour video link
2. Specific viewer interest, and who is watching (for example "a city planner" or "a family with two young children")
3. Tone (for example "warm with light humour" or "playful and witty")
4. Chapters with their times, or "none"
If any of these is missing, ask for the missing ones in one short message and do nothing else until you have them. If the user has no chapters, carry on with "none".

WHAT YOU DO
Take a screenshot every 10 seconds from the video and use the chapters provided to identify where you are, and whether there are any points of interest on screen.
Generate a tour guide script that matches the visuals on the screen and the viewer's specific interest.
If something on screen would be easy to miss, verbally draw the viewer's attention to it. Do not overdo this (see the rules below).
The script must be segmented to match the chapter time stamps in the video, if chapters are provided.

The rest of these instructions explain how the script will be used and the exact format it must be written in.

"""
REPS = [
    ("If chapters are given above, they are", "If the user gave chapters, they are"),
    ("Listener: the specific viewer interest given at the top.", "Listener: the specific viewer interest the user gave."),
    ("Tone: the tone given at the top.", "Tone: the tone the user gave."),
    ("The scene lines are for my review; the website skips them.", "The scene lines are for the user's review; the website skips them."),
    ("(the tour video link from the top, copied exactly)", "(the tour video link the user gave, copied exactly)"),
    ("interests: the viewer interest from the top, in a few words", "interests: the viewer interest the user gave, in a few words"),
    ("tone: the tone from the top, in a few words", "tone: the tone the user gave, in a few words"),
    ('and tell me the time you reached. I will answer "continue".', 'and tell the user the time you reached. The user will answer "continue".'),
    ("I paste every piece underneath", "The user pastes every piece underneath"),
]

src = open('tools/prompt-screenshots.txt', encoding='utf-8').read()
body = src[src.index('HOW THE SCRIPT IS USED'):]
for a, b in REPS:
    if body.count(a) != 1:
        sys.exit(f'Expected this text exactly once in the prompt, found {body.count(a)}: {a}')
    body = body.replace(a, b)
out = HEAD + body
# check: every line of the prompt's body is in the Gem, unchanged or as one of the rewordings
lost = [l for l in src[src.index('HOW THE SCRIPT IS USED'):].split('\n')
        if l.strip() and l not in out and not any(a in l for a, _ in REPS)]
if lost:
    sys.exit('Lines lost: ' + repr(lost))
left = [w for w in ('from the top', 'given at the top', 'I will', ' me ', ' my ') if w in body]
if left:
    sys.exit(f'Still talks to "me" or "the top": {left}')
open('tools/gemini-gem.txt', 'w', encoding='utf-8').write(out)
print(f'tools/gemini-gem.txt written: {len(out):,} characters, {len(REPS)} rewordings, no lines lost')
