open Core
open Hardcaml
open Hardcaml_waveterm

module Tester = Circuit.With_interface (Solver.I) (Solver.O)

let test () =
  let sim = Tester.create_sim (Solver.create (Scope.create ())) in
  let waves, sim = Hardcaml_waveterm.Waveform.create sim in
  
  (* Simulation logic would go here *)
  (* Since we don't have a working solver body, this is a placeholder *)
  
  Hardcaml_waveterm.Waveform.print waves
  
let () = test ()
