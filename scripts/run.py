"""Rebuild the reports from four CSVs. Run from any directory."""
from pathlib import Path
import json
import sqlite3
import pandas as pd

root = Path(__file__).resolve().parents[1]
raw = root/'data/raw'
reports = root/'reports'
db = sqlite3.connect(':memory:')
sql = ['-- MySQL 8: use a new schema. Existing tables will stop this import.',
       'CREATE DATABASE IF NOT EXISTS workforce_demo;', 'USE workforce_demo;']
tables = {}
for name in ['queues','agents','callers','calls']:
    t = pd.read_csv(raw/f'{name}.csv')
    assert t.id.is_unique and t.id.notna().all()
    if name == 'calls':
        t['agent_id'] = t.agent_id.astype('Int64')
        t['resolved_first_contact'] = t.resolved_first_contact.astype('Int64')
    tables[name] = t
    t.to_sql(name,db,index=False)
    columns = []
    for col,kind in t.dtypes.items():
        typ = 'DATETIME' if col=='started_at' else ('INT' if kind.kind in 'iu' else 'DOUBLE' if kind.kind=='f' else 'VARCHAR(120)')
        columns.append(f'`{col}` {typ}' + (' PRIMARY KEY' if col=='id' else ''))
    if name=='calls':
        for key in ['queue','caller','agent']:
            columns.append(f'FOREIGN KEY ({key}_id) REFERENCES {key}s(id)')
    sql.append(f'CREATE TABLE {name} (' + ',\n'.join(columns)+');')
inserts = list(db.iterdump())
for table in tables:
    sql.extend(s for s in inserts if s.startswith(f'INSERT INTO "{table}"'))
(root/'sql/01_import.sql').write_text('\n'.join(sql).replace('"','`')+'\n')

# Preserve abandoned calls when no agent was assigned.
d = tables['calls'].copy()
answered = d.status.eq('answered')
assert d.status.isin(['answered','abandoned']).all()
for col in ['agent_id','wait_seconds','handle_seconds','resolved_first_contact']:
    assert d[col].notna().equals(answered), col
assert d.abandon_after_seconds.notna().equals(~answered)
for key in ['queue','agent','caller']:
    dim = tables[key+'s'].rename(columns={'id':key+'_id'})
    d = d.merge(dim,how='left',on=key+'_id',validate='many_to_one',indicator=True)
    assert (d._merge.eq('both') | d[key+'_id'].isna()).all()
    d = d.drop(columns='_merge')
assert len(d)==len(tables['calls'])
d['started_at']=pd.to_datetime(d.started_at,errors='raise')
assert d.started_at.notna().all()
d['date']=d.started_at.dt.strftime('%Y-%m-%d')
d['hour']=d.started_at.dt.hour
d['interval']=d.started_at.dt.floor('30min')
d['agent']=d.first_name+' '+d.last_name+' #'+d.agent_id.astype('string')
d['answered']=d.status.eq('answered').astype(int)
d['abandoned']=1-d.answered
d['within_target']=(d.wait_seconds<=d.sla_seconds).astype(int)
d['late']=d.answered-d.within_target
d=d.sort_values('started_at')
d.to_csv(root/'data/processed/call_detail.csv',index=False)

def summary(keys):
    x=d.groupby(keys).agg(Offered=('id','size'),Answered=('answered','sum'),
        Abandoned=('abandoned','sum'),Late=('late','sum'),Target=('within_target','mean'),
        ASA=('wait_seconds','mean'),AHT=('handle_seconds','mean'),FCR=('resolved_first_contact','mean'))
    x['Abandon rate']=x.Abandoned/x.Offered
    return x.reset_index()

q=summary('queue_name')
print(q.to_string(index=False))
print(summary('sla_seconds'))
# Cross-check Pandas against SQL computed directly from the source tables.
test=pd.read_sql((root/'sql/02_analysis.sql').read_text().split(';')[0],db)
pd.testing.assert_frame_equal(q,test,check_dtype=False,rtol=1e-8)
agent=d[d.answered==1].groupby(['team','agent']).agg(Handled=('id','size'),AHT=('handle_seconds','mean'),FCR=('resolved_first_contact','mean')).reset_index()
tabs={'Overview':summary('sla_seconds'),'Queues':q,'Daily':summary('date'),'Hourly':summary(['date','hour']),
      'Half hour':summary(['interval','queue_name']),'Agents':agent,'Call log':d}
with pd.ExcelWriter(reports/'Operations.xlsx',engine='xlsxwriter') as out:
    book=out.book
    title=book.add_format(dict(bg_color='#142C43',font_color='white',bold=True,font_size=15,valign='vcenter'))
    note=book.add_format(dict(font_color='#165F65',italic=True))
    for label,t in tabs.items():
        t.to_excel(out,sheet_name=label,index=False,startrow=3,header=False)
        ws=out.sheets[label]
        ws.hide_gridlines(2)
        ws.freeze_panes(3,1)
        ws.set_row(0,33)
        ws.merge_range('A1:E1','  Contact centre   /   '+label,title)
        ws.merge_range('A2:J2','Synthetic data   •   '+d.date.min()+' to '+d.date.max()+'   •   Durations in seconds. Blank means unavailable.',note)
        ws.add_table(2,0,len(t)+2,len(t.columns)-1,{'columns':[{'header':v} for v in t.columns],'style':'Table Style Medium 2'})
        for i,v in enumerate(t.columns):
            fmt='0.0%' if v in ['Target','FCR','Abandon rate'] else '0.00' if v in ['ASA','AHT'] else 'General'
            ws.set_column(i,i,max(16,len(v)+4,30 if v in ['agent','queue_name','interval','started_at'] else 0),book.add_format({'num_format':fmt}))
        if label=='Overview':
            for i,line in enumerate(['Target = calls answered within queue threshold / all offered. Late = answered after threshold.',
              'ASA = average wait to answer. AHT = average handle time. FCR = first-contact resolution rate.',
              'ASA, AHT and FCR use answered calls only. Hourly and daily totals use arrival time.',
              'Compare late call counts with target rates before prioritising a queue.'],6):
                ws.merge_range(i,0,i,9,line,note)
            chart=book.add_chart({'type':'bar','subtype':'stacked'})
            for j,color in [(2,'#09827D'),(3,'#DD713D')]:
                chart.add_series({'name':['Queues',2,j],'categories':['Queues',3,0,len(q)+2,0],'values':['Queues',3,j,len(q)+2,j],'fill':{'color':color}})
            chart.set_title({'name':'Call outcomes by queue'})
            chart.set_size({'width':780,'height':300})
            ws.insert_chart('A12',chart)

cols=['date','hour','queue_name','answered','within_target','wait_seconds','handle_seconds','resolved_first_contact']
data=d[cols].to_json(orient='values',force_ascii=True)
html=(root/'dashboard/template.html').read_text()
(root/'dashboard/QueueReview.html').write_text(html.replace('DATA_ROWS',data.replace('<','\\u003c')))
