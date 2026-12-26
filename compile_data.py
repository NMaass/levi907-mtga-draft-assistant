"""python compile_data.py SET game.csv.gz mtgjson.json [bonus.json ...]"""
import csv, gzip, json, sys, re
from collections import defaultdict
import numpy as np

def games(path):
    with gzip.open(path) as f:
        header = next(csv.reader([next(f).decode('utf-8-sig')]))
        start = header.index('won') + 1
        ci = header.index('main_colors')
        names = [x[5:] for x in header if x.startswith('deck_')]
        cols = np.array([[header.index(p+n) - start for n in names]
                         for p in ('deck_', 'opening_hand_', 'drawn_')])
        size = len(header)-start
        counts = defaultdict(lambda: np.zeros((3,len(names)), dtype=np.int64))
        for line in f:
            *meta, raw = line.rstrip().split(b',',start)
            pair = ''.join(sorted(meta[ci].decode(),key='WUBRG'.find))
            if len(raw)==2*size-1:
                v = np.frombuffer(raw,dtype='u1')[::2]!=48
            else:
                v = np.array(raw.split(b','))!=b'0'
            deck, opening, drawn = v[cols]
            seen = opening | drawn
            win = meta[-1] in (b'True',b'1',b'true')
            for key in (['all', pair] if len(pair)==2 else ['all']):
                a = counts[key]
                a[0] += deck
                a[1] += seen
                if win:
                    a[2] += seen
        return {n:{k:a[:,i].tolist() for k,a in counts.items() if a[0,i]}
                for i,n in enumerate(names)}

def build(code,path,*files):
    stats = games(path)
    cards = {}
    for file in files:
        with open(file) as src:
            for c in json.load(src)['data']['cards']:
                id = c['identifiers'].get('mtgArenaId')
                if not id or c.get('side','a')!='a':
                    continue
                name = c['name']
                front = name.split(' // ')[0]
                text = c.get('text','').lower()
                mv = c.get('faceManaValue',c.get('manaValue',0))
                types = c['types']
                removal = bool(re.search(r'(destroy|exile|return) (up to one |another |each |all )?(target |all )?(nonland |other |attacking |blocking )*(creature|permanent)|deals .*?damage to (any target|target creature)|target creature gets -\d+/-[1-9]|fights target',text))
                cards[id] = dict(name=front, colors=''.join(c['colors']), two=mv==2 and 'Creature' in types,
                    cheap=0<mv<=2 and 'Land' not in types, removal=removal, rarity=c['rarity'],
                    stats=stats.get(name,stats.get(front,{})))
    covered = sum(bool(c['stats']) for c in cards.values())
    print(code, len(cards),covered,len(stats),list(set(stats)-{c['name'] for c in cards.values()})[:8])
    assert covered>150 and any(c['stats'].get('all',[0,0,0])[2]>0 for c in cards.values())
    with open(code+'.json','w') as out:
        json.dump(cards,out,ensure_ascii=False,separators=(',',':'))

if __name__=='__main__':
    build(*sys.argv[1:])
