import gpioByJson as gpio
import os
import sys
import paho.mqtt.client as mqtt

MQTT_PATH = ""

# Docker compose secret (see "secrets:" in docker-compose.yml) is mounted here:
MQTT_PASSWORD_SECRET_FILE = "/run/secrets/mqtt_password"

def resolve_password(cli_password):
    '''Resolve the MQTT password.

    Precedence:
      1. -w/--password CLI arg  (literal password, OR path to a file containing it)
      2. MQTT_PASSWORD env var  (same dual meaning)
      3. compose secret file /run/secrets/mqtt_password
    File contents are stripped of trailing whitespace/newlines (mosquitto hashes
    are computed over the stripped password, so keep both sides consistent).
    '''
    for candidate in (cli_password, os.environ.get("MQTT_PASSWORD", "")):
        if not candidate:
            continue
        if os.path.isfile(candidate):
            with open(candidate) as f:
                return f.read().strip()
        return candidate
    try:
        with open(MQTT_PASSWORD_SECRET_FILE) as f:
            return f.read().strip()
    except OSError:
        return ""

def on_connect(client, userdata, connect_flags, reason_code, properties):
    '''
    CONNACK callback (paho CallbackAPIVersion.VERSION2 signature).
    Subscribes on success; on failure prints the reason code
    (5 / "Not authorized" = bad username/password).
    NOTE: compare against 0 for success. For MQTT 3.1.1 brokers paho maps the
    CONNACK error codes to MQTT5 values (e.g. 5 -> 135 "Not authorized"), so
    don't compare reason_code == 5 - match on the name string instead.
    '''
    if reason_code == 0:
        print("Connected (" + str(reason_code) + "), subscribe to path " + MQTT_PATH)
        client.subscribe(MQTT_PATH, 1)
    else:
        name = str(reason_code)
        auth_error = ("Not authorized" in name) or ("Bad user name" in name)
        hint = " (not authorized: check MQTT_USER and the mqtt_password secret)" if auth_error else ""
        print("Connection refused by broker: " + name + hint)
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
    parser.add_argument('-w','--password', metavar='password', required=False, default=None, help='mqtt password or path to a file containing it (else MQTT_PASSWORD env var, else compose secret /run/secrets/mqtt_password)')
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

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "mqtt-gpio-byjson-subscriber")
    if args.user:
        password = resolve_password(args.password)
        client.username_pw_set(args.user, password)
        print("mqtt username and password are set" if password else "WARNING: mqtt username set but password resolved EMPTY")
    client.on_connect = on_connect
    client.on_message = on_message

    print("before connect")
    sys.stdout.flush()

    client.connect(args.SERVER, int(args.PORT))

    client.loop_forever()
