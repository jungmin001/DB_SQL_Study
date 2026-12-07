import ctypes # from ctypes import *
import socket
import time
import pymysql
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
# int8 -> short
HOST = "0.0.0.0"
PORT = 1234

def query_command(conn, command, is_method = None, params = None):
    if is_method is None:
        is_method = "SELECT" in command or "SHOW" in command

    with conn.cursor() as cur:
        cur.execute(command, params)
        if is_method:
            return cur.fetchall()

    conn.commit()

try:
    log("Server : Try Connecting...", color.green)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen()

    cli, adr = server.accept()

except Exception as e:
    log(f"Server : Connecting fail!! {e}", color.red)

else:
    log("Server : Connecting Complete!! :D", color.green)

    try:
        log("DB : Try Connecting...", color.green)

        conn = pymysql.connect(
            host    = "127.0.0.1",
            port    = 3306,
            user    = "root",
            password= "0842",
            database= "testdb4"
        )

    except Exception as e:
        log(f"DB : Connecting fail!! {e}", color.red)

    else:
        log("DB : Connecting Complete!! :D", color.green)

        query_command(conn, "USE testdb4;")
        query_command(conn, """
                        CREATE TABLE IF NOT EXISTS machine_data (
                            created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                            id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                            type_bool BOOLEAN,
                            type_char CHAR(1),
                            type_int8 TINYINT,
                            type_int16 SMALLINT,
                            type_int INT,
                            type_float FLOAT,
                            type_double DOUBLE)""")
        query_command(conn,"""
                            ALTER TABLE machine_data
                                ADD COLUMN IF NOT EXISTS id INT AUTO_INCREMENT PRIMARY KEY FIRST,
                                ADD COLUMN IF NOT EXISTS type_bool BOOLEAN,
                                ADD COLUMN IF NOT EXISTS type_char CHAR(1),
                                ADD COLUMN IF NOT EXISTS type_int8 TINYINT,
                                ADD COLUMN IF NOT EXISTS type_int16 SMALLINT,
                                ADD COLUMN IF NOT EXISTS type_int INT,
                                ADD COLUMN IF NOT EXISTS type_float FLOAT,
                                ADD COLUMN IF NOT EXISTS type_double DOUBLE;""")

        while True:
            data = cli.recv(24)
            if not data: break

            machine = machinedata.from_buffer_copy(data)

            params = (
                machine.type_bool,
                machine.type_char.decode("utf-8"),
                machine.type_int8,
                machine.type_int16,
                machine.type_int,
                machine.type_float,
                machine.type_double
            )

            query_command(
                conn,
                """
                INSERT INTO machine_data (
                    type_bool,
                    type_char,
                    type_int8,
                    type_int16,
                    type_int,
                    type_float,
                    type_double
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                params = params
            )

            result = query_command(
                conn,
                """
                SELECT * FROM machine_data WHERE id = LAST_INSERT_ID()
                """
            )

            for row in result:
                created_at = row[0].strftime("%Y-%m-%d %H:%M:%S")
                print(created_at, *row[1:])
                #log(f"{created_at, *row[1:]}")


            time.sleep(1)

finally:
    query_command(conn, "DROP TABLE IF EXISTS testdb4.machine_data;")
    if conn is not None:
        conn.close()
        log("DB : Shutdown", color.green)
    if cli is not None:
        cli.close()
        log("Client : Shutdown", color.green)
    if server is not None:
        server.close()
        log("Server : Shutdown", color.green)
