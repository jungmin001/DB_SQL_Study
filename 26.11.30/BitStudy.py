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
    
bit1 = 1 << 0
bit2 = 1 << 1
bit3 = 1 << 2
bit4 = 1 << 3
bit5 = 1 << 4
bit6 = 1 << 5
bit7 = 1 << 6
bit8 = 1 << 7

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

    print(f"======= {i + 1}번째 ========")
    print(f"{machine_state[i]} : {"On" if statebit.value & j else "Off"}")
    show_bit(statebit)
    show_bit(j)
    