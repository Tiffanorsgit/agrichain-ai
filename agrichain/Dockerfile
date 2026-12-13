FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PORT=7860
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Train only if the trained models weren't uploaded with the code
RUN [ -f models/price_model.joblib ] || python train.py
# Hosts like Hugging Face run the app as a non-root user: the SQLite database in data/ must be writable
RUN useradd -m -u 1000 user && chown -R user:user /app
USER user
EXPOSE 7860
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT}
