from DebugHelper import *
from ctypes import *
import time
import socket
import pymysql

class machine_value(Structure):
    _fields_ = [
        ("t_double", c_double),     # 8 Byte
        ("t_float",  c_float),      # 4 Byte
        ("t_int",    c_int),        # 4 Byte
        ("t_short",  c_short),      # 2 Byte
        ("t_bool",   c_bool),       # 1 Byte
        ("padding",  c_uint8 * 5)   # 5 Byte padding
        ]


def query_command(conn, command, is_method = None, params = None):
    if is_method is None:
        is_method = "SELECT" in command or "SHOW" in command

    with conn.cursor() as cur:
        cur.execute(command, params)
        if is_method:
            return cur.fetchall()

    conn.commit()

HOST = "0.0.0.0"
PORT = 1234
server = None
cli = None
conn = None

try:
    # ==== 서버 연결 ====
    step = "SERVER"
    log("SERVER : Try Connecting!", color.green)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen()
    cli, addr = server.accept()

    log("SERVER : Connecting Complete! :D", color.green)

    # ==== DB 연결 ====
    step = "DB"
    log("DB : Try Connecting!", color.green)

    conn = pymysql.connect(
        host    = "127.0.0.1",
        port    = 3306,
        user    = "root",
        password= "0842",
        database= "testdb4"
    )

    log("DB : Connecting Compete!", color.green)

    # DB 선택
    step = "Select DB"
    query_command(conn, "USE testdb4;")
    step = "Create Table"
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
    step = "Alter table"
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

        machine = machine_value.from_buffer_copy(data)

        params = (
            machine.t_bool,
            machine.t_short,
            machine.t_int,
            machine.t_float,
            machine.t_double
        )

        step = "Insert data"
        query_command(
            conn,
            """
            INSERT INTO machine_data (
                type_bool,
                type_int16,
                type_int,
                type_float,
                type_double
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            params=params
        )

        step = "Show (Query)"
        result = query_command(
            conn,
            """
            SELECT * FROM machine_data WHERE id = LAST_INSERT_ID()
            """
        )

        step = "Show (for)"
        for row in result:
            created_at = row[0].strftime("%Y-%m-%d %H:%M:%S")
            print(created_at, *row[1:])

        time.sleep(1)

    query_command(conn, "DROP TABLE IF EXISTS machine_data;")

except Exception as e:
    log(f"{step} : Error!! {e}", color.red)

finally:
    if conn is not None:
        conn.close()
        log("DB : Shutdown", color.green)

    if cli is not None:
        cli.close()
        log("Client : Shutdown", color.green)

    if server is not None:
        server.close()
        log("Server : Shutdown", color.green)
