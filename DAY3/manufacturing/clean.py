import pandas as pd
import numpy as np
from prepare import ROOT,COLS,HEAD
RANGES={'air_temperature_k':(250,400),'process_temperature_k':(250,500),'rotational_speed_rpm':(1,10000),'torque_nm':(0,300),'tool_wear_min':(0,1000)}
FLAGS=COLS[8:14]
def clean(raw):
    d=raw.copy(); audit=[]
    def step(name,fn):
        nonlocal d
        before=d.copy(); d=fn(d)
        audit.append({'operation':name,'rows_before':len(before),'rows_after':len(d),'nulls_before':int(before.isna().sum().sum()),'nulls_after':int(d.isna().sum().sum()),'duplicates_before':int(before.duplicated().sum()),'duplicates_after':int(d.duplicated().sum())})
        before.head(15).to_csv(ROOT/f'audit_{len(audit):02}_before.csv',index=False); d.head(15).to_csv(ROOT/f'audit_{len(audit):02}_after.csv',index=False)
    step('Rename headers',lambda x:x.rename(columns=dict(zip(HEAD,COLS))))
    if list(d.columns)!=COLS: raise ValueError('Unexpected schema')
    step('Strip whitespace',lambda x:x.apply(lambda s:s.map(lambda v:v.strip() if isinstance(v,str) else v)))
    step('Remove duplicates',lambda x:x.drop_duplicates().reset_index(drop=True))
    def categories(x):
        x['type']=x.type.str.upper().str.replace(r'[^A-Z]','',regex=True).replace({'LOW':'L','MEDIUM':'M','HIGH':'H'}); return x
    step('Normalize categories',categories)
    def numbers(x):
        for c in RANGES:
            s=x[c].astype(str); n=pd.to_numeric(s.str.replace(r'\s*(C|rps)$','',regex=True),errors='coerce')
            if c=='air_temperature_k': n=n.where(~s.str.endswith(' C'),n+273.15)
            if c=='rotational_speed_rpm': n=n.where(~s.str.endswith(' rps'),n*60)
            x[c]=n
        for c in ['udi']+FLAGS: x[c]=pd.to_numeric(x[c],errors='coerce').astype('Int64')
        return x
    step('Convert numeric types and units',numbers)
    def dates(x):
        s=x.inspection_timestamp; x['inspection_timestamp']=pd.to_datetime(s,format='%Y-%m-%d %H:%M:%S',errors='coerce').fillna(pd.to_datetime(s,format='%d/%m/%Y %H:%M',errors='coerce')); return x
    step('Parse dates',dates)
    def ranges(x):
        for c,(lo,hi) in RANGES.items(): x[c]=x[c].where(x[c].between(lo,hi))
        return x
    step('Reject impossible readings',ranges)
    def impute(x):
        for c in RANGES: x[c]=x[c].fillna(x.groupby('type')[c].transform('median')).fillna(x[c].median())
        # Recover only from known synthetic timestamp schedule, never infer real event times.
        order=x.udi.rank(method='dense').astype(int)-1
        x['inspection_timestamp']=x.inspection_timestamp.fillna(pd.Timestamp('2025-01-01')+pd.to_timedelta(order*3,unit='h')); return x
    step('Impute sensor readings and recover simulated dates',impute)
    out=[]
    for c in RANGES:
        q1,q3=d[c].quantile([.25,.75]); iqr=q3-q1; mask=~d[c].between(q1-1.5*iqr,q3+1.5*iqr)
        out.append(d.loc[mask,['udi',c]].rename(columns={c:'value'}).assign(column=c,lower=q1-1.5*iqr,upper=q3+1.5*iqr))
    pd.concat(out).to_csv(ROOT/'outlier_review.csv',index=False)
    pd.DataFrame(audit).to_csv(ROOT/'cleaning_audit.csv',index=False)
    return d

def validate(d):
    checks={'schema':list(d.columns)==COLS,'unique_id':d.udi.is_unique,'no_duplicates':not d.duplicated().any(),'no_nulls':not d.isna().any().any(),'category':d.type.isin(['L','M','H']).all(),'product_prefix':d.product_id.str[0].eq(d.type).all(),'binary_flags':d[FLAGS].isin([0,1]).all().all(),'ranges':all(d[c].between(*r).all() for c,r in RANGES.items()),'temperature_order':d.process_temperature_k.gt(d.air_temperature_k).all(),'datetime':pd.api.types.is_datetime64_any_dtype(d.inspection_timestamp)}
    pd.Series(checks,name='passed').to_csv(ROOT/'validation.csv');
    if not all(checks.values()): raise ValueError(checks)
    return checks
