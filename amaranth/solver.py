from amaranth import *

class XORSolver(Elaboratable):
    def __init__(self, width=32, height=32):
        self.width = width
        self.height = height
        
        # Ports
        self.start = Signal()
        self.busy = Signal()
        self.done = Signal()
        self.impossible = Signal()
        self.min_weight = Signal(range(width + 1))
        
        # Memory interface to load the matrix
        # Row format: [col0, col1, ... colN, target]
        # We assume matrix is loaded before start is asserted.
        self.row_addr = Signal(range(height))
        self.row_data_in = Signal(width + 1)
        self.row_we = Signal()
        
        # Internal Storage
        self.matrix = Array([Signal(width + 1) for _ in range(height)])
        
    def elaborate(self, platform):
        m = Module()
        
        # Constants
        COLS = self.width
        ROWS = self.height
        
        # State Machine
        with m.If(self.row_we):
            m.d.sync += self.matrix[self.row_addr].eq(self.row_data_in)
            
        pivot_row = Signal(range(ROWS + 1))
        col_idx = Signal(range(COLS + 1))
        
        # Tracking pivots: map col_idx -> row_idx (if pivot exists)
        # We need this for back-substitution / solution construction
        # Initialize to ROWS (invalid)
        pivot_vars = Array([Signal(range(ROWS + 1), reset=ROWS) for _ in range(COLS)])
        is_pivot_col = Array([Signal(1) for _ in range(COLS)])
        
        # Iteration variables
        curr_r = Signal(range(ROWS))
        swap_r = Signal(range(ROWS))
        
        # Free variables search
        free_vars_map = Array([Signal(range(COLS)) for _ in range(COLS)]) # Map compact index -> real col index
        num_free_vars = Signal(range(COLS + 1))
        free_assignment = Signal(COLS + 1) # Counter for free vars
        
        # Solution construction
        sol_vec = Signal(COLS)
        current_weight = Signal(range(COLS + 1))
        
        # Temporary signals
        found_pivot = Signal()
        
        with m.FSM(reset="IDLE"):
            with m.State("IDLE"):
                m.d.sync += [
                    self.busy.eq(0),
                    self.done.eq(0),
                    self.impossible.eq(0),
                    pivot_row.eq(0),
                    col_idx.eq(0)
                ]
                with m.If(self.start):
                    m.d.sync += [
                        self.busy.eq(1),
                        self.min_weight.eq(COLS) # Initialize with max possible
                    ]
                    m.next = "ELIMINATE"
            
            with m.State("ELIMINATE"):
                # Gaussian Elimination Forward Pass
                with m.If((col_idx < COLS) & (pivot_row < ROWS)):
                    # Check if current pivot_row has 1 at col_idx
                    # If not, scan down to find one
                    
                    m.next = "FIND_PIVOT"
                with m.Elif(col_idx >= COLS):
                     # Elimination done
                     m.next = "CHECK_CONSISTENCY"
                with m.Else():
                     # No more rows to pivot with, but cols remain
                     # Continue processing cols
                     m.d.sync += col_idx.eq(col_idx + 1)
            
            with m.State("FIND_PIVOT"):
                # Search for a row r >= pivot_row where matrix[r].bit_select(col_idx, 1) == 1
                
                # Build a bitmask of rows that are candidates
                candidates = Signal(ROWS)
                for r in range(ROWS):
                    with m.If((r >= pivot_row) & self.matrix[r].bit_select(col_idx, 1)):
                        m.d.comb += candidates[r].eq(1)
                    with m.Else():
                        m.d.comb += candidates[r].eq(0)
                
                # Check if any candidate exists
                with m.If(candidates != 0):
                    # Priority Encoder using If/Elif chain
                    target_row = Signal(range(ROWS))
                    
                    # Start the chain
                    with m.If(candidates[0]):
                        m.d.comb += target_row.eq(0)
                    for r in range(1, ROWS):
                        with m.Elif(candidates[r]):
                             m.d.comb += target_row.eq(r)
                            
                    m.d.sync += [
                        swap_r.eq(target_row),
                        is_pivot_col[col_idx].eq(1),
                        pivot_vars[col_idx].eq(pivot_row)
                    ]
                    m.next = "SWAP_AND_ELIMINATE"
                with m.Else():
                    # No pivot in this column
                    m.d.sync += [
                        is_pivot_col[col_idx].eq(0)
                    ]
                    m.d.sync += col_idx.eq(col_idx + 1)
                    m.next = "ELIMINATE"

            with m.State("SWAP_AND_ELIMINATE"):
                # Swap pivot_row and swap_r
                m.d.sync += [
                    self.matrix[pivot_row].eq(self.matrix[swap_r]),
                    self.matrix[swap_r].eq(self.matrix[pivot_row])
                ]
                m.next = "DO_XOR"
                
            with m.State("DO_XOR"):
                # Row `pivot_row` now has the pivot.
                # XOR all OTHER rows that have a 1 in this column.
                # Gauss-Jordan eliminates ABOVE and BELOW. 
                
                current_pivot_row_val = self.matrix[pivot_row] 
                
                for r in range(ROWS):
                    with m.If((r != pivot_row) & self.matrix[r].bit_select(col_idx, 1)):
                        m.d.sync += self.matrix[r].eq(self.matrix[r] ^ current_pivot_row_val)
                
                m.d.sync += [
                    pivot_row.eq(pivot_row + 1),
                    col_idx.eq(col_idx + 1)
                ]
                m.next = "ELIMINATE"

            with m.State("CHECK_CONSISTENCY"):
                # Check rows from pivot_row to ROWS-1
                # If any row is all 0s except last column -> Impossible
                
                is_imp = Signal()
                m.d.comb += is_imp.eq(0)
                
                for r in range(ROWS):
                    # Check if LHS is all zeros
                    row_val = self.matrix[r]
                    lhs = row_val[:COLS] # bits 0..COLS-1
                    rhs = row_val[COLS]
                    
                    with m.If((lhs == 0) & (rhs == 1)):
                        m.d.comb += is_imp.eq(1)
                
                with m.If(is_imp):
                    m.d.sync += [
                        self.impossible.eq(1),
                        self.done.eq(1),
                        self.busy.eq(0)
                    ]
                    m.next = "IDLE"
                with m.Else():
                    m.next = "PREPARE_SEARCH"

            with m.State("PREPARE_SEARCH"):
                # Identify free variables
                m.d.sync += [
                    col_idx.eq(0),
                    num_free_vars.eq(0)
                ]
                m.next = "MAP_FREE_VARS"

            with m.State("MAP_FREE_VARS"):
                with m.If(col_idx < COLS):
                    with m.If(~is_pivot_col[col_idx]):
                        # Note: We need to use `num_free_vars` as index.
                        # Since `num_free_vars` is updated in sync, we can't use updated value in same cycle?
                        # Actually we can use the current value.
                        m.d.sync += [
                            free_vars_map[num_free_vars].eq(col_idx),
                            num_free_vars.eq(num_free_vars + 1)
                        ]
                    m.d.sync += col_idx.eq(col_idx + 1)
                with m.Else():
                    m.d.sync += free_assignment.eq(0)
                    m.next = "SOLVE_INSTANCE"

            with m.State("SOLVE_INSTANCE"):
                # Iterate all assignments of free variables
                
                with m.If(free_assignment < (1 << num_free_vars)):
                    m.next = "CALC_SOLUTION"
                with m.Else():
                    # All done
                    m.d.sync += [
                        self.done.eq(1),
                        self.busy.eq(0)
                    ]
                    m.next = "IDLE"

            with m.State("CALC_SOLUTION"):
                # 1. Apply free variables
                temp_sol = Signal(COLS)
                m.d.comb += temp_sol.eq(0)
                
                # Chain of counts
                free_cnts = [Signal(range(COLS+1)) for _ in range(COLS + 1)]
                m.d.comb += free_cnts[0].eq(0)
                
                for c in range(COLS):
                    # Compute next count
                    with m.If(~is_pivot_col[c]):
                        m.d.comb += free_cnts[c+1].eq(free_cnts[c] + 1)
                        # Assign temp_sol[c] using the count
                        m.d.comb += temp_sol[c].eq(free_assignment.bit_select(free_cnts[c], 1))
                    with m.Else():
                        m.d.comb += free_cnts[c+1].eq(free_cnts[c])
                        
                # 2. Solve pivot variables
                final_sol = Signal(COLS)
                m.d.comb += final_sol.eq(temp_sol)
                
                for c in range(COLS):
                    with m.If(is_pivot_col[c]):
                        r = pivot_vars[c]
                        row_val = self.matrix[r]
                        # Mask out the target bit (which is at index COLS)
                        row_coeffs = row_val[:COLS]
                        target_val = row_val[COLS]
                        
                        dot_prod = (row_coeffs & temp_sol).xor()
                        m.d.comb += final_sol[c].eq(target_val ^ dot_prod)
                
                # 3. Calculate Weight
                w = Signal(range(COLS+1))
                m.d.comb += w.eq(sum(final_sol[i] for i in range(COLS)))
                
                # Check Min
                m.d.sync += [
                    current_weight.eq(w),
                    sol_vec.eq(final_sol)
                ]
                m.next = "UPDATE_MIN"

            with m.State("UPDATE_MIN"):
                with m.If(current_weight < self.min_weight):
                    m.d.sync += self.min_weight.eq(current_weight)
                
                m.d.sync += free_assignment.eq(free_assignment + 1)
                m.next = "SOLVE_INSTANCE"
                
        return m
