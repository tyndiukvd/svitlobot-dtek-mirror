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
    # зебра: пікселі, які змінює зебра, не в смузі 3px від краю клітинки (там зелений контур)
  if zebra_png is not None:
    z=np.asarray(Image.open(zebra_png).convert('RGB')).astype(int)
    ch=np.abs(a-z).max(2)>6
    for ci,c in enumerate(g['cols']):
      bw=c['bw']; ri=c['rad']-bw; ib=c['r'][3]-bw; ir=c['r'][2]-bw
      for (x0,y0,x1,y1) in c['rm']:
        ring=((X>=x0)&(X<x1)&(Y>=y0)&(Y<y1))&~((X>=x0+3)&(X<x1-3)&(Y>=y0+3)&(Y<y1-3))
        n=int((ch&ring).sum())
        if n: out.append(f'кол{ci+1}: зебра заходить на зелений контур ({n} пікс.)')
        if y1>ib-1:
          safe=rounded_inside(X,Y,x0,y0,ir,ib,ri)
          cz=ch&(X>=x0)&(X<x1)&(Y>=y0)&(Y<y1)&~rounded_inside(X,Y,x0+3,y0+3,ir-3,ib-3,max(1,ri-3))
          n=int(cz.sum())
          if n: out.append(f'кол{ci+1}: зебра біля скругленого кута ({n} пікс.)')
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
