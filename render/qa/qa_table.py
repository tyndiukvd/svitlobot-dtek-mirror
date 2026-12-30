"""Автоперевірка картинки «проста таблиця» КОДОМ: геометрія з DOM + пікселі PNG."""
import numpy as np
from PIL import Image
def isred(a):
  R,G,B=a[...,0],a[...,1],a[...,2]
  return (R>140)&(R-G>90)&(R-B>50)
def lum(c):
  def ch(v):
    v=v/255; return v/12.92 if v<=.03928 else ((v+.055)/1.055)**2.4
  return .2126*ch(c[0])+.7152*ch(c[1])+.0722*ch(c[2])
def rgba(s):
  import re; v=[float(x) for x in re.findall(r'[\d.]+',s)]; return v+[1.0]*(4-len(v))
def rounded_inside(X,Y,l,t,r,b,rad):
  """маска точок усередині прямокутника з радіусом rad лише у нижньому правому куті"""
  m=(X>=l)&(X<r)&(Y>=t)&(Y<b)
  cx,cy=r-rad,b-rad
  corner=(X>cx)&(Y>cy)
  return m&~(corner&(((X-cx)**2+(Y-cy)**2)>rad*rad))
def check(png,g,sg=None,exp_labels=None,zebra_png=None,band=3):
  a=np.asarray(Image.open(png).convert('RGB')).astype(int); out=[]
  H,W=a.shape[:2]
  if (W,H)!=(1080,1350): out.append(f'розмір {W}×{H}')
  Y,X=np.mgrid[0:H,0:W]+0.5
  red=isred(a); anycol=np.zeros((H,W),bool)
  for ci,c in enumerate(g['cols']):
    l,t,r,b=c['r']; bw=c['bw']; ri=c['rad']-bw
    il,it,ir,ib=l+bw,t+bw,r-bw,b-bw
    anycol|=rounded_inside(X,Y,l,t,r,b,c['rad'])
    inner=rounded_inside(X,Y,il,it,ir,ib,ri)
    vrw=c['vr'][2]-c['vr'][0]
    safe=rounded_inside(X,Y,il,it,ir-vrw-band,ib-band,max(1,ri-band))
    zone=((inner&~safe)|((Y>=c['th'][3])&(Y<c['th'][3]+band)&inner))&(Y>c['th'][3])&(X>c['vl'][2])
    n=int((red&zone).sum())
    if n: ys,xs=np.nonzero(red&zone); out.append(f'кол{ci+1}: червоне ближче {band}px до контуру ({n} пікс., x{xs.min()}–{xs.max()} y{ys.min()}–{ys.max()})')
    vz=(X>=c['vl'][2])&(X<c['vl'][2]+band)&(Y>c['th'][3])&(Y<ib)
    n=int((red&vz).sum())
    if n: out.append(f'кол{ci+1}: червоне ближче {band}px до лінії часу ({n} пікс.)')
    # мітки
    labs=c['lab']
    for L in labs:
      x0,y0,x1,y1=L['r']
      if L['fs']<20: out.append(f'шрифт плашки {L["fs"]}px')
      if x0<c['vl'][2]+4 or x1>ir-vrw-4 or y0<c['th'][3]+2 or y1>ib-2: out.append(f'плашка «{L["t"]}» біля краю/за межами')
      bg=rgba(L['bg']); fg=rgba(L['fg'])
      if bg[3]<1: out.append(f'плашка «{L["t"]}» напівпрозора')
      cr=(max(lum(fg),lum(bg))+.05)/(min(lum(fg),lum(bg))+.05)
      if cr<7: out.append(f'плашка «{L["t"]}» контраст {cr:.1f}')
      inb=[B for B in c['blk'] if B[1]-1<=(y0+y1)/2<=B[3]+1]
      if not inb: out.append(f'плашка «{L["t"]}» не на червоному блоці')
      elif not any(B[1]-4<=y0 and y1<=B[3]+4 for B in inb): out.append(f'плашка «{L["t"]}» виходить за блок')
    for i,A in enumerate(labs):
      for B in labs[i+1:]:
        ax0,ay0,ax1,ay1=A['r']; bx0,by0,bx1,by1=B['r']
        if ax0<bx1 and bx0<ax1 and ay0<by1+8 and by0<ay1+8: out.append(f'плашки «{A["t"]}»/«{B["t"]}» накладаються або ближче 8px')
    for h in c['hl']:
      if h['fs']<20: out.append('шрифт часу <20')
    # зелені лінії: 4px, впритул до лінії часу і правої бірюзової, без накладання; не торкаються червоного
    for x0,y0,x1,y1 in c['gl']:
      if abs(y1-y0-4)>.2: out.append(f'кол{ci+1}: зелена лінія {y1-y0:.1f}px замість 4')
      if abs(x0-c['vl'][2])>.6 or abs(x1-c['vr'][0])>.6: out.append(f'кол{ci+1}: зелена лінія не впритул до бірюзових')
      if y0<c['th'][3]+2 or y1>ib-2: out.append(f'кол{ci+1}: зелена лінія біля шапки або низу')
      if any(min(y1,B[3])-max(y0,B[1])>-1 for B in c['blk']): out.append(f'кол{ci+1}: зелена лінія торкається червоного блоку')
      if any(min(y1,Z[3])-max(y0,Z[1])>-3 for Z in c['rm']): out.append(f'кол{ci+1}: зебра ближче 3px до зеленої лінії')
  if zebra_png is not None:
    z=np.asarray(Image.open(zebra_png).convert('RGB')).astype(int)
    ch=np.abs(a-z).max(2)>6
    for ci,c in enumerate(g['cols']):
      bw=c['bw']; ri=c['rad']-bw; ib=c['r'][3]-bw; ir=c['r'][2]-bw
      # зебра змінює пікселі лише у своїх прямокутниках і не ближче 2px до бірюзового контуру (враховуючи кут)
      own=np.zeros((H,W),bool)
      for (x0,y0,x1,y1) in c['rm']: own|=(X>x0-1)&(X<x1+1)&(Y>y0-1)&(Y<y1+1)
      mine=ch&(X>c['r'][0])&(X<c['r'][2])
      n=int((mine&~own).sum())
      if n: out.append(f'кол{ci+1}: зебра поза своїм місцем ({n} пікс.)')
      safe=rounded_inside(X,Y,c['vl'][2]+1,c['th'][3]+1,c['vr'][0]-2,ib-2,max(1,ri-2))
      n=int((mine&~safe).sum())
      if n: out.append(f'кол{ci+1}: зебра біля контуру або кута ({n} пікс.)')
  top=min(c['r'][1] for c in g['cols'])-30; bot=max(c['r'][3] for c in g['cols'])+30  # лише навколо таблиць: у шапці/підвалі є помаранчева блискавка
  n=int((red&~anycol&(Y>top)&(Y<bot)).sum())
  if n: out.append(f'червоне за межами таблиць ({n} пікс.)')
  for t in g['texts']:
    if t['fs']<20: out.append(f'шрифт {t["fs"]}px: {t["t"]}')
  if exp_labels is not None:
    got=sorted(L['t'] for c in g['cols'] for L in c['lab'])
    if got!=sorted(exp_labels): out.append(f'плашки {got} ≠ очікувано {sorted(exp_labels)}')
  if sg:
    if sg['dateOver']>0 or sg['date'][2]>1024: out.append('дата не вміщується')
    if sg['spanOver']>0: out.append('підпис підвалу обрізано')
    gap=sg['link'][0]-max(sg['span'][2],sg['b'][2])
    if gap<40: out.append(f'підвал: текст до кнопки {gap:.0f}px (<40)')
    if min(sg['fs'])<20: out.append(f'шрифт шапки/підвалу {min(sg["fs"])}px')
    tb=max(c['r'][3] for c in g['cols'])
    if sg['b'][1]-tb<24: out.append(f'таблиця близько до підвалу {sg["b"][1]-tb:.0f}px')
  return out

