FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --no-binary=SQLAlchemy -r requirements.txt
COPY app ./app
RUN mkdir -p /data
ENV BILL_PREDICTION_DATABASE_URL=sqlite:////data/bill_prediction.db BILL_PREDICTION_DATA_DIR=/data
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
