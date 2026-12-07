import openpyxl, re, json, difflib, collections, sys
sys.path.insert(0,'.')
from ot_cover import MARKUP
ws=openpyxl.load_workbook('master_ro.xlsx')["OT Text (2)"]
def t(v): return str(v) if v is not None else ''
LAST=ws.max_row
TOK=re.compile(r'<[^>]+>|[A-Za-z’\'\-]+|\d+|[^\sA-Za-z\d<]')
def toks(s):
    out=[]; pos=0
    for m in TOK.finditer(s):
        x=m.group(0); kind='tag' if x.startswith('<') else ('word' if re.match(r'[A-Za-z\d]',x) else 'punct')
        out.append({'k':kind,'x':x,'ws':s[pos:m.start()]}); pos=m.end()
    return out, s[pos:]
def ck(tk): return tk['x'].lower().replace('’',"'") if tk['k']=='word' else tk['x']

def jst_text(e):
    """strip m/g/ot tags; return text and s-tag list [(offset, key, sfx)]"""
    e=re.sub(r'</?ot[12]:[^>]*>','',e)
    tags=[]; out=''; 
    for p in re.split(r'(<[smg]\d[^>]*>)', e):
        if re.match(r'<[smg]\d', p):
            for x in p[1:-1].split(','):
                m=re.match(r's(\d+):(\d+)([ab]?)', x)
                if m: tags.append((len(out),(int(m.group(1)),int(m.group(2))),m.group(3)))
        else: out+=p
    return out, tags

