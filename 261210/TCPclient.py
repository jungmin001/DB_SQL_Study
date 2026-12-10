from DebugHelper import *
from ctypes import *
import socket
import time
import random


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


HOST = "127.0.0.1"
PORT = 26121

sequence_no = 1
client = None


def auto_connecting_client():

    while True:
        client = None

        try:
            client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client.settimeout(10)
            client.connect((HOST, PORT))

            log(f"Server connected : {HOST}:{PORT}", color.green)

            return client

        except OSError as e:

            if client is not None:
                client.close()

            log(f"Connection error : {e}", color.red)
            time.sleep(1)


def create_data(sequence_no):

    data = machinedata()
    now = time.localtime()

    data.tc_no = 1000
    data.data_length = 80
    data.sequence_no = sequence_no

    data.send_time_H = now.tm_hour
    data.send_time_M = now.tm_min
    data.send_time_S = now.tm_sec

    data.answer_back = 0
    data.spare_header = (c_short * 3)()

    data.machine_id = 1
    data.coil_id = 1001

    data.input_speed = random.randint(100, 150)
    data.output_speed = random.randint(100, 150)

    data.input_tension = random.randint(20, 30)
    data.output_tension = random.randint(20, 30)

    data.motor01_speed = random.randint(1000, 1500)
    data.motor02_speed = random.randint(1000, 1500)
    data.motor03_speed = random.randint(1000, 1500)
    data.motor04_speed = random.randint(1000, 1500)

    data.spare_data = (c_short * 30)()

    return data


def receive_answer_back(client, sequence_no):

    buffer = bytearray()

    while len(buffer) < sizeof(machinedata):

        received = client.recv(sizeof(machinedata) - len(buffer))

        if not received:
            raise ConnectionError("Server disconnected")

        buffer.extend(received)

    response = machinedata.from_buffer_copy(buffer)

    if response.tc_no != 1000:
        raise ConnectionError("Invalid T/C number")

    if response.data_length != 80:
        raise ConnectionError("Invalid data length")

    if response.sequence_no != sequence_no:
        raise ConnectionError("Sequence number mismatch")

    if response.answer_back == 1:

        log(
            f"Answer Back : SUCCESS / SEQ : {sequence_no}",
            color.green
        )

    elif response.answer_back == 2:

        log(
            f"Answer Back : ERROR / SEQ : {sequence_no}",
            color.red
        )

    else:
        raise ConnectionError("Invalid answer back")

    return response.answer_back


def print_data(data):

    print(
        data.tc_no,
        data.data_length,
        data.sequence_no,
        f"{data.send_time_H:02}:{data.send_time_M:02}:{data.send_time_S:02}",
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

    client = auto_connecting_client()

    while True:

        try:

            start_time = time.monotonic()

            data = create_data(sequence_no)

            sequence_no = 1 if sequence_no == 32767 else sequence_no + 1

            client.sendall(bytes(data))

            print_data(data)

            answer_back = receive_answer_back(
                client,
                data.sequence_no
            )

            elapsed_time = time.monotonic() - start_time

            time.sleep(max(0, 1 - elapsed_time))

        except OSError as e:

            log(f"Connection lost : {e}", color.red)

            client.close()
            client = None

            time.sleep(1)

            client = auto_connecting_client()


except KeyboardInterrupt:

    log("Client stopped", color.red)


except Exception as e:

    log(f"Error : {e}", color.red)


finally:

    if client is not None:
        client.close()