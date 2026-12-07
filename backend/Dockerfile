FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# Hugging Face Spaces ডিফল্ট পোর্ট 7860 ব্যবহার করে। অন্য জায়গায় PORT চলক দিয়ে বদলানো যায়।
ENV PORT=7860
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT}"]
