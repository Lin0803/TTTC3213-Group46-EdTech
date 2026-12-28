import io,os,sys,zipfile,json,re,hmac,hashlib,datetime
from pathlib import Path
import boto3,requests,pandas as pd
from sqlalchemy import create_engine,text
from botocore.exceptions import ClientError
pw=os.environ['PW']
db=create_engine(f'postgresql://postgres:{pw}@db/postgres')
lake=boto3.client('s3',endpoint_url='http://lake:9000',aws_access_key_id='group46',aws_secret_access_key=pw,region_name='us-east-1')
out=Path('evidence')
urls={'oulad.zip':'https://archive.ics.uci.edu/static/public/349/open+university+learning+analytics+dataset.zip',
'teachers.json':'https://api.data.gov.my/data-catalogue?id=teachers_district&limit=100',
'papers.json':'https://api.crossref.org/works?query.title=online+learning+student+retention+support&filter=type:journal-article,until-pub-date:2025-12-31&select=DOI,title&rows=100'}
def check(ok,msg):
    if not ok: raise ValueError(msg)
def collect():
    try: lake.head_bucket(Bucket='bronze')
    except ClientError: lake.create_bucket(Bucket='bronze')
    prefix=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S/')
    manifest={}
    for name,url in urls.items():
        r=requests.get(url,timeout=180)
        r.raise_for_status()
        b=r.content
        lake.put_object(Bucket='bronze',Key=prefix+name,Body=b)
        manifest[name]=dict(key=prefix+name,url=url,size=len(b),sha256=hashlib.sha256(b).hexdigest())
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
def raw(name):
    m=json.loads((out/'manifest.json').read_text())[name]
    b=lake.get_object(Bucket='bronze',Key=m['key'])['Body'].read()
    check(hashlib.sha256(b).hexdigest()==m['sha256'],'bronze changed')
    return b
def token(v):
    return hmac.new(os.environ['SALT'].encode(),str(v).encode(),'sha256').hexdigest()
def prepare(profile):
    z=zipfile.ZipFile(io.BytesIO(raw('oulad.zip')))
    def read(name): return pd.read_csv(z.open(next(n for n in z.namelist() if Path(n).name==name)),na_values=["?"])
    i,r=read('studentInfo.csv'),read('studentRegistration.csv')
    t=pd.DataFrame(json.loads(raw('teachers.json')))
    p=pd.DataFrame(json.loads(raw('papers.json'))['message']['items'])
    keys=['id_student','code_module','code_presentation']
    if profile:
        stats={k:dict(rows=len(a),nulls=a.isna().sum().to_dict(),duplicates=int(a.duplicated(cols).sum())) for k,a,cols in [('info',i,keys),('reg',r,keys),('teachers',t,['date','state','district','stage','sex']),('papers',p,['DOI'])]}
        stats['learners']=i.id_student.nunique()
        (out/'profile.json').write_text(json.dumps(stats,indent=2,default=int))
        print(stats)
        return
    a=i.merge(r,on=keys,how='outer',validate='1:1',indicator=True)
    check(len(a)>0 and a._merge.eq('both').all() and not a[keys].isna().any().any(),'unpaired or missing keys')
    check(a.studied_credits.gt(0).all() and a.final_result.isin(['Pass','Fail','Distinction','Withdrawn']).all(),'invalid credits or result')
    a['course']=a.code_module+'-'+a.code_presentation
    a['learner']=a.id_student.map(token)
    a['missing_imd']=a.imd_band.isna().astype(int)
    a['missing_reg']=a.date_registration.isna().astype(int)
    a['conflict']=(a.final_result.eq('Withdrawn')!=a.date_unregistration.notna()).astype(int)
    q1,q3=a.studied_credits.quantile([.25,.75])
    a['heavy']=(a.studied_credits>q3+1.5*(q3-q1)).astype(int)
    a=a['learner course code_module code_presentation final_result studied_credits missing_imd missing_reg conflict heavy'.split()]
    t=t['date state district stage sex teachers'.split()]
    check(len(t)>0 and not t.isna().any().any() and t.teachers.ge(0).all() and not t.duplicated(list(t.columns[:-1])).any(),'teacher check')
    p=p[['DOI','title']].rename(columns={'DOI':'doi'})
    p.title=p.title.map(lambda x:re.sub(r'<[^>]+>',' ',x[0]).strip() if isinstance(x,list) and x else '')
    p=p.dropna().drop_duplicates('doi')
    p=p[p.title.ne('') & ~p.title.str.contains(r'@|\d[\d -]{8,}\d')]
    check(len(p)>=40,'too few eligible titles')
    pack=Path('private/people.csv')
    u=pd.DataFrame({'token':pd.Series(dtype=str)})
    if pack.exists():
        ids=pd.read_csv(pack,dtype=str,usecols=['person_id']).person_id.str.strip()
        check(len(ids)>0 and ids.notna().all() and ids.ne('').all() and ids.is_unique,'pack ids')
        u=pd.DataFrame({'token':ids.map(lambda x:token('pack:'+x))})
    with db.begin() as c:
        c.exec_driver_sql('create schema if not exists silver; create extension if not exists vector')
        for name,df in [('enrol',a),('teachers',t),('papers',p),('pack',u)]:
            df.to_sql(name,c,schema='silver',index=False,if_exists='replace')
        c.exec_driver_sql('alter table silver.papers add embedding vector(384),add topic text,add score real')
    print(a[['conflict','heavy','missing_reg','missing_imd']].sum(),len(p),len(u))
