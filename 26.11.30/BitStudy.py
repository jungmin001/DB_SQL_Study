import ctypes

statebit = ctypes.c_uint8(0)

def show_bit(bit):
    try:
        value = bit.value
    except AttributeError:
        value = bit
    finally:
        print("________________")
        for i in range(7, -1, -1):
            print(f"|{int((value & (2 ** i)) != 0)}", end="")
        print("|\n￣￣￣￣￣￣￣￣")

        # print("________________")
        # print(f"|{int(value & 128 != 0)}|{int(value & 64 != 0)}|{int(value & 32 != 0)}|{int(value & 16 != 0)}|{int(value & 8 != 0)}|{int(value & 4 != 0)}|{int(value & 2 != 0)}|{int(value & 1 != 0)}|")
        # print("￣￣￣￣￣￣￣￣")
    
bit1 = 1 << 0
bit2 = 1 << 1
bit3 = 1 << 2
bit4 = 1 << 3
bit5 = 1 << 4
bit6 = 1 << 5
bit7 = 1 << 6
bit8 = 1 << 7

# bit1 = 1
# bit2 = bit1 * 2
# bit3 = bit2 * 2
# bit4 = bit3 * 2
# bit5 = bit4 * 2
# bit6 = bit5 * 2
# bit7 = bit6 * 2
# bit8 = bit7 * 2

machine_state = ["1번 설비 가동상태", 
                 "2번 설비 가동상태", 
                 "3번 설비 가동상태", 
                 "4번 설비 가동상태", 
                 "5번 설비 가동상태", 
                 "6번 설비 가동상태", 
                 "7번 설비 가동상태", 
                 "8번 설비 가동상태"]

statebit.value |= bit1
statebit.value |= bit2
statebit.value |= bit5
statebit.value ^= bit4
statebit.value |= bit8

for i in range(8):
    j = 1 << i

    #print(f"{machine_state[i]} : {"On" if statebit.value & j else "Off"}")

    print(f"======= {i + 1}번째 ========")
    print(f"{machine_state[i]} : {"On" if statebit.value & j else "Off"}")
    show_bit(statebit)
    show_bit(j)
    