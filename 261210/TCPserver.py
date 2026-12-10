from DebugHelper import *
from ctypes import *
import pymysql
import socket
import time

class machinedata(Structure):
    _fields_ = [
        ("T/C no", c_short),            # T/C number        (1000)
        ("data_length", c_short),       # data length       (data : 80byte, total : 100byte)
        ("sequence_no", c_short),       # send count        (1~32767)
        ("send_time_H", c_short),       # send time hour    (event 5 seconds)
        ("send_time_M", c_short),       # send time minute  (event 5 seconds)
        ("send_time_S", c_short),       # send time second  (event 5 seconds)
        ("answer_back", c_short),       # answer back       (trriger 0: no, 1: yes, 2: error)
        ("spare_header", c_short * 3),  # spare
        ("machine_id", c_short),        # machine id
        ("coil_id", c_short),           # in progress coil id
        ("input_speed", c_short),       # input steel plate speed
        ("output_speed", c_short),      # output steel plate speed
        ("input_tension", c_short),     # input steel plate tension
        ("output_tension", c_short),    # output steel plate tension
        ("motor01_speed", c_short),     # motor 01 speed
        ("motor02_speed", c_short),     # motor 02 speed
        ("motor03_speed", c_short),     # motor 03 speed
        ("motor04_speed", c_short),     # motor 04 speed
        ("spare_data", c_short * 30)    # spare
        ]


HOST = "0.0.0.0"
PORT = 261210

def auto_connecting_server():
    server = None
    while True:
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.bind((HOST, PORT))
            server.listen()
            log(f"Server is listening on {HOST}:{PORT}", color.green)
            break  # Exit the loop if the server starts successfully

        except Exception as e:
            log(f"Error starting server: {e}. Retrying in 5 seconds...", color.red)
            time.sleep(5)  # Wait for 5 seconds before retrying

    return server

try:
    server = auto_connecting_server()
    cli, addr = server.accept()

    conn = pymysql.connect(                     # DB connection
        host = "127.0.0.1",                     # IP address
        port = 3306,                            # Port number
        user = "root",                          # user name
        password = "0842",                      # password
        database = "testdb4"                    # database name
    )

    with conn.cursor() as cur:                  # create table if not exists
        cur.execute("""                         
                    CREATE TABLE IF NOT EXISTS machine_data01 (
                    id              BIGINT AUTO_INCREMENT PRIMARY KEY,
                    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    tc_no           SMALLINT,
                    data_length     SMALLINT,
                    sequence_no     SMALLINT,
                    send_time_H     SMALLINT,
                    send_time_M     SMALLINT,
                    send_time_S     SMALLINT,
                    answer_back     SMALLINT,
                    spare_header01  SMALLINT DEFAULT 0,
                    spare_header02  SMALLINT DEFAULT 0,
                    spare_header03  SMALLINT DEFAULT 0,
                    machine_id      SMALLINT,
                    coil_id         SMALLINT,
                    input_speed     SMALLINT,
                    output_speed    SMALLINT,
                    input_tension   SMALLINT,
                    output_tension  SMALLINT,
                    motor01_speed   SMALLINT,
                    motor02_speed   SMALLINT,
                    motor03_speed   SMALLINT,
                    motor04_speed   SMALLINT,
                    spare_data01    SMALLINT DEFAULT 0,
                    spare_data02    SMALLINT DEFAULT 0,
                    spare_data03    SMALLINT DEFAULT 0,
                    spare_data04    SMALLINT DEFAULT 0,
                    spare_data05    SMALLINT DEFAULT 0,
                    spare_data06    SMALLINT DEFAULT 0,
                    spare_data07    SMALLINT DEFAULT 0,
                    spare_data08    SMALLINT DEFAULT 0,
                    spare_data09    SMALLINT DEFAULT 0,
                    spare_data10    SMALLINT DEFAULT 0,
                    spare_data11    SMALLINT DEFAULT 0,
                    spare_data12    SMALLINT DEFAULT 0,
                    spare_data13    SMALLINT DEFAULT 0,
                    spare_data14    SMALLINT DEFAULT 0,
                    spare_data15    SMALLINT DEFAULT 0,
                    spare_data16    SMALLINT DEFAULT 0,
                    spare_data17    SMALLINT DEFAULT 0,
                    spare_data18    SMALLINT DEFAULT 0,
                    spare_data19    SMALLINT DEFAULT 0,
                    spare_data20    SMALLINT DEFAULT 0,
                    spare_data21    SMALLINT DEFAULT 0,
                    spare_data22    SMALLINT DEFAULT 0,
                    spare_data23    SMALLINT DEFAULT 0,
                    spare_data24    SMALLINT DEFAULT 0,
                    spare_data25    SMALLINT DEFAULT 0,
                    spare_data26    SMALLINT DEFAULT 0,
                    spare_data27    SMALLINT DEFAULT 0,
                    spare_data28    SMALLINT DEFAULT 0,
                    spare_data29    SMALLINT DEFAULT 0,
                    spare_data30    SMALLINT DEFAULT 0
                );""")
        conn.commit()

    with conn.cursor() as cur:
        cur.execute("""
                    ALTER TABLE machine_data01
                        ADD COLUMN IF NOT EXISTS tc_no SMALLINT,
                        ADD COLUMN IF NOT EXISTS data_length SMALLINT,
                        ADD COLUMN IF NOT EXISTS sequence_no SMALLINT,
                        ADD COLUMN IF NOT EXISTS send_time_H SMALLINT,
                        ADD COLUMN IF NOT EXISTS send_time_M SMALLINT,
                        ADD COLUMN IF NOT EXISTS send_time_S SMALLINT,
                        ADD COLUMN IF NOT EXISTS answer_back SMALLINT,
                        ADD COLUMN IF NOT EXISTS spare_header01 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_header02 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_header03 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS machine_id SMALLINT,
                        ADD COLUMN IF NOT EXISTS coil_id SMALLINT,
                        ADD COLUMN IF NOT EXISTS input_speed SMALLINT,
                        ADD COLUMN IF NOT EXISTS output_speed SMALLINT,
                        ADD COLUMN IF NOT EXISTS input_tension SMALLINT,
                        ADD COLUMN IF NOT EXISTS output_tension SMALLINT,
                        ADD COLUMN IF NOT EXISTS motor01_speed SMALLINT,
                        ADD COLUMN IF NOT EXISTS motor02_speed SMALLINT,
                        ADD COLUMN IF NOT EXISTS motor03_speed SMALLINT,
                        ADD COLUMN IF NOT EXISTS motor04_speed SMALLINT,
                        ADD COLUMN IF NOT EXISTS spare_data01 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data02 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data03 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data04 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data05 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data06 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data07 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data08 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data09 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data10 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data11 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data12 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data13 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data14 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data15 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data16 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data17 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data18 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data19 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data20 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data21 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data22 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data23 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data24 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data25 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data26 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data27 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data28 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data29 SMALLINT DEFAULT 0,
                        ADD COLUMN IF NOT EXISTS spare_data30 SMALLINT DEFAULT 0,
                    """)
        conn.commit()

    while True:
        server.

except Exception as e:
    log(f"error : {e}", color.red)

finally:
    if server is not None:
        server.close()
    if conn is not None:
        conn.close()