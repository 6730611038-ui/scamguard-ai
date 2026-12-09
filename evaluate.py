import os, time, json
from pathlib import Path
import pandas as pd
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
from app import analyze, MODEL

def run():
    data=pd.read_csv('dataset.csv'); path=Path('predictions.csv')
    old=pd.read_csv(path).to_dict('records') if path.exists() else []
    rows=[r for r in old if r['model']==MODEL and r['status']=='ok']; done={(r['id'],r['mode']) for r in rows}
    for mode in ('Zero-shot','Few-shot'):
        for r in data.itertuples(index=False):
            if (r.id,mode) in done: continue
            start=time.monotonic(); record=dict(id=r.id,mode=mode,model=MODEL,expected=r.label,predicted='',status='error',reason='',evidence='',advice='')
            try:
                answer=analyze(r.message,mode); record.update(predicted=answer['risk'],status='ok',reason=answer['reason'],evidence=json.dumps(answer['evidence'],ensure_ascii=False),advice=answer['advice'])
            except Exception as e: record['reason']=type(e).__name__
            record['seconds']=round(time.monotonic()-start,3); rows.append(record); pd.DataFrame(rows).to_csv(path,index=False)
            print(mode,r.id,record['status']); time.sleep(4)
            if record['status']=='error':
                print('หยุดเพื่อให้ตรวจ API/โควตา แล้วรันใหม่เพื่อทำต่อ'); return summarize(data,pd.DataFrame(rows))
    return summarize(data,pd.DataFrame(rows))
def summarize(data,df):
    labels=['low','medium','high']; result=[]
    for mode in ('Zero-shot','Few-shot'):
        a=df[(df['mode']==mode)&(df.status=='ok')].drop_duplicates('id',keep='last'); n=len(a)
        if n:
            p,r,f,_=precision_recall_fscore_support(a.expected,a.predicted,labels=labels,average='macro',zero_division=0)
            result.append(dict(mode=mode,n=n,total=len(data),accuracy=accuracy_score(a.expected,a.predicted),precision=p,recall=r,f1=f,mean_seconds=a.seconds.mean(),matrix=confusion_matrix(a.expected,a.predicted,labels=labels).tolist()))
        else: result.append(dict(mode=mode,n=0,total=len(data)))
    Path('metrics.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(result,indent=2)); return result
if __name__=='__main__': run()
