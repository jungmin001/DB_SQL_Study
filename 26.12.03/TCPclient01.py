from DebugHelper import *
from ctypes import *
import time
import random
import socket

class machinedata(Structure):
    _fields_ = [
        ("t_bool",  c_bool),    # bool   1byte
        ("t_uint8", c_uint8),   # uint8  1byte
        ("t_cpd",   c_char * 2),# char   2byte padding
        ("t_short", c_short),   # short  2byte
        ("t_spd",   c_short),   # short  2byte padding
        ("t_int",   c_int),     # int    4byte
        ("t_float", c_float),   # float  4byte
        ("t_double",c_double)   # double 8byte    
        ]

HOST = "127.0.0.1"              # IP declaration and initialization
PORT = 1111                     # Port declaration and initialization

def main() -> None:             # main function return type None
    e_location = None           # current step        
    machine = machinedata()     # inserted data structure variable initialization

    try:
        client = socket.socket(socket.AF_INET,      # IPv4
                            socket.SOCK_STREAM)     # TCP
        client.connect((HOST, PORT))                # connect to the server

        for i in range(10):
            # generate random data inserted in to the structure
            machine.t_bool      = random.choice([False, True])
            machine.t_uint8     = 1 << i if i < 8 else (0 if i % 2 == 0 else 255)
            machine.t_short     = random.randint(0, 10000)
            machine.t_int       = random.randint(-210000, 210000)
            machine.t_float     = random.uniform(0.0, 1000.0)
            machine.t_double    = random.uniform(0.0, 100000.0)

            client.sendall(bytes(machine))          # send the structure data to the server
            print(machine.t_bool,                   # print the data sent to the server
                machine.t_uint8, 
                machine.t_short, 
                machine.t_int, 
                machine.t_float, 
                machine.t_double)

            time.sleep(1)                           # stop for 1 second


    except Exception as e:                          # error handling
        log(f"{e_location}, : Error | error details : {e}", color.red)

    finally:
        if client is not None:                      # close the client socket
            client.close()

if __name__ == "__main__":
    main()