def isgreen(p): return p[1]>140 and p[1]-p[0]>90 and p[1]-p[2]>35
def iscyan(p): return p[0]<40 and p[1]>210 and p[2]>220
def expected_lines(halves,old,ci):
  """Де МАЮТЬ бути зелені лінії (номери півгодин у колонці), рахується лише з графіка, незалежно від шаблону."""
  n=halves[ci*24:ci*24+24]; o=(old or halves)[ci*24:ci*24+24]; out=[]
  L=[x!='1' for x in n]; Z=[a=='1' and b for a,b in zip(o,L)]
  for k in range(1,24):
    a,b=L[k-1],L[k]
    if a and b and (k%2==0 or Z[k-1]!=Z[k]): out.append((k,'mid'))
    elif a!=b: out.append((k,'above' if a else 'below'))  # світло над / під червоним
  return out
def check_layout(png,g,halves,old=None):
  """Зміщення, пропуски й зайве: кожна лінія, червоний блок і зебра стоять рівно на своєму часі (еталон — рядки колонки «Час»)."""
  a=np.asarray(Image.open(png).convert('RGB')).astype(int); out=[]
  for ci,c in enumerate(g['cols']):
    n=halves[ci*24:ci*24+24]; o=(old or halves)[ci*24:ci*24+24]; rows=[h['r'] for h in c['hl']]
    if len(rows)!=12: out.append(f'кол{ci+1}: рядків {len(rows)}'); continue
    hs=[r[3]-r[1] for r in rows]
    if max(hs)-min(hs)>2.6: out.append(f'кол{ci+1}: рядки різної висоти')
    if any(abs(rows[i][3]-rows[i+1][1])>.6 for i in range(11)): out.append(f'кол{ci+1}: рядки зсунуті')
    # y межі півгодини k: ціла година = центр лінії сітки (2px угорі рядка), півгодина = середина рядка без лінії сітки
    def y(k):
      r=rows[min(k//2,11)]; top=r[1]+(2 if k//2 else 0)
      return r[1]+1 if k%2==0 and k<24 else (top+r[3])/2 if k<24 else rows[11][3]
    exp=[]
    for k,t in expected_lines(halves,old,ci):
      hour=k%2==0; e=y(k)
      exp.append(e if t=='mid' else e-(3 if hour else 2) if t=='above' else e+(3 if hour else 2))
    # перекреслена блискавка: рівно по одній на кожному червоному блоці від 2 год, по центру й у межах блока
    long=[]; k=0
    while k<24:
      j=k
      while j<24 and n[j]=='1': j+=1
      if j-k>=4: long.append((y(k)+y(j))/2)
      k=max(j,k+1)
    if len(c['ico'])!=len(long): out.append(f"кол{ci+1}: блискавок {len(c['ico'])}, має бути {len(long)}")
    for q in c['ico']:
      B=next((b for b in c['blk'] if b[0]<=q[0] and b[2]>=q[2] and b[1]<=q[1]-8 and b[3]>=q[3]+8),None)
      if not B: out.append(f'кол{ci+1}: блискавка виходить за червоний блок'); continue
      if abs(q[0]+q[2]-B[0]-B[2])>3 or abs(q[1]+q[3]-B[1]-B[3])>3: out.append(f'кол{ci+1}: блискавка не по центру блока')
    got=sorted((l[1]+l[3])/2 for l in c['gl'])
    if len(got)!=len(exp): out.append(f'кол{ci+1}: зелених ліній {len(got)}, має бути {len(exp)}')
    else:
      for e,v in zip(sorted(exp),got):
        if abs(e-v)>1.1: out.append(f'кол{ci+1}: зелена лінія зміщена на {v-e:.1f}px (y={v:.0f})')
    # лінія на картинці: рівно 4 рядки пікселів, одна смуга, від бірюзової до бірюзової без просвіту й накладання
    xl,xr=round(c['vl'][2]),round(c['vr'][0])
    for l in c['gl']:
      m=(l[1]+l[3])/2; xm=(xl+xr)//2; ys=[q for q in range(int(m)-7,int(m)+8) if isgreen(a[q,xm])]
      if len(ys)!=4 or ys[-1]-ys[0]!=3: out.append(f'кол{ci+1}: лінія y={m:.0f} на картинці {len(ys)}px, має бути 4')
      row=a[int(m)]; k=''.join('c' if iscyan(q) else 'g' if isgreen(q) else '.' for q in row[xl-2:xr+2])
      import re
      if not re.fullmatch('c+g+c+',k): out.append(f'кол{ci+1}: лінія y={m:.0f} не впритул до бірюзової')
    # смуги зебри (x+y = const, період 18*sqrt(2) px) мають однакову фазу в усіх клітинках колонки: єдиний візерунок
    ph=[]
    for b in c['rm']:
      x=np.arange(round(b[0])+4,round(b[2])-4); v=0
      for yy in range(round(b[1])+3,round(b[3])-3):
        w=(a[yy,x,0]-a[yy,x,1]).astype(float); v+=((w-w.mean())*np.exp(2j*np.pi*(x+yy)/(18*2**.5))).sum()
      ph.append(np.angle(v))
    if any(abs(np.angle(np.exp(1j*(q-ph[0]))))>.35 for q in ph): out.append(f'кол{ci+1}: смуги зебри не продовжуються через лінію')
    # вміст кожної півгодини
    ch=lambda R,q: any(x[1]+2<q<x[3]-2 for x in R)
    for k in range(24):
      q=(y(k)+y(k+1))/2; red=n[k]=='1'; zeb=o[k]=='1' and not red
      if ch(c['blk'],q)!=red: out.append(f'кол{ci+1}: півгодина {k}: червоний блок {"відсутній" if red else "зайвий"}')
      if ch(c['rm'],q)!=zeb: out.append(f'кол{ci+1}: півгодина {k}: зебра {"відсутня" if zeb else "зайва"}')
      lp=np.median(a[int(q)-4:int(q)+5,xl-22:xl-12].reshape(-1,3).astype(int),0)  # поле «Час» праворуч від цифр: червоне лише там, де є відключення
      if bool(lp[0]-lp[1]>30)!=red: out.append(f'кол{ci+1}: півгодина {k}: година {"не підсвічена" if red else "підсвічена зайво"}')
      px=a[int(q),xl+6:xl+14]
      if bool((isred(px)).mean()>.8)!=red: out.append(f'кол{ci+1}: півгодина {k}: колір на картинці не відповідає графіку')
    # край червоного блоку на своєму часі
    k=0; B=sorted(c['blk'],key=lambda x:x[1]); i=0
    while k<24:
      if n[k]!='1': k+=1; continue
      j=k
      while j<24 and n[j]=='1': j+=1
      if i<len(B) and k and abs(B[i][1]-y(k))>3.6 or i<len(B) and j<24 and abs(B[i][3]-y(j))>3.6: out.append(f'кол{ci+1}: червоний блок зміщений')
      i+=1; k=j
    if i!=len(B): out.append(f'кол{ci+1}: червоних блоків {len(B)}, має бути {i}')
  return out
