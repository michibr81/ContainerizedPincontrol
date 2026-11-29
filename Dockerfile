# 3.12 supported until Oct 2028
FROM python:3.12-slim

# On current Debian (trixie) gcc  *recommends* libc6-dev but its needed to run the compiled RPi.GPIO module
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev && rm -rf /var/lib/apt/lists/*

WORKDIR /home

RUN pip install --no-cache-dir "RPi.GPIO==0.7.1"
# paho-mqtt 2.x is required for CallbackAPIVersion.VERSION2 (VERSION1 is deprecated)
RUN pip install --no-cache-dir "paho-mqtt>=2.0,<3"

ADD shutterConfiguration.json /home
ADD gpioByMQTT.py /home
ADD gpioByJson.py /home

CMD ["python3", "/home/gpioByMQTT.py", "-d", "False", "-S", "mqtt-broker", "-p", "MBR/automation/shutters", "-j", "shutterConfiguration.json"]
