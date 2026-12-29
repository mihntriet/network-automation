# Network Automation Lab: OSPF on FRRouting

Configures a three-router OSPF network from one inventory file, then verifies the real router state before saving anything. The whole lab runs in Docker.

**Stack:** FRRouting, OSPF, Python, Netmiko, Jinja2, Docker Compose

> University networking project (team work). The router and automation base images come from the course's `netauto-lab` kit.
> My part: _TODO: write what you did yourself_

## Topology

```mermaid
flowchart TB
  h1["h1 · 10.147.127.10"] --- r1
  h2["h2 · 10.147.127.74"] --- r2
  srv3["srv3 (Nginx) · 10.147.127.138"] --- r3
  r1["R1 · lo 10.147.27.1"] -- "10.47.27.0/29" --- r2["R2 · lo 10.147.27.2"]
  r1 -- "10.47.27.8/29" --- r3["R3 · lo 10.147.27.3"]
  r2 -- "10.47.27.16/29" --- r3
  netauto["netauto · 172.20.27.10"] -. "SSH, management network" .-> r1 & r2 & r3
```

| Network | Subnet | In OSPF area 0 |
| --- | --- | --- |
| Management | 172.20.27.0/24 | No |
| Router links | 10.47.27.0/29, 10.47.27.8/29, 10.47.27.16/29 | Yes |
| LAN1, LAN2, LAN3 | 10.147.127.0/26, .64/26, .128/26 | Yes |
| Loopbacks (router IDs) | 10.147.27.1/32, .2/32, .3/32 | Yes |

## How it works

1. `scripts/inventory.yaml` holds the addresses of each router.
2. `backup.py` saves the running configuration of all routers.
3. `deploy.py` renders the Jinja2 template and applies it over SSH. It also removes loopback addresses and OSPF networks that are no longer in the inventory. `--dry-run` only prints the configuration.
4. `verify.py` compares hostnames, Full OSPF neighbors and OSPF routes with the inventory. `--save` writes the configuration only when every check passes.

## Run it

Requires Docker Engine 28 or later and Docker Compose v2, on a Linux shell (WSL2, Linux or macOS). Run the commands one line at a time, because `docker compose exec` consumes the lines pasted after it.

```bash
read -rsp "NET_PASS: " NET_PASS; echo; export NET_PASS
docker compose up -d --build
docker compose exec netauto python3 scripts/backup.py
docker compose exec netauto python3 scripts/deploy.py --dry-run
docker compose exec netauto python3 scripts/deploy.py
docker compose exec netauto python3 scripts/verify.py --save
```

The last line should be `RESULT: PASS`, before the `[SAVED]` lines. OSPF needs about 40 seconds to converge, and `verify.py` retries while it waits.

`NET_PASS` is a lab password that you choose. It is read from the environment and is not stored in the repository. Set the same value again in each new terminal.

Check the network from a host:

```bash
docker compose exec h1 ping -c 3 10.147.127.74
docker compose exec h1 wget -qO- http://10.147.127.138
docker compose exec h1 traceroute -n 10.147.127.138
```

Stop the lab with `docker compose down`. This removes the containers and the configuration saved inside them.

## Tested scenarios

| Scenario | Result |
| --- | --- |
| First deployment | All 18 checks pass |
| Deploy again without changes | Running configuration on R1 is unchanged |
| R1–R3 link down | Traffic from h1 to srv3 moves to R1 → R2 → R3; `verify.py` reports the missing neighbor |
| Link restored | `verify.py` passes again |
| Wrong LAN in the inventory | `verify.py` fails and does not save; after the fix, the wrong network is removed |
| R1 restarted after saving | Configuration is kept and all checks pass |

To test a link failure, find the interface that has 10.47.27.9 and turn it off:

```bash
docker compose exec r1 ip -br addr
docker compose exec r1 ip link set <interface> down
docker compose exec h1 traceroute -n 10.147.127.138
docker compose exec r1 ip link set <interface> up
```

`tools/ping_co_gio.sh`, `tools/theo_doi_ospf.sh` and `tools/dem_goi_mat.py` record timestamped pings, OSPF neighbors and lost packets during the test.

## Project structure

| Path | Purpose |
| --- | --- |
| `compose.yaml` | 7 containers and 7 networks |
| `router/`, `netauto/` | Router and automation images |
| `scripts/` | Inventory, template, backup, deploy and verify |
| `tools/` | Failure measurement, and scripts for the course's addressing and submission rules |
| `web/` | Test page served by srv3 |

## Limitations

- The routers are FRRouting containers, not physical or Cisco devices.
- The lab covers single-area OSPF. It does not include VLANs, switching, ACLs or OSPF authentication.
- SSH uses a password. SSH keys and host key checking would be needed outside a lab.
