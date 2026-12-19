# Runs the app only: it needs the small files in app/, not the 413 MB of logs.
FROM python:3.11-slim
WORKDIR /srv
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
COPY .streamlit/ .streamlit/
EXPOSE 8501
CMD ["streamlit", "run", "app/streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8501"]
