import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from prepare import ROOT
from clean import RANGES

def analyze(d):
    a=d.copy(); a['power_w']=a.torque_nm*a.rotational_speed_rpm*2*np.pi/60
    a['shift']=a.inspection_timestamp.dt.hour.apply(lambda h:'A' if h<8 else 'B' if h<16 else 'C')
    a['quality_variant']=a.type.map({'L':'Low','M':'Medium','H':'High'})
    a['status']=a.machine_failure.astype(str).replace({'0':'Normal','1':'Failure'})
    a['wear_rank']=a.tool_wear_min.rank(ascending=False,method='dense')
    a=a.sort_values('inspection_timestamp'); a['cumulative_failures']=a.machine_failure.cumsum()
    lookup=pd.DataFrame({'type':['L','M','H'],'variant_description':['Low','Medium','High']}); a=a.merge(lookup,on='type',validate='many_to_one')
    g=a.groupby('type'); reports={'sorted_wear':a.sort_values('tool_wear_min',ascending=False),'high_wear':a[a.tool_wear_min>=200],'by_type':g.agg(observations=('udi','count'),failures=('machine_failure','sum'),failure_rate=('machine_failure','mean'),mean_torque=('torque_nm','mean'),median_wear=('tool_wear_min','median'),min_rpm=('rotational_speed_rpm','min'),max_rpm=('rotational_speed_rpm','max')).reset_index(),'counts':a.type.value_counts(),'pivot':pd.pivot_table(a,index='type',columns='shift',values='machine_failure',aggfunc='mean'),'crosstab':pd.crosstab(a.type,a.status),'daily':a.set_index('inspection_timestamp').resample('D').machine_failure.agg(['sum','count','mean']),'monthly':a.set_index('inspection_timestamp').resample('MS').machine_failure.agg(['sum','count','mean']),'shift':a.groupby('shift').machine_failure.agg(['sum','count','mean']),'failure_modes':a[['twf','hdf','pwf','osf','rnf']].sum(),'analytical':a.set_index('udi').reset_index()}
    out=ROOT/'reports'; out.mkdir(exist_ok=True)
    for k,v in reports.items(): v.to_csv(out/f'{k}.csv')
    plots=ROOT/'plots'; plots.mkdir(exist_ok=True)
    def chart(name,fn):
        fig,ax=plt.subplots(figsize=(8,5)); fn(ax); ax.set_title(name.replace('_',' ').title()); fig.tight_layout(); fig.savefig(plots/f'{name}.png',dpi=140); plt.close(fig)
    chart('torque_histogram',lambda ax:ax.hist(a.torque_nm,bins=20))
    chart('wear_box',lambda ax:ax.boxplot(a.tool_wear_min))
    chart('torque_density',lambda ax:sns.kdeplot(data=a,x='torque_nm',ax=ax,color='C0'))
    chart('variant_count',lambda ax:sns.countplot(data=a,x='type',ax=ax))
    chart('failure_modes',lambda ax:reports['failure_modes'].plot.bar(ax=ax))
    chart('variant_share',lambda ax:a.type.value_counts().plot.pie(ax=ax,autopct='%1.1f%%'))
    chart('speed_torque',lambda ax:ax.scatter(a.rotational_speed_rpm,a.torque_nm,alpha=.5))
    chart('daily_failures',lambda ax:reports['daily']['sum'].plot(ax=ax))
    chart('failure_rate_by_variant',lambda ax:g.machine_failure.mean().mul(100).plot.bar(ax=ax,ylabel='Failure rate (%)'))
    chart('torque_by_variant',lambda ax:sns.boxplot(data=a,x='type',y='torque_nm',ax=ax))
    chart('wear_by_variant',lambda ax:sns.violinplot(data=a,x='type',y='tool_wear_min',ax=ax))
    chart('speed_torque_regression',lambda ax:sns.regplot(data=a,x='rotational_speed_rpm',y='torque_nm',ax=ax))
    chart('correlation',lambda ax:sns.heatmap(a[list(RANGES)].corr(),annot=True,ax=ax))
    chart('stacked_status',lambda ax:reports['crosstab'].plot.bar(stacked=True,ax=ax))
    chart('bubble',lambda ax:ax.scatter(a.rotational_speed_rpm,a.torque_nm,s=10+a.tool_wear_min/2,c=a.machine_failure,alpha=.5))
    chart('grouped_shift_variant',lambda ax:reports['pivot'].mul(100).plot.bar(ax=ax,ylabel='Failure rate (%)'))
    p=sns.pairplot(a[['torque_nm','rotational_speed_rpm','tool_wear_min','type']],hue='type',diag_kind='hist'); p.savefig(plots/'pairplot.png'); plt.close('all')
    return reports
