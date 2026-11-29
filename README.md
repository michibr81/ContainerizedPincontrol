# ContainerizedPincontrol

This project aims to get the RaspBerryPi pin control python 
library [RPi.GPIO](https://pypi.org/project/RPi.GPIO/) running 
in a docker container.

The implementation [gpioByJson.py](gpioByJson.py) abstracts the control 
of raspberry pi pins by an configuration.json 
file (see [shutterConfiguration.json](shutterConfiguration.json)) 
which maps commands to pin-control advices.

The logic in [gpioByMQTT.py](gpioByMQTT.py) is responsible for 
connecting to mqtt and calling methods from [gpioByJson.py](gpioByJson.py)
by inserting the mqtt-message payload.

## Configuration

### Dockerfile

The used image is based on `python`. 
The [Dockerfile](Dockerfile) provides the settings needed for different environments.

The line

```dockerfile
CMD python3 /home/gpioByMQTT.py -d False -p "MBR/automation/shutters" -j "shutterConfiguration.json"
```

runs [gpioByMQTT.py](gpioByMQTT.py) given a specific topic and conifguration. 


Look at the `import argparse....` in [gpioByMQTT.py](gpioByMQTT.py) 
for mor Settings


### [docker-compose.yml](docker-compose.yml)

For ensuring availability of the host-raspberrypi pins 
its neccessary to give privileged access:

For secure access to mqtt-password an docker-compose secret is used. 

### GPIO in a non-privileged container (Pi Zero/2/3/4)

`RPi.GPIO` checks the board at *import* time: it 
reads `/proc/device-tree/system/linux,revision`, and if that 
is unavailable (in non-privileged containers `/sys/firmware` 
is masked, and `/proc/device-tree` symlinks into it) 
it falls back to the `Hardware : BCMxxxx` line in `/proc/cpuinfo`. 
If the running kernel does not expose that line, 
the import fails with `RuntimeError: This module can only be run on a Raspberry Pi!`.

To run without `privileged: true` is to provide an cpuinfo file 
cretad on the specific raspberry pi and mount it into the container:

```yaml
    devices:
      - /dev/gpiomem
    volumes:
      - ./rpi-cpuinfo:/proc/cpuinfo:ro
```

Regenerate `rpi-cpuinfo` on the Pi to match the actual board:

```bash
rev=$(od -An -tx1 /proc/device-tree/system/linux,revision | tr -d ' \n'); rev=${rev#00}
hw=$(tr '\0' '\n' < /proc/device-tree/compatible | grep -o 'bcm[0-9]\{4\}' | head -1 | tr 'a-z' 'A-Z')
printf 'Hardware\t: %s\nRevision\t: %s\nModel\t\t: %s\n' "$hw" "$rev" "$(cat /proc/device-tree/model)" > rpi-cpuinfo
```


### Networking

The `pincontrol` service joins the external network `mqtt_network` 
so Docker's DNS can resolve the existing `mqtt-broker` container.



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
mosquitto_pub --h "MBraspi4" -p 1883 -u "pincontrol" -P "$(cat ~/sec/mqtt_pincontrol_pw)" -t "MBR/automation/shutters" -m "OfficeShutterHalfUp"
```

## Sources
- <https://stackoverflow.com/questions/53094979/how-to-enable-wiringpi-gpio-control-inside-a-docker-container>
- <https://stackoverflow.com/questions/30059784/docker-access-to-raspberry-pi-gpio-pins>
- <https://docs.docker.com/compose/use-secrets/>