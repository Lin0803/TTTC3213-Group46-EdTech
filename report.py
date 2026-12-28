from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
from pathlib import Path
import os,json,csv
e=Path('evidence')
def rows(n):
    p=e/(n+'.csv')
    return list(csv.DictReader(p.open(encoding='utf8'))) if p.exists() else []
def data(p):return json.loads(p.read_text()) if p.exists() else {}
repo=os.getenv('REPO','Pending private repository URL')
c=Canvas('TTTC3213_Group46_Report.pdf',pagesize=(595,842))
navy='#12334B'
green='#00756D'
def txt(x,y,s,size=11,b=False,color=navy):
    c.setFillColor(color);c.setFont('Helvetica-Bold' if b else 'Helvetica',size);c.drawString(x,y,s)
def page(n,title):
    global y
    if n>1:c.showPage()
    txt(46,790,'TTTC3213    /    DATA ENGINEERING                                      GROUP 46    /    T4',10,True,green)
    txt(46,735,title,24,True)
    txt(46,35,'EDTECH     /     STUDENT SUPPORT                                      GROUP 46      /      0'+str(n),9,True,green)
    y=695
def para(s):
    global y
    for line in simpleSplit(s,'Helvetica',11,500):
        txt(46,y,line);y-=16
    y-=10
    assert y>42,y
def head(s):
    global y
    txt(46,y,s,14,True,green);y-=24
page(1,'Which records need review first?')
head('1   /   Decision for a Malaysian EdTech team')
para('Before using enrolments for student support, which records require verification and which research should staff consult about withdrawal? Analysts need a reliable count per course offering. Support staff need a reading list and a clear boundary on how to use the records.')
para('Start with 102 conflicting withdrawal records out of 32,593 enrolments (0.31%). Resolve these against the source before reporting dropout rates. Keep the 45 missing registration dates out of timing analyses until verified. These queues may overlap.')
para('The figures come from Group 46’s submitted OULAD profiling notebook. The UK sample illustrates a workflow for a Malaysian provider. Its rates cannot estimate local student risk.')
head('2   /   Inputs and permitted use')
para('OULAD  |  ZIP with CSV tables. studentInfo has 32,593 rows and 12 fields. studentRegistration has 32,593 rows and five fields. Together they allow checks across outcomes and dates. Kuzilek, Hlosta and Zdrahal (2015), UCI, CC BY 4.0. https://doi.org/10.24432/C5KK69')
para('Malaysia Ministry of Education  |  JSON API sample of up to 100 teacher records. Staff can inspect district, stage and year coverage. National, state and district totals overlap. No learner join or national estimate is justified. CC BY 4.0. https://data.gov.my/data-catalogue/teachers_district')
para('Crossref  |  Up to 100 JSON works on online learning and retention through 2025. DOI and title metadata replace the proposed Ministry statements because reuse permission was unconfirmed. Research topics guide reading, not policy interpretation. Bibliographic facts are reusable. Abstracts and articles are excluded. https://www.crossref.org/documentation/retrieve-metadata/')
m=data(e/'manifest.json')
para('Raw response sizes in bytes: '+(', '.join(k+' '+str(v['size']) for k,v in m.items()) or 'pending collection.'))
para('Repository: '+repo)
page(2,'From raw files to a review queue')
head('3   /   Architecture')
for j,(a,b) in enumerate([('Public sources','UCI ZIP   /   data.gov.my JSON   /   Crossref JSON'),('MinIO bronze','Original responses, timestamped keys and SHA-256'),('Silver in PostgreSQL','Profile, validate, pseudonymise and flag exceptions'),('MiniLM + pgvector','Store one 384-value vector per eligible title'),('dbt gold','Build and test the star, review totals and topic table'),('Streamlit','Read approved gold tables as viewer46')]):
    c.setFillColor('#E6F3F0');c.roundRect(46,y-24,500,34,5,fill=1,stroke=0)
    txt(56,y-11,a,10,True,green);txt(198,y-11,b,10)
    if j<5:
        c.setStrokeColor(green);c.line(292,y-24,292,y-36);c.line(288,y-32,292,y-36);c.line(296,y-32,292,y-36)
    y-=48
