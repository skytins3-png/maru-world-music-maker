import json, datetime as dt, pathlib, urllib.request, urllib.parse, time
P=pathlib.Path(__file__).with_name('draws.json')
BASE='https://www.dhlottery.co.kr/lt645/'
def fetch(name, params=None):
    url=BASE+name+('?' + urllib.parse.urlencode(params) if params else '')
    req=urllib.request.Request(url,headers={'Accept':'application/json','User-Agent':'Mozilla/5.0 MARU lottery data checker'})
    with urllib.request.urlopen(req,timeout=20) as r:
        result=json.load(r)['data']['list']
    if not isinstance(result,list) or not result: raise ValueError('no records')
    out=[]
    for x in result:
        n=sorted(int(x[f'tm{i}WnNo']) for i in range(1,7))
        b=int(x['bnsWnNo']); k=int(x['ltEpsd'])
        d=dt.datetime.strptime(str(x['ltRflYmd']),'%Y%m%d').date()
        if k<1 or len(set(n+[b]))!=7 or not all(1<=v<=45 for v in n+[b]) or d!=dt.date(2002,12,7)+dt.timedelta(weeks=k-1) or d>dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date(): raise ValueError('invalid draw')
        out.append(dict(r=k,d=d.isoformat(),n=n,b=b))
    return out
def main():
    old=json.loads(P.read_text(encoding='utf-8'))
    rows={x['r']:x for x in old['records']}
    latest=fetch('selectPstLt645Info.do'); last=max(x['r'] for x in latest)
    if last<max(rows): raise ValueError('stale result')
    rows.update({x['r']:x for x in latest})
    for _ in range(13):
        missing=next((i for i in range(last,0,-1) if i not in rows),None)
        if missing is None: break
        try:
            time.sleep(1.2)
            items=fetch('selectPstLt645InfoNew.do',{'srchDir':'center','srchLtEpsd':max(1,missing-4)})
            if missing not in {x['r'] for x in items}: raise ValueError('missing expected round')
            rows.update({x['r']:x for x in items if x['r']<=last})
        except Exception as e:
            print('Backfill unavailable:',e); break
    tmp=P.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(source=BASE+'selectPstLt645Info.do',checked_at=dt.datetime.now(dt.timezone.utc).isoformat(),records=sorted(rows.values(),key=lambda x:-x['r'])),ensure_ascii=False),encoding='utf-8')
    tmp.replace(P); print('Latest:',last,'Records:',len(rows))
if __name__=='__main__': main()
