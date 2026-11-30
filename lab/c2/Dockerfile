FROM python:3.11-slim
WORKDIR /
COPY c2.py /c2.py
COPY payload /payload
EXPOSE 81 3778 5001 5002 9999
CMD ["python", "/c2.py"]
