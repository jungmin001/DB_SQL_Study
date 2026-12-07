import ctypes
import socket
import random
import time
from DebugHelper import log, color

class machinedata(ctypes.Structure):
    _fields_ = [
        ("type_bool",   ctypes.c_bool),    # 1byte
        ("type_char",   ctypes.c_char),    # 1byte
        ("type_int8",   ctypes.c_int8),    # 1byte
        ("pd_int8",     ctypes.c_int8),    # 1byte padding
        ("type_int16",  ctypes.c_int16),   # 2byte
        ("pd_int16",    ctypes.c_int16),   # 2byte padding
        ("type_int",    ctypes.c_int),     # 4byte
        ("type_float",  ctypes.c_float),   # 4byte
        ("type_double", ctypes.c_double),  # 8byte
    ]

HOST = "127.0.0.1"
PORT = 1234

try:
    log("Try Connecting Server...", color.green)

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.connect((HOST, PORT))

except Exception as e:
    log(f"Server Connecting fail!! {e}", color.red)

else:
    log("Server Connecting Complete!! :D", color.green)

    for i in range(10):
        machine = machinedata()
        if machine is None: break

        machine.type_bool   = random.choice([True, False])
        machine.type_char   = random.choice("ABCDE").encode("utf-8")
        machine.type_int8   = random.randint(-128, 127)
        machine.pd_int8     = 0
        machine.type_int16  = random.randint(-32768, 32767)
        machine.pd_int16    = 0
        machine.type_int    = random.randint(0, 100000)
        machine.type_float  = random.uniform(0.0, 100.0)
        machine.type_double = random.uniform(0.0, 100000.0)

        data = bytes(machine)
        client.sendall(data)

        log(f"DB : Data transmission {i + 1} completed!!", color.teal)
        time.sleep(1)

finally:
    client.close()
    log("Client Shutdown", color.green)