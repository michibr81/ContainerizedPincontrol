import gpioByJson as gpio
import os
import sys
import paho.mqtt.client as mqtt

MQTT_PATH = ""

# Docker compose secret (see "secrets:" in docker-compose.yml) is mounted here:
MQTT_PASSWORD_SECRET_FILE = "/run/secrets/mqtt_password"

def resolve_password(cli_password):
    '''Password precedence: -w CLI arg > MQTT_PASSWORD env var > compose secret file.'''
    if cli_password:
        return cli_password
    env_password = os.environ.get("MQTT_PASSWORD", "")
    if env_password:
        return env_password
    try:
        with open(MQTT_PASSWORD_SECRET_FILE) as f:
            return f.read().strip()
    except OSError:
        return ""

def on_connect(client, userdata, flags, rc):
    '''
    The callback when the client receives a CONNACK response from the server.
    if connection lost and reconnect subscriptions will be renewed.
    '''
    if rc == 0:
        print("Connected with result code 0, subscribe to path " + MQTT_PATH)
        client.subscribe(MQTT_PATH,1)
    else:
        hint = " (5 = not authorized: check MQTT_USER and the mqtt_password secret)" if rc == 5 else ""
        print("Connection refused by broker, result code " + str(rc) + hint)
    sys.stdout.flush()

def on_message(client, userdata, msg):  
    '''
    The callback when a PUBLISH message is received from the server.
    '''
    print(msg.topic+" "+str(msg.payload)) 
    sys.stdout.flush()
    ctrl.controlPinByNameWithLocking(msg.payload.decode('ascii'))

if __name__ == '__main__':

    import argparse

    parser = argparse.ArgumentParser(description='Gpio control by mqtt subscriber')
    parser.add_argument('-S','--SERVER', metavar='Name or IP', required=False, default="0.0.0.0",help='the mqtt server to publish')
    parser.add_argument('-P','--PORT', metavar='Port', required=False,default=1883, help='the port to publish to')
    parser.add_argument('-p','--path', metavar='path', required=True, help='the mqttt path to publish')
    parser.add_argument('-d','--dryrun', metavar='path', required=False, default=True, help='set to False to run in production mode')
    parser.add_argument('-j','--jsonconfig', metavar='path', required=True, default=True, help='the path to the pin configuration file')
    parser.add_argument('-u','--user', metavar='user', required=False, default=os.environ.get("MQTT_USER",""), help='mqtt username (or env var MQTT_USER)')
    parser.add_argument('-w','--password', metavar='password', required=False, default=None, help='mqtt password (else MQTT_PASSWORD env var, else docker compose secret /run/secrets/mqtt_password)')
    args = parser.parse_args()

    print(f"Server {args.SERVER}")
    print(f"Port {args.PORT}")
    print(f"Mqtt Path {args.path}")
    print(f"Dry run {args.dryrun}")
    print(f"Pin configuration file {args.jsonconfig}")
    print(f"Mqtt user {args.user if args.user else '(anonymous)'}")
    sys.stdout.flush()

    MQTT_PATH = args.path

    ctrl = gpio.gpioByJson(dryRun=(args.dryrun == 'True'))
    ctrl.initialize(args.jsonconfig)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1,"mqtt-gpio-byjson-subscriber")
    if args.user:
        client.username_pw_set(args.user, resolve_password(args.password))
    client.on_connect = on_connect
    client.on_message = on_message

    print("before connect")
    sys.stdout.flush()

    if args.password != '' and args.user != '':
        print("mqtt username and password are set")
        sys.stdout.flush()
        with open(args.password, 'r') as file:
            pw = file.read().strip().replace("\n", "")
        client.username_pw_set(args.user,pw)

    client.connect(args.SERVER, args.PORT)

    client.loop_forever()