head('4   /   What the profiling found')
para('The one-to-one join matched all 32,593 keys. There are only 28,785 distinct learners. Dropping repeated learner identifiers would lose 3,808 valid enrolments. A missing key, duplicate composite key or unmatched row stops the load.')
para('Of 22,521 absent unregistration dates, 22,428 belong to non-withdrawn outcomes. The remaining 93 are withdrawals without dates. Nine Fail rows have a date. Preserve all outcomes and flag the 93 + 9 discrepancies. Filling every blank would manufacture events.')
para('The deprivation band is missing for 1,111 enrolments (3.41%). Keep a missingness flag and omit the band from gold. A missing registration date is flagged separately. Avoid zero imputation because day zero is a meaningful start date.')
para('Reject non-positive credits. Flag values above Q3 + 1.5 times the interquartile range for review. A large load may be valid. Reject negative teacher counts and duplicate reporting keys. Exclude blank or contact-like titles and stop if fewer than 40 survive.')
page(3,'What each row represents')
head('5   /   Gold star and tests')
para('fact_enrol contains one row per pseudonymous learner, module and presentation. Its enrol_id combines the learner token and course code. The measures are credits and four binary flags for withdrawal conflict, missing registration, missing deprivation band and high load.')
para('Each fact points to one dim_student by learner token, one dim_course by module-presentation and one dim_result by outcome. Each dimension member can serve many facts. The student dimension deliberately carries no demographic attributes.')
para('gold.review groups these flags by offering. gold.topics has one row per DOI. gold.context keeps the API reporting grain of date, state, district, stage and sex. gold.pack_summary checks assigned people separately. Joining these tables to enrolments would multiply counts.')
para('dbt checks fact key uniqueness and completeness, learner and course completeness, three foreign keys, allowed results, course key integrity, DOI integrity and non-null topics. Singular tests reconcile fact and vector counts and compare pack rows with distinct tokens.')
head('6   /   Orchestration and failure handling')
para('Airflow runs edtech46 at 22:00 UTC on Sunday (06:00 Monday in Malaysia). The weekly refresh fits a planning meeting. There is no historical catch-up. One active run protects the shared manifest. Each task retries twice at two-minute intervals.')
para('Collection precedes profiling so the team can inspect the original response after a failure. Validation precedes the silver transaction. Embedding precedes dbt build. The last task grants and probes access. A failed task blocks downstream work. Inspect the failing key or source before retrying.')
para('Extension: GitHub Actions checks Python syntax, the Compose configuration and dbt parsing on pushes and pull requests. These checks do not replace an end-to-end run.')
r=data(Path('target/run_results.json')).get('results',[])
para('dbt test evidence: '+(str(sum(x['status']=='pass' for x in r))+' passed out of '+str(sum(x['unique_id'].startswith('test.') for x in r)) if r else 'pending Codespaces run.'))
page(4,'Research for the support team')
head('7   /   Topic tagging and validation')
para('The Airflow embedding task applies sentence-transformers/all-MiniLM-L6-v2 in batches of 32 to every retained title. It normalises title and topic vectors and chooses the highest cosine similarity. PostgreSQL stores the vector beside its DOI, title, tag and score. A score is not a probability.')
para('Start with retention papers when reviewing withdrawal patterns. Browse support papers when planning follow-up. Other contains broader teaching topics. A title alone cannot establish that an intervention works. Staff should open the DOI and check the population and evidence.')
para('Validation protocol: draw 40 titles without replacement using seed 46 after sorting by DOI. Hide predictions. Label withdrawal or persistence as retention, direct assistance as support and the remainder as other. Resolve overlap in favour of retention. Compare exact matches and inspect errors.')
a=rows('scored')
if len(a)==40 and {(v['doi'],v['topic']) for v in a} <= {(v['doi'],v['topic']) for v in rows('topics')}:
    n=sum(v['label']==v['topic'] for v in a)
    para(f'Human agreement: {n}/40 ({n*2.5:.1f}%). '+next(('Example disagreement: '+v['doi']+' human '+v['label']+', model '+v['topic'] for v in a if v['topic']!=v['label']),'No observed disagreements.'))
else:para('Pending: 40 independent human labels and measured agreement.')
head('Dashboard evidence')
q=rows('review')
if q:
    top=max(q,key=lambda x:int(x['conflicts']))
    para('Gold conflict total: '+str(sum(int(x['conflicts']) for x in q))+'. Highest count: '+top['course']+' ('+top['conflicts']+'). Compare rates before attributing this to course design. Tagged titles: '+str(len(rows('topics')))+'.')
else:para('Pending gold results. Compare the conflict total against the notebook baseline of 102.')
if (e/'dashboard.png').exists():c.drawImage(str(e/'dashboard.png'),46,65,500,y-65,preserveAspectRatio=True,anchor='n')
else:para('Pending live dashboard capture. Check offering totals, topic filters and the separate teacher sample.')
page(5,'Access, safeguards and limitations')
head('8   /   Governance and ethics')
para('The operator manages ingestion and private storage. analyst46 can inspect gold facts. viewer46 can read only review, topics and context. The permissions task attempts actual queries under each role. It expects the viewer to read review but fail on facts and the pack, and the analyst to read facts but fail on silver enrolments.')
para('PDPA-oriented controls include purpose limitation, minimal fields, restricted disclosure and correction before use. HMAC-SHA256 with a private key replaces learner IDs. Tokens remain linkable. Keep the key separate from Git. Remove private extracts and storage volumes after marking under the agreed retention policy.')
para('Use the lecturer’s assigned people pack to demonstrate key protection. Only a pseudonymous key enters silver. Gold exposes counts to analysts. Keep the pack separate because there is no defensible learner join.')
u=rows('pack_summary')
para('Assigned pack records: '+(u[0]['records'] if u and int(u[0]['records']) else 'pending assigned file and rerun.'))
para('UK distance learners may differ from Malaysian students. Missing deprivation information could distort subgroup comparisons. English research titles may underrepresent local practice. Explain flags and topic scores to reviewers and allow correction. No automated student decisions are authorised.')
head('9   /   Next steps')
para('Seek approved local validation data and measure missingness across cohorts before extending the workflow. Cache unchanged title vectors by DOI, text and model version to reduce repeated CPU work. Publish gold through a staged swap so an unsuccessful test cannot expose a partial refresh.')
head('Appendix   /   Proposed responsibilities to verify against commits')
for s in ['LIN XIAOYU   A206852     Airflow, integration and reproducibility','BAI ZIHE   A206705     Public sources, collection and bronze','LI XIAOTONG   A207877     Profiling, silver and validation','WANG DUANDUAN   A207326     Embeddings, gold and dashboard']:txt(46,y,s,10);y-=16
y-=5
para('AI disclosure: ChatGPT assisted with code, report drafting, the architecture diagram and presentation preparation. The team must verify execution, perform human labelling and explain the submitted work. Source materials include the Group 46 proposal, profiling notebook and TTTC3213 lab concepts.')
c.save()
