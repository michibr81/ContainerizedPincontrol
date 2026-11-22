# ContainerizedPincontrol

This project aims to get the RaspBerryPi pin control python library [RPi.GPIO](https://pypi.org/project/RPi.GPIO/) running in an Docker Container.

## Configuration

- [Dockerfile](Dockerfile)

The image is based on `python` and the important parts are


```docker
FROM python:3.8

WORKDIR /home

RUN pip install RPi.GPIO
ADD dataReworked.json /home
ADD gpioByJson.py /home
```

The files *dataReworked.json* and *gpioByJson.py* are needed for the pin-actions performed in my case so there is no magic in there. Any other python script using [RPi.GPIO](https://pypi.org/project/RPi.GPIO/) can be added to the image.

### Building image

It's mandatory to build the image directly on Raspberry Pi to ensure it is working on that architecture. The build command itself can be performed as usually in the folder where the Dockerfile is located.

```bash
docker build "." -t pincontrol
```

### Running the container

To ensure access to pincontrol, docker container must be run as follows:

```bash
sudo docker run --device /dev/gpiomem -it pintestimage bash
```
The `-it` parameter just gives bash access in the running container. Other options may be more reasonable for running in production.

### MQTT authentication

If the broker requires authentication (the subscriber logs `result code 5` = not authorized), provide credentials:

- `MQTT_USER` via a `.env` file next to `docker-compose.yml` (see `.env.example`), and
- the password via a **compose secret**: `docker-compose.yml` mounts the host file `/home/michael/sec/mqtt_pincontrol_pw` read-only at `/run/secrets/mqtt_password` in the container.

`gpioByMQTT.py` resolves the password with precedence: `-w` CLI arg > `MQTT_PASSWORD` env var > `/run/secrets/mqtt_password` file.

### Networking

The `pincontrol` service joins the external network `mqtt_network` so Docker's DNS can resolve the existing `mqtt-broker` container (the `-S "mqtt-broker"` argument of `gpioByMQTT.py`). If your broker runs on a different network, adjust the `networks:` section accordingly.

Sources:
- <https://stackoverflow.com/questions/53094979/how-to-enable-wiringpi-gpio-control-inside-a-docker-container>
- <https://stackoverflow.com/questions/30059784/docker-access-to-raspberry-pi-gpio-pins>


## Deployment

```sh
rsync -avz --delete \
  --exclude='.git/' \
  --exclude='.vscode/' \
  --exclude='__pycache__/' \
  --exclude='.env' \
  ./ raspi4:~/pincontrol/
```


## Test

```sh
mosquitto_pub --h "MBraspi4" -p 1883 -u "pincontrol" -P "$(cat /home/michael/sec/mqtt_pincontrol_pw)" -t "MBR/automation/shutters" -m "OfficeShutterHalfDown"
```