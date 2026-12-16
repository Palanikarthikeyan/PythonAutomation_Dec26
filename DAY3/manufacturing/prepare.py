from pathlib import Path
import pandas as pd
import numpy as np
import urllib.request, zipfile, io
ROOT=Path(__file__).resolve().parent
URL='https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip'
COLS=['udi','product_id','type','air_temperature_k','process_temperature_k','rotational_speed_rpm','torque_nm','tool_wear_min','machine_failure','twf','hdf','pwf','osf','rnf','inspection_timestamp']
HEAD=[' UDI ','Product ID','TYPE!','Air temperature [K]','Process temperature [K]','Rotational speed [rpm]','Torque [Nm]','Tool wear [min]','Machine failure','TWF','HDF','PWF','OSF','RNF','Inspection Date ']
def prepare(source):
    d=pd.read_csv(source).sample(490,random_state=42).sort_values('UDI').reset_index(drop=True)
    d['inspection_timestamp']=pd.date_range('2025-01-01',periods=490,freq='3h').astype(str)
    d.columns=COLS
    d.to_csv(ROOT/'training_baseline.csv',index=False)
    d=d.astype(object)
    for i,c,v in [(0,'type',' low '),(1,'type','M@'),(2,'type','high'),(3,'torque_nm',None),(4,'rotational_speed_rpm','error'),(5,'tool_wear_min',-20),(6,'torque_nm',9999),(7,'air_temperature_k',str(round(float(d.loc[7,'air_temperature_k'])-273.15,2))+' C'),(8,'inspection_timestamp',pd.Timestamp(d.loc[8,'inspection_timestamp']).strftime('%d/%m/%Y %H:%M')),(9,'inspection_timestamp','invalid'),(10,'product_id',' '+str(d.loc[10,'product_id'])+' '),(11,'process_temperature_k',None),(12,'rotational_speed_rpm',str(float(d.loc[12,'rotational_speed_rpm'])/60)+' rps')]:
        # Preserve actual category on corrupted category examples.
        if c=='type': v={'L':' low ','M':'medium','H':'high'}[d.loc[i,c]] if i!=1 else str(d.loc[i,c])+'@'
        d.loc[i,c]=v
    d=pd.concat([d,d.iloc[:10]],ignore_index=True); d.columns=HEAD
    d.to_csv(ROOT/'manufacturing_raw_dataset.csv',index=False)
    return d
if __name__=='__main__':
    p=ROOT/'ai4i2020.csv'
    if not p.exists():
        with urllib.request.urlopen(URL,timeout=60) as r: z=zipfile.ZipFile(io.BytesIO(r.read()))
        p.write_bytes(z.read('ai4i2020.csv'))
    prepare(p)
