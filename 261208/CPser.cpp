#include "CPser.h"
#include <iostream>
#include "Machinedata.h"

using namespace std;

int main()
{
    Machinedata* machine = new Machinedata();
    machine->machine_id = 1;
    printf("Machine ID: %u\n", machine->machine_id);
    return 0;
};