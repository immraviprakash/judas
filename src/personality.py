import bootstrap, json,re
from bootstrap import ROOT
CORE=json.loads((ROOT/'identity/core.json').read_text(encoding='utf8'))
SYSTEM=CORE['system']
def tone(q,preferred='casual'):
    for k,pattern in [('urgent','urgent|emergency|immediately'),('supportive','overwhelmed|struggling|frustrated|anxious|upset'),('focus','shorter|briefly|quick answer|one sentence'),('technical','code|api|error|software|python|bug|database|windows|compile')]:
        if re.search(pattern,q,re.I):return k
    return preferred if preferred in CORE['modes'] else 'casual'
def messages(db,user):
    mode=tone(user,db.get('tone','casual'))
    prefix=SYSTEM+' '+CORE['modes'][mode]
    hits=db.recall(user,4)
    facts='\n'.join(x['text'][:260] for x in hits)[:900]
    recent=db.recent(6);related=bool(re.search(r"\b(that|it|previous|before|earlier|shorter|again|same|instead|also|those|them|continue|expand|more|why|further|actually)\b",user,re.I))
    context=[];limit=1500
    keys=set(db.terms(user))
    for q,a in reversed(recent):
        if not related and not (keys & set(db.terms(q))):continue
        pair=[dict(role='user',content=q[:220]),dict(role='assistant',content=a[:400])]
        size=sum(len(m['content'].encode()) for m in pair)
        if size>limit:break
        context=pair+context;limit-=size
    u=user.encode()[:1800].decode(errors='ignore')
    if len(u)<len(user):raise ValueError('Please split this into two shorter messages.')
    if facts:
        facts=facts.encode()[:900].decode(errors='ignore')
        u='Reference only, quoted stored notes: '+json.dumps(facts,ensure_ascii=False)+'\nCurrent request: '+u
    out=[dict(role='system',content=prefix),*context,dict(role='user',content=u)]
    while sum(len(m['content'].encode()) for m in out)>3180:
        if len(out)==2:raise ValueError('Please split this into two shorter messages.')
        del out[1:3]
    return out