def diff_verse(b, jst_html, kjv_keys, split_keys):
    """kjv_keys canonical order. returns (jst_tokens with kind/src, kjv per verse tokens with kind)"""
    J,_=toks(jst_html)
    K=[]; kv=[]
    for key in kjv_keys:
        tk,_=toks(MARKUP.get((b,)+key,''))
        for x in tk: x['v']=key
        K.append(tk)
    KF=[x for tk in K for x in tk]
    ji=[i for i,x in enumerate(J) if x['k']!='tag']; ki=[i for i,x in enumerate(KF) if x['k']!='tag']
    sm=difflib.SequenceMatcher(None,[ck(J[i]) for i in ji],[ck(KF[i]) for i in ki],autojunk=False)
    for x in J: x['kind']='same'; x['src']=None
    for x in KF: x['kind']='same'
    ins_runs=[]; del_runs=[]; pair=0
    kbefore=collections.defaultdict(list)     # K index -> JST-only tokens inserted there
    for tag,i1,i2,j1,j2 in sm.get_opcodes():
        if tag=='equal':
            for a,bb in zip(ji[i1:i2],ki[j1:j2]): J[a]['src']=KF[bb]['v']; KF[bb]['jpos']=a
        if tag in ('replace','delete'):
            for i in ji[i1:i2]: J[i]['kind']='ins'
            ins_runs.append(ji[i1:i2])
            kpos = ki[j1] if j1<len(ki) else len(KF)
            kbefore[kpos].extend(ji[i1:i2])
        if tag in ('replace','insert'):
            for j in ki[j1:j2]: KF[j]['kind']='del'
            del_runs.append(ki[j1:j2])
        if tag=='replace':
            pair+=1
            for i in ji[i1:i2]: J[i]['pair']=pair
            for j in ki[j1:j2]: KF[j]['pair']=pair
    for run in ins_runs:                       # demote only runs that are punctuation-only
        if all(J[i]['k']!='word' for i in run):
            for i in run: J[i]['kind']='pins'
    for run in del_runs:
        if all(KF[i]['k']!='word' for i in run):
            for i in run: KF[i]['kind']='pdel'
    # move pairing: an ins run and a del run sharing a long common word sequence
    def words(idx, T): return [ck(T[i]) for i in idx if T[i]['k']=='word']
    for ir in ins_runs:
        wi=words(ir,J)
        if len(wi)<3: continue
        best=None
        for dr in del_runs:
            wd=words(dr,KF)
            if len(wd)<3: continue
            m=difflib.SequenceMatcher(None,wi,wd,autojunk=False).find_longest_match(0,len(wi),0,len(wd))
            if m.size>=3 and (m.size>=4 or m.size>=0.6*min(len(wi),len(wd))) and (best is None or m.size>best[0]): best=(m.size,dr,m)
        if not best: continue
        size,dr,m=best
        # map matched word ranges back to token indices
        wi_idx=[i for i in ir if J[i]['k']=='word']; wd_idx=[i for i in dr if KF[i]['k']=='word']
        jsel=set(range(wi_idx[m.a], wi_idx[m.a+m.size-1]+1)); ksel=set(range(wd_idx[m.b], wd_idx[m.b+m.size-1]+1))
        # direction: JST position vs KJV position relative to the alignment
        jpos=wi_idx[m.a]; kpos=wd_idx[m.b]
        # find nearest matched neighbour before jpos in J and its K position
        prevk=max([J[i].get('kk',-1) for i in range(jpos) if J[i]['src'] is not None] or [-1])
        # store K index on J tokens for matched ones
        direction='fwd'
        # JST index of the KJV run's original position: use surrounding matched tokens
        before_k=[i for i in range(kpos) if 'jpos' in KF[i]]
        if before_k:
            jp_of_k=KF[before_k[-1]]['jpos']
            direction='fwd' if jpos>jp_of_k else 'bwd'
        else:
            direction='bwd' if jpos<len(J)*0.5 else 'fwd'
        # simpler robust rule: compare relative order of the KJV run to matched runs adjacent in JST
        for i in jsel: J[i]['kind']=direction; J[i]['src']=KF[kpos]['v']
        for i in ksel: KF[i]['kind']=direction
        # token-for-token JST positions for the moved stretch (word-aligned)
        jw=[i for i in sorted(jsel) if J[i]['k']=='word']; kw=[i for i in sorted(ksel) if KF[i]['k']=='word']
        for a,b_ in zip(jw,kw): KF[b_]['jpos']=a
        for i in sorted(ksel):
            if 'jpos' not in KF[i]:
                prevs=[KF[x]['jpos'] for x in sorted(ksel) if x<i and 'jpos' in KF[x]]
                KF[i]['jpos']=(prevs[-1]+1) if prevs else jpos
    # ctx marking for split verses: unmatched KJV tokens outside [first,last] match of that verse
    for tk in K:
        key=tk[0]['v'] if tk else None
        if key in split_keys:
            hit=[n for n,x in enumerate(tk) if x['kind']!='del']
            if hit:
                lo,hi=hit[0],hit[-1]
                for n,x in enumerate(tk):
                    if x['kind']=='del' and (n<lo or n>hi): x['kind']='ctx'
    # inserted tokens inherit src of the previous sourced token (for tie anchoring)
    last=None
    for x in J:
        if x['src'] is not None: last=x['src']
        else: x['src']=last
    # ---- merged (one-column) stream: KJV-only tokens interleaved at their alignment point
    before=collections.defaultdict(list)
    for tag,i1,i2,j1,j2 in sm.get_opcodes():
        if tag in ('replace','insert'):
            pos = ji[i1] if i1<len(ji) else len(J)
            run=[j for j in ki[j1:j2] if KF[j]['kind']!='ctx']
            # split the run into maximal stretches of deleted vs moved tokens
            stretches=[]
            for j in run:
                moved = KF[j]['kind'] in ('fwd','bwd')
                if stretches and stretches[-1][0]==moved: stretches[-1][1].append(j)
                else: stretches.append([moved,[j]])
            kb = KF[ki[j1]-1]['kind'] if (j1<len(ki) and ki[j1]>0) else None           # K token before the run
            ka = KF[ki[j2-1]+1]['kind'] if (j2>0 and ki[j2-1]+1<len(KF)) else None      # K token after the run
            for n,(moved,js) in enumerate(stretches):
                p=pos
                if not moved:
                    left_moved  = n>0 and 'jpos' in KF[stretches[n-1][1][-1]]
                    right_moved = n+1<len(stretches) and 'jpos' in KF[stretches[n+1][1][0]]
                    left_same  = (n==0 and kb=='same')
                    right_same = (n==len(stretches)-1 and ka=='same')
                    # follow moved text only when the other side is not plain matched text
                    if left_moved and not right_same:   p=KF[stretches[n-1][1][-1]]['jpos']+1
                    elif right_moved and not left_same: p=KF[stretches[n+1][1][0]]['jpos']
                for j in js:
                    x=KF[j]
                    kind = ('mvfrom-'+x['kind']) if moved else x['kind']
                    before[p].append({'ws':x['ws'],'x':x['x'],'k':x['k'],'kind':kind,'src':x['v'],'pair':x.get('pair')})
    # KJV verse-start markers at the JST position of each verse's first surviving token
    first_pos={}
    for j,x in enumerate(KF):
        if x['kind'] in ('same','fwd','bwd') and 'jpos' in x and x['v'] not in first_pos: first_pos[x['v']]=x['jpos']
    merged=[]
    for i in range(len(J)+1):
        merged.extend(before.get(i,[]))
        for key,pos in first_pos.items():
            if pos==i: merged.append({'ws':'','x':'','k':'kref','kind':'kref','src':key})
        if i<len(J):
            x=J[i]; merged.append({'ws':x['ws'],'x':x['x'],'k':x['k'],'kind':x['kind'],'src':x['src']})
    return J, K, merged, before, kbefore

