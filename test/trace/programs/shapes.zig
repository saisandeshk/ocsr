// Zig as people write it in exercises: optionals, error unions, slices, tagged unions, comptime, defer.
const std = @import("std");

const Way = enum(u8) { north = 1, east, south = 9 };
const Token = union(enum) { number: f64, name: []const u8, op: struct { sign: u8, power: u4 }, end };
const Raw = extern union { f: f32, u: u32 };
const Packed = packed struct { a: u3, b: i5, c: bool, d: u23 };
const Problem = error{ Empty, TooLong };
const Node = struct { value: i32, next: ?*Node = null };

fn List(comptime T: type, comptime n: usize) type {
    return struct {
        const Self = @This();
        items: [n]T = undefined,
        len: usize = 0,
        fn push(self: *Self, x: T) Problem!void {
            if (self.len == n) return error.TooLong;
            self.items[self.len] = x;
            self.len += 1;
        }
        fn slice(self: *const Self) []const T {
            return self.items[0..self.len];
        }
    };
}
fn first(all: []const i32) Problem!i32 {
    if (all.len == 0) return error.Empty;
    return all[0];
}
fn find(all: []const i32, x: i32) ?usize {
    for (all, 0..) |y, i| {
        if (x == y) return i;
    }
    return null;
}
fn area(t: Token) f64 {
    return switch (t) {
        .number => |n| n * 2,
        .name => |s| @floatFromInt(s.len),
        .op => |o| @floatFromInt(o.power),
        .end => 0,
    };
}
fn sum(comptime T: type, all: []const T) T {
    var total: T = 0;
    for (all) |x| total += x;
    return total;
}
fn recurse(n: u32) u32 {
    const here = n * 2;
    if (n == 0) return 0;
    return here + recurse(n - 1);
}

var calls: u32 = 0;
const limit: i64 = -9;

pub fn main() !void {
    var small: i7 = -5;
    small += 1;
    const wide: u128 = 1 << 100;
    const odd: u65 = (1 << 64) + 3;
    const half: f16 = 1.5;
    const long: f80 = 0.1;
    const quad: f128 = 0.25;
    const yes = small < 0;
    const letter: u21 = 'é';
    var numbers = [_]i32{ 4, 2, 7 };
    const part = numbers[1..];
    numbers[2] += 1;
    const text = "hello";
    const cut: []const u8 = text[1..3];
    var maybe: ?i32 = null;
    maybe = 5;
    const nothing: ?u8 = null;
    const pointer: ?*i32 = &numbers[0];
    const good = first(&numbers);
    const bad = first(numbers[0..0]);
    const at = find(&numbers, 2);
    const token = Token{ .op = .{ .sign = '+', .power = 3 } };
    const named = Token{ .name = "abc" };
    const tokens = [_]Token{ token, named, .end, .{ .number = 1.5 } };
    var total: f64 = 0;
    for (tokens) |t| total += area(t);
    const way = Way.south;
    const raw = Raw{ .f = 1.0 };
    const bits = Packed{ .a = 5, .b = -3, .c = true, .d = 77 };
    var list = List(i16, 4){};
    try list.push(3);
    try list.push(-3);
    const seen = list.slice();
    var tail = Node{ .value = 2 };
    var head = Node{ .value = 1, .next = &tail };
    head.next.?.value += 1;
    const tuple = .{ @as(i32, 1), "two", 3.5 };
    var grid: [2][3]u8 = undefined;
    for (&grid, 0..) |*row, i| {
        for (row, 0..) |*cell, k| cell.* = @intCast(i * 3 + k);
    }
    const vector: @Vector(4, f32) = .{ 1, 2, 3, 4 };
    const twice = vector + vector;
    calls += 1;
    defer calls = 0;
    const all = sum(i32, &numbers) + sum(i16, seen);
    const deep = recurse(3);
    std.debug.print("{d} {d} {d} {} {d} {s} {?d} {?d} {!d} {!d}\n", .{ small, wide, odd, yes, letter, cut, maybe, nothing, good, bad });
    std.debug.print("{d} {d} {d} {?d} {d} {d} {} {d} {d} {d}\n", .{ half, @as(f64, @floatCast(long)), @as(f64, @floatCast(quad)), at, total, raw.u, way, bits.d, all, deep });
    std.debug.print("{d} {d} {s} {d} {d} {d} {d}\n", .{ part.len, pointer.?.*, tuple[1], grid[1][2], twice[3], head.next.?.value, limit });
}
