from DebugHelper import *
from ctypes import *
import pymysql
import socket
import time


class machinedata(Structure):
    _fields_ = [
        ("tc_no", c_short),             # T/C number        (1000)
        ("data_length", c_short),       # data length       (data : 80byte, total : 100byte)
        ("sequence_no", c_short),       # send count        (1~32767)
        ("send_time_H", c_short),       # send time hour    (event 5 seconds)
        ("send_time_M", c_short),       # send time minute  (event 5 seconds)
        ("send_time_S", c_short),       # send time second  (event 5 seconds)
        ("answer_back", c_short),       # answer back event (0: no, 1: yes, 2: error)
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
PORT = 26121

HEADER_SIZE = 20
DATA_SIZE = 80
PACKET_SIZE = sizeof(machinedata)

server = None
cli = None
conn = None


def auto_connecting_server():

    while True:
        server = None

        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

            server.bind((HOST, PORT))
            server.listen()

            log(f"Server is listening on {HOST}:{PORT}", color.green)

            return server

        except OSError as e:

            if server is not None:
                server.close()

            log(f"Server error : {e}", color.red)
            time.sleep(5)


def auto_connecting_db():

    while True:
        conn = None

        try:
            conn = pymysql.connect(
                host="127.0.0.1",
                port=3306,
                user="root",
                password="0842",
                database="testdb4"
            )

            create_table(conn)

            log("Database connected", color.green)

            return conn

        except pymysql.MySQLError as e:

            if conn is not None:
                conn.close()

            log(f"Database connection error : {e}", color.red)
            time.sleep(5)


def create_table(conn):

    with conn.cursor() as cur:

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
                machine_id      SMALLINT,
                coil_id         SMALLINT,
                input_speed     SMALLINT,
                output_speed    SMALLINT,
                input_tension   SMALLINT,
                output_tension  SMALLINT,
                motor01_speed   SMALLINT,
                motor02_speed   SMALLINT,
                motor03_speed   SMALLINT,
                motor04_speed   SMALLINT
            );
        """)

    conn.commit()


def receive_data(cli):

    buffer = bytearray()

    while len(buffer) < PACKET_SIZE:

        received = cli.recv(PACKET_SIZE - len(buffer))

        if not received:
            return None

        buffer.extend(received)

    return machinedata.from_buffer_copy(buffer)


def check_data(data):

    if data.tc_no != 1000:
        log("Invalid T/C number", color.red)
        return False

    if data.data_length != DATA_SIZE:
        log("Invalid data length", color.red)
        return False

    if not 1 <= data.sequence_no <= 32767:
        log("Invalid sequence number", color.red)
        return False

    if not 0 <= data.send_time_H <= 23:
        return False

    if not 0 <= data.send_time_M <= 59:
        return False

    if not 0 <= data.send_time_S <= 59:
        return False

    if data.answer_back != 0:
        log("Invalid answer back", color.red)
        return False

    return True


def send_answer_back(cli, data, result):

    response = machinedata.from_buffer_copy(bytes(data))

    now = time.localtime()

    response.tc_no = 1000
    response.data_length = DATA_SIZE
    response.send_time_H = now.tm_hour
    response.send_time_M = now.tm_min
    response.send_time_S = now.tm_sec
    response.answer_back = result

    cli.sendall(bytes(response))

    if result == 1:
        log(f"Answer Back : SUCCESS / SEQ : {data.sequence_no}", color.green)

    elif result == 2:
        log(f"Answer Back : ERROR / SEQ : {data.sequence_no}", color.red)


def insert_data(conn, data):

    query = """
        INSERT INTO machine_data01 (
            tc_no,
            data_length,
            sequence_no,
            send_time_H,
            send_time_M,
            send_time_S,
            answer_back,
            machine_id,
            coil_id,
            input_speed,
            output_speed,
            input_tension,
            output_tension,
            motor01_speed,
            motor02_speed,
            motor03_speed,
            motor04_speed
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s
        )
    """

    values = (
        data.tc_no,
        data.data_length,
        data.sequence_no,
        data.send_time_H,
        data.send_time_M,
        data.send_time_S,
        data.answer_back,
        data.machine_id,
        data.coil_id,
        data.input_speed,
        data.output_speed,
        data.input_tension,
        data.output_tension,
        data.motor01_speed,
        data.motor02_speed,
        data.motor03_speed,
        data.motor04_speed
    )

    try:

        conn.ping(reconnect=True)

        with conn.cursor() as cur:
            cur.execute(query, values)

        conn.commit()

        print(*values)

        return True

    except pymysql.MySQLError as e:

        try:
            conn.rollback()

        except pymysql.MySQLError:
            pass

        log(f"Database insert error : {e}", color.red)

        return False


try:

    conn = auto_connecting_db()
    server = auto_connecting_server()

    log(f"Header size : {HEADER_SIZE} Byte", color.green)
    log(f"Data size : {DATA_SIZE} Byte", color.green)
    log(f"Packet size : {PACKET_SIZE} Byte", color.green)

    while True:

        log("Waiting for client...", color.green)

        cli, addr = server.accept()
        cli.settimeout(15)

        log(f"Client connected : {addr}", color.green)

        try:

            while True:

                data = receive_data(cli)

                if data is None:
                    log("Client disconnected", color.red)
                    break

                if not check_data(data):
                    send_answer_back(cli, data, 2)
                    continue

                result = insert_data(conn, data)

                send_answer_back(cli, data, 1 if result else 2)

        except socket.timeout:

            log("Client receive timeout", color.red)

        except OSError as e:

            log(f"Socket error : {e}", color.red)

        finally:

            if cli is not None:
                cli.close()
                cli = None

            log("Waiting for reconnection", color.green)


except KeyboardInterrupt:

    log("Server stopped", color.red)


except Exception as e:

    log(f"Error : {e}", color.red)


finally:

    if cli is not None:
        cli.close()

    if server is not None:
        server.close()

    if conn is not None:
        conn.close()