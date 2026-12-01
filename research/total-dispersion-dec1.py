"""Chronological total-dispersion screen; every margin and winner is preserved.
Fixed candidates selected on Jan15-Feb14 2026; later 2026/2027 confirmation.
Historical participants are optimistic and these years were previously inspected.
"""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
ap=argparse.ArgumentParser();ap.add_argument('--prior',required=True);ap.add_argument('--current',required=True);ap.add_argument('--out',required=True);args=ap.parse_args()
prior=json.load(open(args.prior))['recs'];current=json.load(open(args.current))['recs'];scales=[.85,.925,1.,1.075,1.15];lines=np.arange(190.5,270.6,2.)
def metrics(row,scale):
 hist=row['th'];x=hist['min']+np.arange(len(hist['counts']));p=np.array(hist['counts'],float);p/=p.sum();center=np.dot(x,p)
 half=(scale-1)*(x-center)/2;lo=np.floor(half);frac=half-lo
 a=x+2*lo;b=a+2
 prob=np.sum(p[:,None]*((1-frac[:,None])*(a[:,None]>lines)+frac[:,None]*(b[:,None]>lines)),axis=0)
 y=row['hs']+row['as'];actual=(y>lines).astype(float);q=np.clip(prob,1e-5,1-1e-5)
 ll=np.mean(-actual*np.log(q)-(1-actual)*np.log(1-q));bs=np.mean((q-actual)**2)
 # Exact CRPS of the warped discrete total CDF; no simulated new outcomes.
 support=np.r_[a,b].astype(int);mass=np.r_[p*(1-frac),p*frac];order=np.argsort(support);support=support[order];mass=mass[order]
 crps=np.dot(mass,abs(support-y))-np.sum(mass*support*(2*np.cumsum(mass)-mass-1))
 return np.array([ll,bs,crps])
periods={'selection_2026_jan15_feb14':[r for r in prior if '2026-01-15'<=r['d']<'2026-02-15'],
         'confirmation_2026_feb15_end':[r for r in prior if r['d']>='2026-02-15'],
         'diagnostic_2027':current};out={'scales':scales,'metrics':['fixed_line_log_loss','fixed_line_brier','total_crps'],'periods':{},
 'input_hashes':{p:hashlib.sha256(Path(p).read_bytes()).hexdigest()for p in [args.prior,args.current]}}
for name,rows in periods.items():
 values={s:np.array([metrics(r,s)for r in rows])for s in scales};base=values[1.];report={}
 for scale,v in values.items():
  d=v-base;days=np.array([r['d']for r in rows]);groups=np.array([d[days==day].mean(axis=0)for day in sorted(set(days))])
  report[str(scale)]={'n':len(rows),'metrics':v.mean(axis=0).tolist(),'delta':d.mean(axis=0).tolist(),'day_se':(groups.std(axis=0,ddof=1)/len(groups)**.5).tolist()}
 out['periods'][name]=report
chosen=min(scales,key=lambda s:out['periods']['selection_2026_jan15_feb14'][str(s)]['metrics'][0]);out['selected']=chosen
confirm=out['periods']['confirmation_2026_feb15_end'][str(chosen)];diag=out['periods']['diagnostic_2027'][str(chosen)]
out['promote']=bool(chosen!=1 and confirm['delta'][0]<-1.96*confirm['day_se'][0] and all(v<=0 for v in confirm['delta']) and all(v<=0 for v in diag['delta']))
Path(args.out).write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