def segs_from(T, tail):
    out=[]
    for x in T:
        kind='same' if x['k']=='tag' else x['kind']
        src=x.get('src'); pr=x.get('pair')
        piece=x['ws']+x['x']
        if out and out[-1]['k']==kind and out[-1].get('src')==src and out[-1].get('pair')==pr: out[-1]['t']+=piece
        else: out.append({'t':piece,'k':kind,'src':src,'pair':pr})
    if tail:
        if out: out[-1]['t']+=tail
        else: out.append({'t':tail,'k':'same','src':None})
    for s in out:
        s['src']= f"{s['src'][0]}:{s['src'][1]}" if s.get('src') else None
    return out

def row_case(r, label=''):
    b=t(ws.cell(r,2).value); c=ws.cell(r,3).value; v=ws.cell(r,4).value
    text,tags=jst_text(t(ws.cell(r,5).value))
    keys=sorted({k for _,k,_ in tags}); split={k for _,k,s in tags if s}
    if not keys and t(ws.cell(r,11).value)=='KJV' and isinstance(c,int) and isinstance(v,int):
        keys=[(c,v)]                       # unchanged verse: its own KJV verse is the source
    J,K,M,before,kbefore=diff_verse(b,text,keys,split)
    _,tail=toks(text)
    jsegs=segs_from(J,tail)
    # omission markers: dropped KJV text at JST token positions -> attach to the seg boundary
    def txt(toks_): return re.sub(r'\s+',' ',''.join(x['ws']+x['x'] for x in toks_)).strip()
    omits={}
    for pos,lst in before.items():
        real=[x for x in lst if x['kind']=='del' and not x.get('pair')]
        if real: omits[pos]={'text':txt(real),'src':f"{real[0]['src'][0]}:{real[0]['src'][1]}",'n':sum(1 for x in real if x['k']=='word')}
    # re-walk J to place omit markers in the seg list at the right character offset
    jsegs2=[]; pos=0; seg_i=0; acc=''
    # rebuild segs token-by-token so we can splice markers
    cur=None
    for i,x in enumerate(J+[None]):
        if i in omits:
            if cur: jsegs2.append(cur); cur=None
            jsegs2.append({'t':'','k':'omit','src':omits[i]['src'],'text':omits[i]['text'],'n':omits[i]['n']})
        if x is None: break
        kind='same' if x['k']=='tag' else x['kind']; src=x.get('src'); pr=x.get('pair')
        piece=x['ws']+x['x']
        if cur and cur['k']==kind and cur.get('src')==src and cur.get('pair')==pr: cur['t']+=piece
        else:
            if cur: jsegs2.append(cur)
            cur={'t':piece,'k':kind,'src':src,'pair':pr}
    if cur: jsegs2.append(cur)
    if tail:
        if jsegs2 and jsegs2[-1]['k']!='omit': jsegs2[-1]['t']+=tail
        else: jsegs2.append({'t':tail,'k':'same','src':None,'pair':None})
    for sg in jsegs2:
        if sg['k']!='omit': sg['src']= f"{sg['src'][0]}:{sg['src'][1]}" if sg.get('src') else None
    jsegs=jsegs2
    msegs=[]
    for x in M:
        if x['kind']=='kref':
            msegs.append({'t':'','k':'kref','src':f"{x['src'][0]}:{x['src'][1]}"}); continue
        kind='same' if x['k']=='tag' else x['kind']
        piece=x['ws']+x['x']
        if msegs and msegs[-1]['k']==kind and msegs[-1]['k']!='kref': msegs[-1]['t']+=piece
        else: msegs.append({'t':piece,'k':kind})
    if tail: msegs.append({'t':tail,'k':'same'})
    kjv=[]; KF=[x for tk in K for x in tk]; base=0
    for tk,key in zip(K,keys):
        _,ktail=toks(MARKUP.get((b,)+key,''))
        segs=[]; cur=None
        for n,x in enumerate(tk+[None]):
            gi=base+n
            if gi in kbefore:
                real=[J[i] for i in kbefore[gi] if J[i]['kind']=='ins' and not J[i].get('pair')]
                if real:
                    if cur: segs.append(cur); cur=None
                    segs.append({'t':'','k':'insmark','text':txt(real),'n':sum(1 for x_ in real if x_['k']=='word')})
            if x is None: break
            kind='same' if x['k']=='tag' else x['kind']; pr=x.get('pair'); piece=x['ws']+x['x']
            if cur and cur['k']==kind and cur.get('pair')==pr: cur['t']+=piece
            else:
                if cur: segs.append(cur)
                cur={'t':piece,'k':kind,'pair':pr}
        if cur: segs.append(cur)
        if ktail:
            if segs and segs[-1]['k']!='insmark': segs[-1]['t']+=ktail
            else: segs.append({'t':ktail,'k':'same','pair':None})
        base+=len(tk)
        kjv.append({'ref':f"{key[0]}:{key[1]}",'segs':segs,'split':key in split})
    return {'label':label,'book':b,'jst':{'ref':f"{c}:{v}",'segs':jsegs},'merged':msegs,'kjv':kjv,'tags':[f"{k[0]}:{k[1]}{s}" for _,k,s in tags]}

