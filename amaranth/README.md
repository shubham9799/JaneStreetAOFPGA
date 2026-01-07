# Advent of FPGA 2025 - Day 10 Solution (Amaranth)

This is a hardware implementation for **Day 10: Linear Algebra over GF(2)** of the 2025 Advent of Code / Advent of FPGA challenge.

## Implementation Details
- **Language**: Amaranth HDL (Python-based)
- **Problem**: Solves systems of XOR equations ($Ax = b$).
- **Algorithm**: Gaussian Elimination + Exhaustive Search for Free Variables (Min-Weight Solution).
- **Complexity**: $O(R \cdot C)$ for elimination, $O(2^k)$ for finding min-weight solution (where $k$ is number of free variables).

## File Structure
- `solver.py`: The synthesizable hardware core. contains `XORSolver` module.
- `test_solver.py`: Python verification script using Amaranth Simulator.

## How to Run
Prerequisites: Python 3.x, Amaranth (`pip install amaranth`).

1. Place your input file as `input.txt` in this directory.
2. Run the testbench:
   ```bash
   python test_solver.py
   ```
3. The script will solve all machines in the input and print the total minimum presses.

## Hardware Design
The design uses a Finite State Machine (FSM) to:
1. Load matrix row-by-row.
2. Perform Forward Elimination (Gaussian).
3. Identify Pivot and Free columns.
4. Iterate all $2^k$ combinations of Free variables.
5. Compute the result weight and track the minimum.
