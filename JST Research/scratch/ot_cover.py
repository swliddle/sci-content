"""Which KJV verses do the existing OT rows already cover? (current layout: KJV = col F)"""
import openpyxl, re, csv, collections, html

BASE="/Users/liddle/dev/sci-content/JST Research/"
DBNAME={'The Song of Solomon':'Song of Solomon','Psalms':'Psalm'}   # db -> sheet
MARKUP={}                                                          # (sheetbook,ch,v) -> raw markup
PLAIN={}
def strip(x):
    x=re.sub(r'<[^>]+>','',x); return re.sub(r'\s+',' ',html.unescape(x)).strip()
for i,line in enumerate(open('ot_raw.tsv', encoding='utf-8')):
    if i==0: continue
    p=line.rstrip('\n').split('\t')
    b=DBNAME.get(p[1], p[1]); c=int(p[2]); v=int(p[3])
    raw=re.sub(r'\s+',' ',p[4]).strip()
    MARKUP[(b,c,v)]=raw; PLAIN[(b,c,v)]=strip(p[4])
def norm(s):
    s=s.replace('’',"'").replace('‘',"'").replace('“','"').replace('”','"')
    return re.sub(r'\s+',' ',re.sub(r'[^a-zA-Z0-9 ]',' ',s).lower()).strip()
NK={k:norm(v) for k,v in PLAIN.items()}

ws=openpyxl.load_workbook('ot6_in.xlsx')["OT Text"]
def t(v): return str(v) if v is not None else ''
LAST=1976
def matches(b,c,v,seg):
    k=(b,c,v)
    if k not in NK: return False
    nk=NK[k]; ns=norm(seg); n=min(30,len(nk),len(ns))
    if n<8: return nk[:n]==ns[:n]
    return ns[:n]==nk[:n]
MARK=re.compile(r'(?:(\d+):)?(\d+)([ab]?)(?=[  ])')

def verses_in(row):
    b=t(ws.cell(row,2).value); cell=t(ws.cell(row,6).value)
    if not cell.strip() or cell.strip()=='N/A': return b, set()
    stags=[int(m.group(1)) for m in re.finditer(r's(\d+):\d+', t(ws.cell(row,5).value))]
    cands=sorted(set(stags)) or ([ws.cell(row,3).value] if isinstance(ws.cell(row,3).value,int) else [])
    found=set(); wc=None
    m=re.match(r'^([1-3]?\s?[A-Za-z][A-Za-z ]*?)\s+(\d+):(\d+)([ab]?)[  ]', cell)
    if m: wc=int(m.group(2)); found.add((wc,int(m.group(3))))
    else:
        m=re.match(r'^(\d+):(\d+)([ab]?)[  ]', cell)
        if m: wc=int(m.group(1)); found.add((wc,int(m.group(2))))
        else:
            m=re.match(r'^(\d+)([ab]?)[  ]', cell)
            if m:
                v=int(m.group(1))
                wc=next((c for c in cands if matches(b,c,v,cell[m.end():])), None) or (cands[0] if cands else None)
                if wc: found.add((wc,v))
            else:
                seg=norm(cell)[:35]
                for c in cands:
                    for v in range(1,180):
                        if (b,c,v) in NK and seg and seg in NK[(b,c,v)]: wc=c; found.add((c,v)); break
                    if wc: break
                if wc is None and cands: wc=cands[0]
    if wc is None: return b, found
    for m in MARK.finditer(cell):
        mc, mv = m.group(1), int(m.group(2)); tail=cell[m.end():]
        if mc is not None:
            if matches(b,int(mc),mv,tail): wc=int(mc); found.add((wc,mv))
        elif matches(b,wc,mv,tail): found.add((wc,mv))
        elif matches(b,wc+1,mv,tail): wc+=1; found.add((wc,mv))
        elif m.group(3) and (b,wc,mv) in NK and norm(tail)[:25] in NK[(b,wc,mv)]: found.add((wc,mv))
    return b, found

if __name__=='__main__':
    ORDER=['Genesis','Exodus','Leviticus','Numbers','Deuteronomy','Joshua','Judges','Ruth',
           '1 Samuel','2 Samuel','1 Kings','2 Kings','1 Chronicles','2 Chronicles','Ezra',
           'Nehemiah','Esther','Job','Psalm','Proverbs','Ecclesiastes','Song of Solomon',
           'Isaiah','Jeremiah','Lamentations','Ezekiel','Daniel','Hosea','Joel','Amos',
           'Obadiah','Jonah','Micah','Nahum','Habakkuk','Zephaniah','Haggai','Zechariah','Malachi']
    missing_books=[b for b in ORDER if b not in {k[0] for k in MARKUP}]
    print("books in ORDER not found in the db export:", missing_books)
    cov=collections.defaultdict(set); rowmap={}
    for r in range(2,LAST+1):
        b,f=verses_in(r); rowmap[r]=(b,f)
        for x in f: cov[b].add(x)
    # scope: Genesis 25 -> end
    scope=[k for k in MARKUP if (k[0]!='Genesis' or k[1]>=25)]
    covered=[k for k in scope if k[1:] in cov[k[0]]]
    print(f"\nverses in scope (Genesis 25 -> Malachi): {len(scope)}")
    print(f"already covered by existing rows:          {len(covered)}")
    print(f"to be added:                               {len(scope)-len(covered)}")
    def ch(r):
        v=ws.cell(r,3).value
        return v if isinstance(v,int) else -1
    rows_in_scope=[r for r in range(2,LAST+1)
                   if rowmap[r][0]!='Moses' and not (rowmap[r][0]=='Genesis' and ch(r)<25)]
    print(f"\nexisting sheet rows in scope: {len(rows_in_scope)}  ->  final sheet ~{1975+len(scope)-len(covered)+1} rows")
    print("\nper book (existing coverage / total):")
    for b in ORDER:
        tot=sum(1 for k in scope if k[0]==b)
        if not tot: continue
        c=sum(1 for k in scope if k[0]==b and k[1:] in cov[b])
        print(f"  {b:18} {c:5} / {tot:5}")
