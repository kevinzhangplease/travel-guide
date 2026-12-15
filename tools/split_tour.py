#!/usr/bin/env python3
"""One-off: split the old single script.txt into a video pack + a script. Usage: split_tour.py old.txt outdir"""
import sys,re,os
old,out=sys.argv[1],sys.argv[2]
vid=[];scr=[];pending=None;stops=0;cues=0
for line in open(old,encoding='utf-8').read().splitlines():
    if line.startswith('== '): vid.append(line); continue
    if line.startswith('# '):
        t,name=line[2:].split(' | ')[:2]; vid.append(line); scr.append(''); scr.append(f'# {t} | {name}'); stops+=1
    elif re.match(r'^\d+:\d\d:\d\d ',line): scr.append(line); cues+=1
vh=['video: VZrcZLJ0HUM','title: Prague Walking Tour 2025','channel: HP Walking Tours','','; Stops: time | English name | local name | area | lat,lng | how the point was found','']
sh=['for: prague','title: Prague, the general tour','interests: general visitor, a bit of everything','tone: warm, lightly humorous, plain English','']
open(f'{out}/video.txt','w',encoding='utf-8').write('\n'.join(vh+vid)+'\n')
open(f'{out}/general.txt','w',encoding='utf-8').write('\n'.join(sh+scr)+'\n')
print('stops',stops,'cues',cues)
