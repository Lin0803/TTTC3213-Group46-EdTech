import os,streamlit as st,pandas as pd
from sqlalchemy import create_engine
st.set_page_config(page_title='Group 46 | Review queue',layout='wide')
st.title('Which enrolments need review?')
db=create_engine('postgresql://viewer46:'+os.environ['VIEW']+'@db/postgres')
try:
    a,p,t=[pd.read_sql('select * from gold.'+n,db) for n in ['review','topics','context']]
except Exception:
    st.info('Waiting for the scheduled build and role grants. Refresh after verify.')
    st.stop()
a=a.sort_values('conflicts',ascending=False)
for col,k in zip(st.columns(4),['enrolments','conflicts','missing_registration','unknown_imd']):
    col.metric(k.replace('_',' ').title(),f'{int(a[k].sum()):,}')
st.write('Review withdrawal mismatches first. Keep unknown values separate. Flags can overlap.')
st.bar_chart(a.set_index('course')[['conflicts','missing_registration']],stack=False)
st.dataframe(a,hide_index=True)
st.subheader('Research for the support team')
st.write('Start with retention for withdrawal review. Use support for follow-up planning.')
tag=st.radio('Topic',['retention','support','other'],horizontal=True)
st.dataframe(p[p.topic==tag].sort_values('score',ascending=False),hide_index=True)
st.caption('Cosine similarity indicates relevance, not intervention effectiveness.')
with st.expander('Malaysia | teacher API sample only'):
    st.write('Different populations and overlapping totals. Do not sum these rows or link them to learners.')
    st.dataframe(t,hide_index=True)
