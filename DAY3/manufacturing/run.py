import logging
import pandas as pd
from prepare import ROOT
from clean import clean,validate
from analysis import analyze
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s',handlers=[logging.FileHandler(ROOT/'pipeline.log'),logging.StreamHandler()])
def main():
    try:
        raw=pd.read_csv(ROOT/'manufacturing_raw_dataset.csv'); logging.info('Loaded %s',raw.shape)
        print(raw.head(10),raw.tail(10),raw.shape,raw.columns.tolist(),raw.dtypes,raw.describe(include='all'),raw.duplicated().sum(),raw.isna().sum(),sep='\n')
        for c in raw.select_dtypes(include='object'): print(c,raw[c].unique())
        d=clean(raw); validate(d); d.to_csv(ROOT/'manufacturing_cleaned_dataset.csv',index=False)
        pd.DataFrame({'raw':[len(raw),raw.shape[1],raw.duplicated().sum(),raw.isna().sum().sum()],'clean':[len(d),d.shape[1],d.duplicated().sum(),d.isna().sum().sum()]},index=['rows','columns','duplicates','null_cells']).to_csv(ROOT/'quality_comparison.csv')
        analyze(d); logging.info('Completed %s',d.shape)
    except Exception: logging.exception('Pipeline failed'); raise
if __name__=='__main__': main()
