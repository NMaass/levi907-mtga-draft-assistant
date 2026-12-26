import json
import re
from collections import Counter
from pathlib import Path

SETS = {s:json.loads(Path(__file__).with_name(s+'.json').read_text(encoding='utf8'))
        for s in ('FRA','TRK')}
PALETTE = ['#f46559','#f48842','#ffab47','#ead257','#abd665','#4ada9a']

def heat(card, cards):
    def rate(c):
        _,n,w = c['stats'].get('all',(0,0,0))
        return w/n if n>=200 else None
    v = rate(card)
    if v is None:
        return '#93999e'
    pool = [rate(c) for c in cards.values() if rate(c) is not None]
    return PALETTE[min(5,6*sum(x<v for x in pool)//len(pool))]

def rows(card, pair):
    stats = card['stats']
    keys = sorted((k for k in stats if k!='all'),key=lambda k:-stats[k][0])[:4]
    if pair in stats and pair not in keys:
        keys.append(pair)
    return [(k,*stats[k]) for k in keys]

def objects(obj):
    if isinstance(obj,dict):
        yield obj
        for v in obj.values():
            yield from objects(v)
    elif isinstance(obj,list):
        for v in obj:
            yield from objects(v)
    elif isinstance(obj,str) and obj.startswith(('{','[')):
        try:
            yield from objects(json.loads(obj))
        except ValueError:
            pass

class Arena:
    def __init__(self):
        self.mode='Idle'
        self.id=None
        self.code=None
        self.pack=[]
        self.picks={}
        self.history={}
        self.missing=[]
        self.pending=''

    def line(self,line):
        if 'MatchGameRoomStateType_MatchCompleted' in line or 'DraftComplete' in line or 'Draft_CompleteDraft' in line:
            self.mode='Idle'
        elif 'GameStateMessage' in line or 'MatchGameRoomStateType_Playing' in line:
            self.mode='Match'
        if self.pending and line.lstrip().startswith(('[Unity','[Client','Draft.Notify')):
            self.pending=''
        if self.pending:
            line=self.pending+line
            self.pending=''
        if not re.search('Draft|PackCards|GrpIds|CardsInPack|SelfPack',line):
            return
        pos=line.find('{')
        if pos<0:
            return
        try:
            obj=json.JSONDecoder().raw_decode(line[pos:])[0]
        except ValueError:
            if len(line)<150000:
                self.pending=line[pos:]
            return
        for d in objects(obj):
            try:
                self.event(d)
            except (TypeError,KeyError,ValueError):
                continue

    def event(self,d):
        id=d.get('DraftId') or d.get('draftId')
        if not id or not any(x in d for x in ['PackCards','CardsInPack','GrpIds','PickGrpId']):
            return
        p=int(d.get('SelfPack',d.get('PackNumber',d.get('Pack'))))
        i=int(d.get('SelfPick',d.get('PickNumber',d.get('Pick'))))
        if self.id!=id:
            self.__init__()
            self.id=id
        self.mode='Draft'
        raw=d.get('PackCards') or d.get('CardsInPack')
        if raw:
            pack=[str(x) for x in (raw.split(',') if isinstance(raw,str) else raw)]
            scores=Counter({s:sum(x in cards for x in pack) for s,cards in SETS.items()})
            if max(scores.values()):
                self.code=scores.most_common(1)[0][0]
            self.pack=pack
            self.history[p,i]=pack
            old=self.history.get((p,i-8),[])
            self.missing=list((Counter(old)-Counter(pack)-Counter(self.picks.get((p,i-8),[]))).elements())
        picks=d.get('GrpIds') or ([d['PickGrpId']] if d.get('PickGrpId') else [])
        if picks:
            self.picks[p,i]=list(map(str,picks))

    def pool(self,pair):
        db=SETS.get(self.code,{})
        ids=[x for pick in self.picks.values() for x in pick]
        known=[db[x] for x in ids if x in db]
        if not pair:
            counts=Counter(c for card in known for c in card['colors'])
            pair=''.join(sorted([c for c,n in counts.most_common(2)],key='WUBRG'.index))
        active=[card for card in known if set(card['colors'])<=set(pair)]
        return pair,[sum(c[k] for c in active) for k in ('two','removal','cheap')],len(ids)-len(known)
