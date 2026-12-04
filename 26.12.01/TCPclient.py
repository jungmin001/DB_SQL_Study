from DebugHelper import *
from ctypes import *
import socket
import time
import random

class machine_value(Structure):
    _fields_ = [
        ("t_double", c_double),     # 8 Byte
        ("t_float",  c_float),      # 4 Byte
        ("t_int",    c_int),        # 4 Byte
        ("t_short",  c_short),      # 2 Byte
        ("t_bool",   c_bool),       # 1 Byte
        ("padding",  c_uint8 * 5)   # 5 Byte padding
        ]

HOST = "127.0.0.1"
PORT = 1111

machine = machine_value()
client = None

try:
    step = "SERVER"
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.connect((HOST, PORT))

    step = "전송 준비"
    for i in range(10):
        machine.t_double = random.uniform(0.0, 1000000.0)
        machine.t_float = random.uniform(0.0, 1000.0)
        machine.t_int = random.randint(-21000, 21000)
        machine.t_short = random.randint(-3200, 3200)
        machine.t_bool = random.choice([True, False])

        step = "전송"
        client.sendall(bytes(machine))

        time.sleep(1)

except Exception as e:
    log(f"{step} : Error! {e}", color.red)

finally:
    if client is not None:
        client.close()