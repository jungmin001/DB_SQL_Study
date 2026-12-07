from DebugHelper import *
from ctypes import *
import pymysql
import socket
import time
import threading

# structure data type declaration and initialization
class machinedata(Structure):
    _fields_ = [
        ("t_bool",  c_bool),     # bool   1byte
        ("t_uint8", c_uint8),    # uint8  1byte
        ("t_cpd",   c_char * 2), # char   2byte padding
        ("t_short", c_short),    # short  2byte
        ("t_spd",   c_short),    # short  2byte padding
        ("t_int",   c_int),      # int    4byte
        ("t_float", c_float),    # float  4byte
        ("t_double",c_double)    # double 8byte
        ]


HOST = "0.0.0.0"    # IP declaration and initialization
PORT = 1111         # Port declaration and initialization

server = None       # server variable declaration and initialization
e_location = None   # error location variable
conn = None         # DB connection location

print_lock = threading.Lock()   # console output lock


# client thread function
def handle_client(cli, addr):

    conn = None
    e_location = None

    try:
        e_location = "DB"                           # current step
        conn = pymysql.connect(                     # DB connection
            host = "127.0.0.1",                     # IP address
            port = 3306,                            # Port number
            user = "root",                          # user name
            password = "0842",                      # password
            database = "testdb4",                   # database name
            read_timeout = None,                    # reading timeout
            write_timeout = None                    # data usage limit for connecting
        )

        while True:

            if cli is None:
                log("cli is None!!", color.red)     # client is None check
                break

            if conn is None:
                log("conn is None!!", color.red)    # DB connection is None check
                break

            e_location = "Receive Data"             # current step
            data = bytearray()                      # receive buffer initialization

            # receive complete structure data
            while len(data) < sizeof(machinedata):
                chunk = cli.recv(sizeof(machinedata) - len(data))

                if not chunk:                      # client disconnected
                    break

                data.extend(chunk)

            if len(data) != sizeof(machinedata):
                break

            e_location = "Convert Data"             # current step
            machine = machinedata.from_buffer_copy(data)

            data_type = (                           # data type tuple for DB insertion
                machine.t_bool,
                machine.t_uint8,
                machine.t_short,
                machine.t_int,
                machine.t_float,
                machine.t_double
            )

            e_location = "Insert Data"              # current step
            with conn.cursor() as cur:              # insert data into DB
                cur.execute("""
                            INSERT INTO machine_data (
                                type_bool,
                                type_uint8,
                                type_int16,
                                type_int,
                                type_float,
                                type_double
                            )
                            VALUES (%s, %s, %s, %s, %s, %s);""",
                            data_type)
                conn.commit()

            e_location = "Show data"                # current step
            with conn.cursor() as cur:              # select the last inserted data from DB
                cur.execute("SELECT * FROM machine_data WHERE id = LAST_INSERT_ID();")
                result = cur.fetchall()

            # prevent console output from overlapping
            with print_lock:

                e_location = "Time sort"            # current step
                for row in result:
                    created_at = row[0].strftime("%Y-%m-%d %H:%M:%S")

                    print(f"\nClient : {addr}")
                    print(f"Thread : {threading.current_thread().name}")
                    print(created_at, *row[1:])

                    e_location = "bit"              # current step
                    bit = machine.t_uint8           # uint8 value

                    print("________________\n|", end = "")
                    for i in range(7, -1, -1):      # print bit representation
                        j = 1 << i
                        print(f"{'1' if bit & j else '0'}", end = "|")
                    print(f" : {bit}\n￣￣￣￣￣￣￣￣")

            time.sleep(1)                           # stop for 1 second

    except Exception as e:                          # error handling
        log(f"{addr} | {e_location}: Error! | error details : {e}", color.red)

    finally:
        if cli is not None:                         # close the client socket
            cli.close()

        if conn is not None:                        # close the DB connection
            conn.close()

        print(f"Client Disconnected : {addr}")


try:
    e_location = "SERVER"                           # current step
    server = socket.socket(socket.AF_INET,           # IPv4
                           socket.SOCK_STREAM)       # TCP

    server.bind((HOST, PORT))                        # server binding
    server.listen()

    e_location = "DB"                               # current step
    conn = pymysql.connect(                         # DB connection
        host = "127.0.0.1",                         # IP address
        port = 3306,                                # Port number
        user = "root",                              # user name
        password = "0842",                          # password
        database = "testdb4"                        # database name
    )

    e_location = "Create Table"                     # current step
    with conn.cursor() as cur:                      # create table if not exists
        cur.execute("""
                    CREATE TABLE IF NOT EXISTS machine_data (
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                        type_bool BOOLEAN,
                        type_uint8 TINYINT UNSIGNED,
                        type_int16 SMALLINT,
                        type_int INT,
                        type_float FLOAT,
                        type_double DOUBLE
                    );""")
        conn.commit()

    e_location = "Table add Column"                 # current step
    with conn.cursor() as cur:                      # add column if not exists
        cur.execute("""
                    ALTER TABLE machine_data
                        ADD COLUMN IF NOT EXISTS type_bool BOOLEAN,
                        ADD COLUMN IF NOT EXISTS type_uint8 TINYINT UNSIGNED,
                        ADD COLUMN IF NOT EXISTS type_int16 SMALLINT,
                        ADD COLUMN IF NOT EXISTS type_int INT,
                        ADD COLUMN IF NOT EXISTS type_float FLOAT,
                        ADD COLUMN IF NOT EXISTS type_double DOUBLE;""")
        conn.commit()

    conn.close()                                    # close initialization DB connection
    conn = None

    print("Server Started")

    while True:

        e_location = "Accept Client"                # current step
        cli, addr = server.accept()                 # client connection acceptance

        print(f"Client Connected : {addr}")

        e_location = "Create Thread"                # current step

        thread = threading.Thread(                  # create client thread
            target = handle_client,                 # thread function
            args = (cli, addr),                     # function arguments
            daemon = True                           # daemon thread
        )

        thread.start()                              # start client thread

except KeyboardInterrupt:
    print("\nServer Shutdown")

except Exception as e:                              # error handling
    log(f"{e_location}: Error! | error details : {e}", color.red)

finally:
    if server is not None:                          # close the server socket
        server.close()

    if conn is not None:                            # close the DB connection
        conn.close()