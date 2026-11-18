FROM python:3.14-slim

RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /code

COPY requirements.txt . 

RUN python -m pip install --no-cache-dir --upgrade pip

RUN pip install --no-cache-dir \
    torch==2.14.1 \
    --index-url https://download.pytorch.org/whl/cpu

RUN pip install --no-cache-dir -r requirements.txt

RUN python -m pip install --no-cache-dir --upgrade \
    setuptools \
    wheel

COPY app ./app

COPY alembic.ini ./alembic.ini

COPY alembic ./alembic

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]


