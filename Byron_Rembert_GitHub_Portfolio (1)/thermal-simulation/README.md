# Parallel Thermal Simulation

This team project models heat spreading through a metal plate. I worked on the [MPI](code/stencil-2d-mpi.c) and [hybrid](code/stencil-2d-hybrid.c) implementations. Processes exchange their boundary rows before calculating temperatures for the next step. The hybrid program uses OpenMP threads inside each process.

## Build and check

Use Linux or WSL with GCC, Make, Open MPI including its development headers, and Python 3. Install the Python dependencies in a virtual environment. From this directory run

```bash
python3 -m pip install numpy pandas matplotlib pillow
cd code
make
python3 smoke_test.py
```

To compare serial and OpenMP output with GCC and Make alone, run these commands from the code directory with Python and NumPy available.

```bash
make make-2d stencil-2d stencil-2d-omp
./make-2d 16 16 input.dat
./stencil-2d -t 10 -i input.dat -o serial.dat
./stencil-2d-omp -p 2 -t 10 -i input.dat -o omp.dat
python3 check_correctness.py serial.dat omp.dat
```

## Desktop results

[126 recorded trials](data/benchmarks_desktop.csv) cover three grid sizes. To plot these measurements from the code directory, run `python3 plot_results.py ../data/benchmarks_desktop.csv --expected-runs 126`. The full campaign requires more configurations than this desktop sample. The plotting script was unwrapped from its original shell command for direct use in Python.
