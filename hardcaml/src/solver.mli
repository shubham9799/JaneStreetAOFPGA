open Hardcaml

module I : sig
  type 'a t = {
    clock : 'a;
    clear : 'a;
    start : 'a;
    row_addr : 'a;
    row_data : 'a;
    row_we   : 'a;
  }
  [@@deriving sexp_of, hardcaml]
end

module O : sig
  type 'a t = {
    done_     : 'a;
    impossible: 'a;
    min_weight: 'a;
  }
  [@@deriving sexp_of, hardcaml]
end

val create : Scope.t -> Signal.t I.t -> Signal.t O.t
