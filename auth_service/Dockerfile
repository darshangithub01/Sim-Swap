FROM python:3.10-slim

WORKDIR /auth_service

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app/ app/

RUN openssl genrsa -out private_key.pem 2048 \
    && openssl rsa -in private_key.pem -pubout -out public_key.pub

EXPOSE 9000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "9000"]
