from airflow import DAG
from airflow.operators.bash import BashOperator
from datetime import datetime,timedelta,timezone
with DAG("edtech46",start_date=datetime(2025,1,1,tzinfo=timezone.utc),schedule="0 22 * * 0",catchup=False,max_active_runs=1,default_args={"retries":2,"retry_delay":timedelta(minutes=2)}) as dag:
    prev=None
    for name,cmd in [('bronze','python pipeline.py collect'),('profile','python pipeline.py profile'),('silver','python pipeline.py clean'),('embed','python pipeline.py embed'),('gold','dbt build --profiles-dir . --threads 1'),('permissions','python pipeline.py verify')]:
        task=BashOperator(task_id=name,bash_command='set -e; cd /opt/airflow/project; source /home/airflow/analytics/bin/activate; '+cmd)
        if prev: prev >> task
        prev=task
