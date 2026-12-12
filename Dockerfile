FROM python:3.12-slim
RUN pip install --no-cache-dir paho-mqtt==2.1.0
COPY seplos_mqtt.py /app/seplos_mqtt.py
USER 65534:20
CMD ["python3", "-u", "/app/seplos_mqtt.py"]
