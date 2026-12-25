// What a recorded program is made of. The server reads this from the debug information (dwarf.ts); the browser uses
// it to turn recorded bytes back into values (native.ts).

/** Where something lives: in the frame (from its top), at a fixed address, in a register, or in the thread's own storage. `then` adds a number or, for "*", follows the pointer found there. */
export type Loc = { in: "frame" | "fixed" | "register" | "thread"; at: number; then?: (number | "*")[] };
/** `bits`: the offset and width of a bitfield. `base`: the part inherited from another class. */
export type Member = { name: string; type: number; at: number; bits?: [number, number]; base?: boolean };
/** How to read a library type the way its user thinks of it. Offsets were worked out from the debug information. */
export type View =
  | { as: "string"; data: number; length: number }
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
export type Type = { name: string; size: number } & (
  | { k: "int" | "char" | "bool"; signed?: boolean }
  | { k: "complex"; signed?: boolean; /** Made of whole numbers. */ whole?: true }
  /** `as`: in another format than its size suggests. */
  | { k: "float"; as?: "brain" | "quad" | "decimal" }
  /** Whole numbers of 64 bits are written out: a double would lose their last digits. */
  | { k: "enum"; signed: boolean; names: [string, string][] }
  | { k: "pointer"; to: number; reference?: boolean }
  /** `&Point::x` and `&Point::length`: which part of any Point, not where one is. */
  | { k: "member"; of: number; function: boolean }
  | { k: "array"; of: number; counts: (number | Loc)[] }
  | {
      k: "struct";
      members: Member[];
      union?: boolean;
      view?: View;
      byReference?: boolean;
      cases?: { at: number; size: number; of: { is: string | null; member: Member }[] };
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
  /** Its frame is counted from a round address (see Opening in dwarf.ts), not from its usual top. */ round?: true;
  /** Registers this function saves, and where in its frame. `null`: where its own rbp points. */ saved: [
    number,
    number | null,
  ][];
};
/** Points are the places where the program can stop, as columns. `quiet` ones only open a function. */
export type Points = { at: number[]; line: number[]; file: number[]; fn: number[]; quiet: number[] };
export type Program = {
  files: string[];
  points: Points;
  functions: Fn[];
  globals: Var[];
  types: Type[];
  /** Classes with virtual functions, by the address of their table. */ classes: [number, number][];
};
