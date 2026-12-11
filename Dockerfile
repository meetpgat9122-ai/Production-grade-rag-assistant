FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir numpy scikit-learn joblib pypdf python-dotenv fastapi uvicorn python-multipart
COPY rag/ rag/
COPY api/ api/
COPY data/docs/ data/docs/
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
