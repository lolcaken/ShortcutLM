from p4.teachers import *
from p4.suite import suite,check
def benchmark():
 check()
 m=Talk(0)
 dialogs=suite()
 past=[[] for d in dialogs]
 answers=[[] for d in dialogs]
 start=time.monotonic()
 for j in range(20):
    live=[i for i,d in enumerate(dialogs) if j<len(d)]
    qs=[]
    for i in live:
        q=dialogs[i][j][1]
        prefix=''.join("User: "+a+"\nAssistant: "+b+"\n" for a,b in past[i][-4:])
        qs.append(prefix+'User: '+q+'\nAssistant:')
    ys=m.generate(qs,limit=20)
    for i,y in zip(live,ys):
        answers[i].append(y);past[i].append((dialogs[i][j][1],y))
    print(j,len(live),time.monotonic()-start,flush=True)
 (C/'longteacher.json').write_text(json.dumps(dict(seconds=time.monotonic()-start,answers=answers)))
if __name__=='__main__':benchmark()
