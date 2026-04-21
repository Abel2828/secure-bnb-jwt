# Parto da una versione leggera di Python per non appesantire il sistema
FROM python:3.11-slim
# Dico a Docker di lavorare dentro questa cartella
WORKDIR /code
# Copio il file con le librerie e le installo
COPY ./requirements.txt /code/requirements.txt
RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt
# Ora copio tutto il mio codice vero e proprio
COPY ./app /code/app
# Apro la porta 8000 per far comunicare il server con l'esterno
EXPOSE 8000
# Comando finale: accendo il server web (Uvicorn)
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]