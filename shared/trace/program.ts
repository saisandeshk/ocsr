// What a recorded program is made of. The server reads this from the debug information (dwarf.ts); the browser uses
// it to turn recorded bytes back into values (native.ts).

/** Where something lives: in the frame (from its top), at a fixed address, in a register, or in the thread's own storage. `then` adds a number or, for "*", follows the pointer found there. An optimised program may keep only the value: then the way leads to that (`value`), or it is a constant (`bytes`). */
export type Loc = {
  in: "frame" | "fixed" | "register" | "thread" | "constant";
  at: number;
  then?: (number | "*")[];
  value?: boolean;
  bytes?: number[];
};
/** `bits`: the offset and width of a bitfield. `base`: the part inherited from another class. `virtual`: a part whose place each object keeps in its table of virtual functions, that far in front of where the table begins. */
export type Member = {
  name: string;
  type: number;
  at: number;
  bits?: [number, number];
  base?: boolean;
  virtual?: number;
};
/** A whole number: as text when a double cannot hold it. */
export type Whole = number | string;
/** How to read a library type the way its user thinks of it. Offsets were worked out from the debug information. */
export type View =
  /** `each`: how many bytes a character has, when it is more than one. */
  | { as: "string"; data: number; length: number; each?: number }
  /** One bit for each: `count` of them in the object itself, or behind the pointer there, up to the bit `rest` of `to`. */
  | { as: "bits"; of: number; at: number; count?: number; to?: number; rest?: number }
  | { as: "sequence"; of: number; from: number; to?: number; count?: number; room?: number }
  | { as: "tree"; of: number; head: number; count: number; at: number; map: boolean }
  | { as: "chain"; of: number; first: number; count?: number; at: number; map: boolean; ring: boolean }
  | { as: "deque"; of: number; start: number; finish: number }
  | { as: "ring"; of: number; data: number; head: number; count: number; room: number }
  /** A B-tree: the offsets of its root, height and count, and inside a node those of its length, keys, values and children. */
  | {
      as: "btree";
      key: number;
      value: number;
      root: number;
      height: number;
      count: number;
      length: number;
      keys: number;
      values: number;
      edges: number;
      map: boolean;
    }
  | { as: "swiss"; of: number; control: number; mask: number; count: number; map: boolean }
  | { as: "optional"; of: number; has: number; at: number; none?: string }
  /** Either the name of an error or what was wanted. */
  | { as: "result"; of: number; at: number; error: number; errors: number }
  | { as: "pointer"; to: number; at: number; count?: number }
  | { as: "same"; of: number; at: number }
  | { as: "parts"; parts: Member[] }
  | { as: "variant"; which: number; size: number; options: number[] };
export type Type = { name: string; size: number } &
  /** `width`: how many of its bits count, when not all do. */
  (
    | { k: "int" | "char" | "bool"; signed?: boolean; width?: number }
    /** Without a format it is the usual one for its size. "int" is a complex number made of whole ones. */
    | { k: "float" | "complex"; format?: "int" | "brain" | "quad" | "decimal"; signed?: boolean }
    | { k: "enum"; signed: boolean; names: [string, Whole][] }
    /** `&Point::x` and `&Point::length`: which part of any Point, not where one is. */
    | { k: "member"; of: number; function: boolean }
    | { k: "pointer"; to: number; reference?: boolean }
    | { k: "array"; of: number; counts: (number | Loc)[] }
    | {
        k: "struct";
        members: Member[];
        union?: boolean;
        view?: View;
        byReference?: boolean;
        cases?: { at: number; size: number; of: { is: Whole | null; member: Member }[] };
      }
    | { k: "alias"; to: number }
    | { k: "function" | "opaque" }
  );

export type Var = {
  name: string;
  type: number;
  loc: Loc;
  line: number;
  param?: boolean;
  fixed?: boolean;
  /** Its scope begins only when it already has its value, as in Rust. */ late?: boolean;
  /** It lies in the frame of a coroutine, and is still there when that goes on in another call. */ lasting?: boolean;
  /** An optimised program moves it about: from which address to which it is where. Anywhere else nobody can tell. */ where?: [
    number,
    number,
    Loc,
  ][];
  /** The addresses where it exists, when not the whole function. */ scope?: [number, number][];
};
export type Fn = {
  name: string;
  file: number;
  line: number;
  low: number;
  high: number;
  vars: Var[];
  returns: number;
  /** From which address on this function has put which of its caller's registers where in its frame. `null`: where its own rbp points. */
  saved: [number, [number, number | null][]][];
  /** Where in the frame the address lies that it returns to, or null: next to where its own rbp points. */
  back: number | null;
  /** The compiler has moved its lines about. */ optimised?: boolean;
};
/** Points are the places where the program can stop, as columns. `quiet` ones only open a function. */
export type Points = { at: number[]; line: number[]; file: number[]; fn: number[]; quiet: number[] };
export type Program = {
  files: string[];
  points: Points;
  functions: Fn[];
  /** Those of others, in the program's own file: a pointer may lead to one. Its name, and from where to where it is. */
  others: [string, number, number][];
  globals: Var[];
  types: Type[];
  /** Classes with virtual functions, by the address of their table. */ classes: [number, number][];
};
