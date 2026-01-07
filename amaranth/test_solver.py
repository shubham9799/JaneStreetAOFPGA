from amaranth.sim import Simulator
from solver import XORSolver
import re

def parse_input(filename):
    machines = []
    with open(filename, 'r') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            
            # Extract [diag]
            # Format: [diag] (b1) (b2) ... {jolt}
            # Note: The input format in aoc10.py regex was:
            # m_diag = re.search(r'\[([.#]+)\]', line)
            # raw_buttons = re.findall(r'\(([\d,]+)\)', line)
            
            m_diag = re.search(r'\[([.#]+)\]', line)
            if not m_diag:
                continue
            diag_str = m_diag.group(1)
            target_vec = [1 if c == '#' else 0 for c in diag_str]
            num_lights = len(target_vec)
            
            # Extract buttons
            raw_buttons = re.findall(r'\(([\d,]+)\)', line)
            buttons = []
            for rb in raw_buttons:
                indices = [int(x) for x in rb.split(',') if x.strip()]
                col = [0] * num_lights
                for idx in indices:
                    if idx < num_lights:
                        col[idx] = 1
                buttons.append(col)
                
            machines.append((target_vec, buttons))
    return machines

WIDTH = 16
HEIGHT = 16

def test_solver():
    dut = XORSolver(width=WIDTH, height=HEIGHT)
    
    machines = parse_input("input.txt")
    print(f"Loaded {len(machines)} machines")
    
    total_presses = 0
    
    async def bench(ctx):
        nonlocal total_presses
        for i, (target, buttons) in enumerate(machines):
            R = len(target)
            C = len(buttons)
            print(f"Machine {i}: {R} lights, {C} buttons")
            
            # Reset
            ctx.set(dut.start, 0)
            ctx.set(dut.row_we, 0)
            await ctx.tick()
            
            # Load Matrix
            for r in range(R):
                row_val = 0
                for c in range(C):
                    if buttons[c][r]:
                        row_val |= (1 << c)
                if target[r]:
                    row_val |= (1 << WIDTH)
                    
                ctx.set(dut.row_addr, r)
                ctx.set(dut.row_data_in, row_val)
                ctx.set(dut.row_we, 1)
                await ctx.tick()
                
            for r in range(R, HEIGHT):
                 ctx.set(dut.row_addr, r)
                 ctx.set(dut.row_data_in, 0)
                 ctx.set(dut.row_we, 1)
                 await ctx.tick()
                 
            ctx.set(dut.row_we, 0)
            
            # Start
            ctx.set(dut.start, 1)
            await ctx.tick()
            ctx.set(dut.start, 0)
            
            # Wait for done with timeout
            cycles = 0
            while not ctx.get(dut.done):
                cycles += 1
                if cycles > 50000:
                    print(f"Machine {i}: TIMEOUT after 50000 cycles")
                    break
                await ctx.tick()
                
            if cycles > 50000:
                continue

            if ctx.get(dut.impossible):
                print(f"Machine {i}: Impossible")
            else:
                w = ctx.get(dut.min_weight)
                print(f"Machine {i}: Solved with weight {w}")
                total_presses += w
                
    sim = Simulator(dut)
    sim.add_clock(1e-6)
    sim.add_testbench(bench)
    sim.run()
    
    print(f"Total fewest presses: {total_presses}")

if __name__ == "__main__":
    test_solver()