def chapter_case(book, ch):
    rows=[r for r in range(2,LAST+1) if t(ws.cell(r,2).value)==book and ws.cell(r,3).value==ch and isinstance(ws.cell(r,4).value,int)]
    vs=[row_case(r) for r in rows]
    merged=collections.OrderedDict()
    for vc in vs:
        for k in vc['kjv']:
            key=tuple(int(x) for x in k['ref'].split(':'))
            def dellen(S): return sum(len(s['t']) for s in S if s['k'] in ('del','ctx'))
            if key not in merged or dellen(k['segs'])<dellen(merged[key]['segs']):
                merged[key]={'ref':k['ref'],'segs':k['segs'],'move':None}
    # chapter-level move colouring on ties: LIS over the order KJV verses are first used
    order=[]
    for vc in vs:
        for s in vc['jst']['segs']:
            if s['src'] and (not order or order[-1][1]!=s['src']): order.append((vc['jst']['ref'],s['src']))
    canon=sorted({o[1] for o in order}, key=lambda x: tuple(int(y) for y in x.split(':')))
    ci={k:i for i,k in enumerate(canon)}
    idxs=[ci[o[1]] for o in order]
    n=len(idxs); best=[1]*n; prev=[-1]*n
    for i in range(n):
        for j in range(i):
            if idxs[j]<idxs[i] and best[j]+1>best[i]: best[i]=best[j]+1; prev[i]=j
    keep=set()
    if n:
        k=max(range(n), key=lambda i:(best[i],-i))
        while k!=-1: keep.add(k); k=prev[k]
    moved={}
    for i,(vref,src) in enumerate(order):
        if i not in keep:
            before=[idxs[j] for j in range(i) if j in keep]
            moved[(vref,src)]='fwd' if before and idxs[i]<max(before) else 'bwd'
    kjv=[merged[k] for k in sorted(merged)]
    for vc in vs:
        vc['moves']={src:mv for (vref,src),mv in moved.items() if vref==vc['jst']['ref']}
    return {'book':book,'chapter':ch,'verses':vs,'kjv':kjv}

CASES=[(52,'Fan-in with edits'),(14416,'Reordered inside a verse'),(19151,'Borrowed tail'),
       (73,'Split KJV verse'),(1223,'No KJV source'),(8,'Editorial ins/del'),(287,'Simple edit')]
data={'verse':[row_case(r,l) for r,l in CASES],
      'chapters':[chapter_case('Genesis',6), chapter_case('Psalm',49), chapter_case('Isaiah',29)]}
json.dump(data, open('diffdata.json','w'), ensure_ascii=False)
for c in data['verse']:
    kinds=collections.Counter(s['k'] for s in c['jst']['segs'])
    print(f"{c['label']:26} JST {c['book']} {c['jst']['ref']} -> {[k['ref'] for k in c['kjv']]} jst-kinds={dict(kinds)}")
c=data['verse'][1]
print("\nPs53:4 JST:", [(s['k'],s['src'],s['t'][:25]) for s in c['jst']['segs']])
print("Ps53:4 KJV3:", [(s['k'],s['t'][:25]) for s in c['kjv'][0]['segs']])
c=data['verse'][0]
print("\nGen3:4 JST kinds:", [(s['k'],s['src'],s['t'][:28]) for s in c['jst']['segs']][:14])
for ch in data['chapters']:
    print("chapter", ch['book'], ch['chapter'], "moves:", [(v['jst']['ref'],v['moves']) for v in ch['verses'] if v['moves']])