def embed():
    from sentence_transformers import SentenceTransformer
    model=SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2',device='cpu')
    p=pd.read_sql('select doi,title from silver.papers order by doi',db)
    tags=['retention','support','other']
    v=model.encode(p.title.tolist(),normalize_embeddings=True,batch_size=32)
    s=v@model.encode(['student dropout withdrawal persistence retention','tutoring advising intervention learner support','general online education technology and teaching methods'],normalize_embeddings=True).T
    with db.begin() as c:
        c.execute(text('update silver.papers set embedding=cast(:v as vector),topic=:t,score=:s where doi=:d'),[dict(v=str(x.tolist()),t=tags[y.argmax()],s=float(y.max()),d=d) for x,y,d in zip(v,s,p.doi)])
        check(c.scalar(text('select count(*) from silver.papers where embedding is null'))==0,'missing vectors')
    sample=p.sample(40,random_state=46).assign(label='')
    sample.to_csv(out/'blind.csv',index=False)
def verify():
    view=os.environ['VIEW']
    check(re.fullmatch('[a-f0-9]{48}',view),'viewer password format')
    with db.begin() as c:
        for role in ['viewer46','analyst46']:
            if not c.scalar(text('select count(*) from pg_roles where rolname=:r'),{'r':role}):
                c.exec_driver_sql('create role '+role)
        c.exec_driver_sql(f"""alter role viewer46 login password '{view}';
        revoke all on schema silver,gold from public;
        grant usage on schema gold to analyst46,viewer46;
        grant select on all tables in schema gold to analyst46;
        grant select on gold.review,gold.topics,gold.context to viewer46""")
        for role,table,expected in [('viewer46','gold.review',True),('viewer46','gold.fact_enrol',False),('viewer46','silver.pack',False),('analyst46','gold.fact_enrol',True),('analyst46','silver.enrol',False)]:
            c.exec_driver_sql('set local role '+role)
            c.exec_driver_sql('savepoint probe')
            try:
                c.exec_driver_sql('select 1 from '+table+' limit 1')
                allowed=True
            except Exception as e:
                if getattr(e.orig,'pgcode',None)!='42501': raise
                c.exec_driver_sql('rollback to probe')
                allowed=False
            c.exec_driver_sql('reset role')
            print(role,table,allowed)
            check(allowed==expected,'access mismatch')
    for table in ['review','topics','pack_summary']:
        pd.read_sql('select * from gold.'+table,db).to_csv(out/(table+'.csv'),index=False)
def evaluate():
    x=pd.read_csv('private/labels.csv')
    b=pd.read_csv(out/'blind.csv')
    y=x.merge(b[['doi','title']],on=['doi','title'],validate='1:1').merge(pd.read_sql('select * from gold.topics',db),on=['doi','title'],validate='1:1')
    check(len(x)==len(y)==40 and y.label.isin(['retention','support','other']).all(),'need 40 current labels')
    y.to_csv(out/'scored.csv',index=False)
    print(pd.crosstab(y.label,y.topic),y.label.eq(y.topic).sum(),'/40')
if __name__=='__main__':
    {'collect':collect,'profile':lambda:prepare(True),'clean':lambda:prepare(False),'embed':embed,'verify':verify,'evaluate':evaluate}[sys.argv[1]]()
