import json
import os
from urllib.request import Request,urlopen
N, MAN, KING, ADV, CENTER, HOME = 16000, 100, 150, 4, 3, 6
X = [2*(i%4)+i//4%2 for i in range(32)]
SQ = ["abcdefgh"[x]+str(i//4+1) for i,x in enumerate(X)]
COLOR = (0,1,1,2,2)
VAL = (0,MAN,KING,MAN,KING)
STEP, JUMP, PST = {}, {}, {}
for p in range(1,5):
  for i,x in enumerate(X):
    y = i//4
    r = y if p<3 else 7-y
    c = min(x,7-x)+min(y,7-y)
    PST[p,i] = VAL[p]+CENTER*c+(ADV*r+HOME*(r==0) if p%2 else c)
    steps,jumps = [],[]
    for dy in ((1,-1) if p%2==0 else (1,) if p==1 else (-1,)):
      for dx in (-1,1):
        u,v = x+dx,y+dy
        if 0<=u<8 and 0<=v<8:
          j = 4*v+u//2
          steps.append((j,p+(p%2 and v in (0,7))))
          if 0<=u+dx<8 and 0<=v+dy<8:
            k = 4*(v+dy)+(u+dx)//2
            jumps.append((j,k,p+(p%2 and v+dy in (0,7))))
    STEP[p,i],JUMP[p,i] = steps,jumps
def jumps(b,i,p,path,gain,out):
  more = False
  for j,k,q in JUMP[p,i]:
    t = b[j]
    if t and COLOR[t]!=COLOR[p] and not b[k]:
      more = True
      b[i],b[j],b[k] = 0,0,q
      m,w = path+(k,),gain+VAL[t]
      if p==q:
        jumps(b,k,p,m,w,out)
      else:
        out.append((m,bytes(b),w+KING-MAN))
      b[i],b[j],b[k] = p,t,0
  if gain and not more:
    out.append((path,bytes(b),gain))
def gen(b,s,leaf):
  a = bytearray(b)
  own = [(i,p) for i,p in enumerate(b) if COLOR[p]==s]
  out = []
  for i,p in own:
    jumps(a,i,p,(i,),0,out)
  if out:
    return out
  for i,p in own:
    for j,q in STEP[p,i]:
      if not b[j]:
        if leaf:
          return None
        a[i],a[j] = 0,q
        out.append(((i,j),bytes(a),(q!=p)*(KING-MAN)))
        a[i],a[j] = p,0
  return out
class Cut(Exception):
  pass
def choose(pos,legal=None):
  raw,s,_ = pos.split()
  b,s = bytes(".bBwW".index(p) for p in raw),1+(s=="w")
  root = gen(b,s,False)
  names = {m:"".join(SQ[i] for i in m) for m,_,_ in root}
  if legal and set(names.values())!=set(legal):
    raise ValueError(pos)
  n,tt,h,k = 0,{},{},{}
  def search(b,s,d,a,z,ply):
    nonlocal n
    if n==N:
      raise Cut
    n += 1
    key = b,s,ply
    old = tt.get(key)
    if old and old[0]>=d:
      _,v,f,_ = old
      if f==0 or f==1 and v>=z or f==-1 and v<=a:
        return v
    moves = root[:] if not ply else gen(b,s,d<=0)
    if moves is None:
      v = sum(PST[p,i]*(1 if p<3 else -1) for i,p in enumerate(b) if p)
      v += (b.count(1)+b.count(2)-b.count(3)-b.count(4))*10
      return v if s==1 else -v
    if not moves:
      return ply-9000
    hint = old and old[3]
    killer = k.get(ply)
    moves.sort(key=lambda t:(t[0]==hint,t[2],t[0]==killer,h.get((s,t[0]),0)),reverse=True)
    best,lo = -10000,a
    for m,c,w in moves:
      v = -search(c,3-s,max(0,d-1),-z,-a,ply+1)
      if v>best:
        best,pick = v,m
      a = max(a,v)
      if a>=z:
        k[ply] = m
        h[s,m] = h.get((s,m),0)+d*d
        break
    tt[key] = d,best,1 if best>=z else -1 if best<=lo else 0,pick
    return best
  m = root[0][0]
  if len(root)>1:
    for d in range(1,49):
      try:
        v = search(b,s,d,-10000,10000,0)
      except Cut:
        break
      m = tt[b,s,0][3]
      if abs(v)>8000:
        break
  return names[m],n
def post(path,body):
  req = Request(os.environ["MAKEFUN_ENV_URL"]+path,json.dumps(body).encode(),{"content-type":"application/json"})
  with urlopen(req) as res:
    return json.load(res)
if __name__=="__main__":
  while True:
    g = post("/game",{})
    if g["status"]=="done":
      break
    while g["status"]=="your_move":
      m,_ = choose(g["position"],g["legal_moves"])
      g = post("/move",{"game":g["game"],"move":m})
    print(g["game"],g["outcome"],g["reason"])
