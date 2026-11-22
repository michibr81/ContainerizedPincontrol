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

runs [gpioByMQTT.py](gpioByMQTT.py) given a specific topic and conifguration. MQTT-Settings are left default. 

```py
    parser.add_argument('-S','--SERVER', metavar='Name or IP', required=False, default="0.0.0.0",help='the mqtt server to publish')
    parser.add_argument('-P','--PORT', metavar='Port', required=False,default=1883, help='the port to publish to')
    parser.add_argument('-p','--path', metavar='path', required=True, help='the mqttt path to publish')
    parser.add_argument('-d','--dryrun', metavar='True or False', required=False, default=True, help='set to False to run in production mode')
    parser.add_argument('-j','--jsonconfig', metavar='CONFIGFILE', required=True, default=True, help='the path to the pin configuration file')
    parser.add_argument('-u','--user', metavar='USERNAME', required=False, default='', help='the name of the mqtt user')
    parser.add_argument('-pw','--password', metavar='PASSWORDFILE', required=False, default='', help='the path to the mqtt passsword file') 
```

> It's mandatory to build the image directly on Raspberry Pi to ensure it is working on that architecture. The build command itself can be performed as usually in the folder where the Dockerfile is located.


### [docker-compose.yml]()

For ensuring availability of the host-raspberrypi pins 
its neccessary to give privileged access:

```yaml
volumes:
     - /dev/gpiomem
    privileged: true
```
For secure access to mqtt-password an docker-compose secret is used. 

## Sources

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
- <https://docs.docker.com/compose/use-secrets/>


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