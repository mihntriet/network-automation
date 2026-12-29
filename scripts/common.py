"""Phần dùng chung: đọc inventory, sinh cấu hình, mở kết nối SSH."""
import ipaddress
import os
import sys
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoBaseException
from paramiko.ssh_exception import SSHException

HERE = Path(__file__).resolve().parent

# Mất kết nối, sai mật khẩu, hết giờ chờ.
SSH_ERRORS = (NetmikoBaseException, SSHException, OSError)


def load_inventory():
    with open(HERE / "inventory.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def subnet(cidr):
    """10.4.56.9/29 -> 10.4.56.8/29"""
    return str(ipaddress.ip_interface(cidr).network)


def ospf_networks(router):
    """Các mạng chạy OSPF: loopback, LAN và link. Không có mgmt."""
    return ([f"{router['loopback']}/32", subnet(router["lan"])]
            + [subnet(ip) for ip in router["links"].values()])


def render(router):
    env = Environment(loader=FileSystemLoader(HERE / "templates"),
                      undefined=StrictUndefined,
                      trim_blocks=True, lstrip_blocks=True)
    return env.get_template("router.j2").render(
        loopback=router["loopback"], networks=ospf_networks(router))


def connect(inventory, router):
    password = os.environ.get("NET_PASS")
    if not password:
        sys.exit("Thiếu biến môi trường NET_PASS")
    return ConnectHandler(host=router["mgmt"], password=password,
                          conn_timeout=10, **inventory["ssh"])
