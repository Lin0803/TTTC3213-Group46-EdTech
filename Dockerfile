FROM apache/airflow:2.10.5-python3.11
USER airflow
RUN python -m venv /home/airflow/analytics && . /home/airflow/analytics/bin/activate && pip install --no-cache-dir torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir numpy==1.26.4 pandas==2.2.3 sqlalchemy==2.0.38 psycopg2-binary boto3 dbt-postgres==1.9.0 dbt-core==1.9.4 sentence-transformers==3.4.1 transformers==4.48.3 streamlit==1.42.2
RUN mkdir -p /opt/airflow/state
RUN /home/airflow/analytics/bin/pip install --no-cache-dir pyarrow==18.1.0 altair==5.5.0 && /home/airflow/analytics/bin/pip check
