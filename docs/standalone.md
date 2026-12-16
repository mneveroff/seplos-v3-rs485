# Run Seplos USB with Docker Compose

Use a checkout of [the USB reader](https://github.com/mneveroff/seplos-v3-rs485) and run the commands from its root.

1. On the Docker host, run `ls -l /dev/serial/by-id/`.
   In [docker-compose.yml](../docker-compose.yml), replace the host path before `:/dev/ttyBMS` with your adapter’s stable path.
   Check the device group with `stat -Lc '%g' /dev/serial/by-id/YOUR_ADAPTER`.
   If it differs from the example’s group 20, set `group_add` to the reported numeric group.
2. Configure MQTT in Home Assistant and create a broker user for the reader.
   From the repository root, create a private configuration file with `cp -n .env.example .env` and `chmod 600 .env`.
3. Edit `.env` and set the broker details and pack count.
   For example, a two-pack stack with addresses 1 and 2 uses the following settings.

```dotenv
MQTT_HOST=broker.example.org
MQTT_PORT=1883
MQTT_USER=seplos
MQTT_PASS=replace-me
PACKS=2
PUBLISH_INTERVAL=10
STALE_AFTER=60
```

4. Run `docker compose up -d --build`, then `docker compose logs --tail=30 seplos_bms`.
   Look for `listening (read-only)`, an MQTT connection and a list like `packs reporting: [1, 2]`.
   The addresses should match the physical stack.
5. Under **Settings → Devices & services → MQTT**, look for **Battery**, **Battery pack 1** and **Battery pack 2**.
   Compare each pack’s charge and voltage with its display.
   [Check the MQTT topics and reporting count](../examples/README.md) if the devices appear without readings.

`PACK_MODEL` changes the displayed model only.
Use one reader per MQTT broker with the current fixed client ID, discovery IDs and `seplos/` topics.

## Restart after unplugging the adapter

If the adapter is unplugged, Docker can't restart the container while the `/dev/serial/by-id/...` path is missing, so it stays down.
`host/` has a udev rule and a systemd unit that restart the container whenever the adapter is plugged in:

```sh
sudo cp host/99-seplos-bms.rules /etc/udev/rules.d/
sudo cp host/seplos-bms-replug.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo udevadm control --reload
```

Edit the vendor/product IDs in the rule if your adapter isn't a CH340 (`1a86:7523`).
