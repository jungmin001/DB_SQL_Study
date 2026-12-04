from DebugHelper import *
from ctypes import *
import pymysql
import socket
import time

# structure data type declaration and initialization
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


HOST = "0.0.0.0"    # IP declaration and initialization
PORT = 1111         # Port declaration and initialization

def main() -> None:     # main function return type None

    server = None       # server variable declaration and initialization
    e_location = None   # error location variable
    cli = None          # client IP variable initialization
    conn = None         # DB connection location

    try:
        e_location = "SERVER"                       # current step
        server = socket.socket(socket.AF_INET,      # IPv4 
                            socket.SOCK_STREAM)     # TCP
        server.bind((HOST, PORT))                   # server binding
        server.listen()

        cli, addr = server.accept()                 # client connection acceptance

        e_location = "DB"                           # current step
        conn = pymysql.connect(                     # DB connection
            host = "127.0.0.1",                     # IP address
            port = 3306,                            # Port number
            user = "root",                          # user name
            password = "0842",                      # password
            database = "testdb4"                    # database name
        )

        e_location = "Create Table"                 # current step
        with conn.cursor() as cur:                  # create table if not exists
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

        e_location = "Table add Column"             # current step
        with conn.cursor() as cur:                  # add column if not exists
            cur.execute("""
                        ALTER TABLE machine_data
                            ADD COLUMN IF NOT EXISTS type_bool BOOLEAN,
                            ADD COLUMN IF NOT EXISTS type_uint8 TINYINT UNSIGNED,
                            ADD COLUMN IF NOT EXISTS type_int16 SMALLINT,
                            ADD COLUMN IF NOT EXISTS type_int INT,
                            ADD COLUMN IF NOT EXISTS type_float FLOAT,
                            ADD COLUMN IF NOT EXISTS type_double DOUBLE;""")
            conn.commit()

        while True:
            if server is None:                      
                log("server is None!!", color.red)      # server is None check
                break

            if cli is None:                         
                log("cli is None!!", color.red)         # client is None check
                break
            
            if conn is None:                        
                log("conn is None!!", color.red)        # DB connection is None check
                break 

            e_location = "Receive Data"                 # current step
            data = cli.recv(sizeof(machinedata))        # receive data from client

            e_location = "Convert Data"                 # current step
            machine = machinedata.from_buffer_copy(data)# convert received data to structure
            
            data_type = (                               # data type tuple for DB insertion
            machine.t_bool,                            
            machine.t_uint8,
            machine.t_short,
            machine.t_int,
            machine.t_float,
            machine.t_double
            )

            e_location = "Insert Data"                  # current step
            with conn.cursor() as cur:                  # insert data into DB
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

            e_location = "Show data"                    # current step
            with conn.cursor() as cur:                  # select the last inserted data from DB
                cur.execute(" SELECT * FROM machine_data WHERE id = LAST_INSERT_ID();")
                result = cur.fetchall()

            e_location = "Time sort"                    # current step
            for row in result:                          # sort the data by created_at and print it
                created_at = row[0].strftime("%Y-%m-%d %H:%M:%S")
                print(created_at, *row[1:])
            
            e_location = "bit"                          # current step
            bit = row[3]                                # uint8 index
            print("________________\n|", end = "")
            for i in range(7, -1, -1):                  # print the bit representation of the uint8 value
                j = 1 << i
                print(f"{'1' if bit & j else '0'}", end = "|")
            print(f" : {bit}\n￣￣￣￣￣￣￣￣")
            
            time.sleep(1)                               # stop for 1 second

        e_location = "Delete Table"                     # current step
        with conn.cursor() as cur:                      # delete the table if exists
            cur.execute("DROP TABLE IF EXISTS machine_data;")
            conn.commit()

    except Exception as e:                              # error handling
        log(f"{e_location}: Error! | error details : {e}", color.red)

    finally:
        if server is not None:      # close the server socket
            server.close()
        if cli is not None:         # close the client socket
            cli.close()
        if conn is not None:        # close the DB connection
            conn.close()

if __name__ == "__main__":
    main()