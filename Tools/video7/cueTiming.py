def schedule(S,blocks,marks):
    import numpy as np
    saved=S.SKIP_WORDS,S._abbreviate
    try:
        S.SKIP_WORDS=set()
        S._abbreviate=lambda m,d:saved[1](m,d,short=1)
        signs,report=S.plan(blocks,marks,lag=0)
    finally:S.SKIP_WORDS,S._abbreviate=saved
    assert not any(r['skipped'] or r.get('dropped') for r in report)
    assert len(signs)==513,len(signs)
    # Borrow at most 0.24 s of lead-in from a less crowded cue. No late finishes.
    edges=[x[0] for x in blocks]+[blocks[-1][1]]
    load=[sum(.24 if s.kind=='letter' else s.core+.12 for s in signs if s.block==i) for i in range(len(blocks))]
    for _ in range(8):
        for i in range(1,len(blocks)):
            ideal=edges[i-1]+(edges[i+1]-edges[i-1])*load[i-1]/(load[i-1]+load[i])
            edges[i]=min(blocks[i][0],max(blocks[i][0]-.24,ideal))
    for i,(a,b,en,g) in enumerate(blocks):
        ss=[s for s in signs if s.block==i]
        # Compress fingerspelling first, with readable plateaus for individual handshapes.
        a=edges[i];span=min(b,edges[i+1])-a
        def widths(scale):
            return [max(.101,(s.core+.12)/min(3.66,1.45*scale**1.45)) if s.kind=='letter' else max(.205,(s.core+.12)/scale) for s in ss]
        lo,hi=1.,12.
        for _ in range(40):
            mid=(lo+hi)/2
            if sum(widths(mid))>span:lo=mid
            else:hi=mid
        ww=widths(hi)
        assert sum(ww)<span+.001,(i,span,sum(ww))
        t=a
        for s,w in zip(ss,ww):
            dur=w-min(.085,.26*w)
            s.t0=t+(w-dur)/2
            s.t1=s.t0+dur
            s.rate=s.core/dur
            t+=w
        report[i].update(rate=max(s.rate for s in ss),lag=0)
    # Paul's lesson core timings with the neutral blends and clamped ranges from sign_clips.
    segs=[];neutral=[];idle={'l':[],'r':[]}
    for i,s in enumerate(signs):
        prev=signs[i-1] if i else None
        nxt=signs[i+1] if i+1<len(signs) else None
        before=prev is None or s.t0-prev.t1>1.6
        after=nxt is None or nxt.t0-s.t1>1.6
        def edge(x,y,side):
            gap=y.t0-x.t1
            fade=min(.30,gap+.42*min(x.t1-x.t0,y.t1-y.t0))
            if x.kind==y.kind=='letter':fade=min(.13,max(.061,fade))
            return (x.t1+y.t0+side*fade)/2
        start=s.t0-.78 if before else edge(prev,s,-1)
        end=s.t1+.78 if after else edge(s,nxt,1)
        if before:
            rest=prev.t1 if prev else 0.
            segs.append((None,rest,s.t0,0.,1.,0.,1e9))
            neutral.append((rest+.78 if prev else 0.,start))
        segs.append((s.key,start,end,s.c0+(start-s.t0)*s.rate,s.rate,s.c0,s.c1))
    segs.append((None,signs[-1].t1,321.,0.,1.,0.,1e9))
    neutral.append((signs[-1].t1+.78,321.))
    for kind in ('sign','letter'):
        print(kind,'rate median p95 max',np.percentile([s.rate for s in signs if s.kind==kind],[50,95,100]))
    return signs,report,segs,neutral
