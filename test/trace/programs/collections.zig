// Zig's containers while they change, optionals of every size, errors that carry on, odd widths and pointers of each sort.
const std = @import("std");
const Allocator = std.mem.Allocator;

const Level = enum(i8) { low = -3, middle, high = 100, _ };
const Shape = union(enum(u8)) { dot, circle: struct { r: f32 }, named: []const u8, deep: *const Shape };
const Flags = packed struct(u16) { on: bool, kind: enum(u3) { a, b, c }, level: i4, rest: u8 };
const Item = struct { value: u16, next: ?*Item = null, tag: ?u8 = null };
const Config = struct { name: []const u8 = "none", tries: ?u32 = null, ratio: f32 = 0.5, inner: struct { a: i3 = -1, b: bool = true } = .{} };

const Stack = struct {
    head: ?*Item = null,
    gpa: Allocator,
    fn push(self: *Stack, value: u16) !void {
        const item = try self.gpa.create(Item);
        item.* = .{ .value = value, .next = self.head };
        self.head = item;
    }
    fn pop(self: *Stack) ?u16 {
        const item = self.head orelse return null;
        defer self.gpa.destroy(item);
        self.head = item.next;
        return item.value;
    }
    fn reverse(self: *Stack) void {
        var done: ?*Item = null;
        var rest = self.head;
        while (rest) |item| {
            rest = item.next;
            item.next = done;
            done = item;
        }
        self.head = done;
    }
};

fn digit(c: u8) error{NotADigit}!u4 {
    return switch (c) {
        '0'...'9' => @intCast(c - '0'),
        else => error.NotADigit,
    };
}
fn parse(text: []const u8) !?u32 {
    if (text.len == 0) return null;
    var n: u32 = 0;
    for (text) |c| {
        const d = digit(c) catch |e| {
            if (c == '_') continue;
            return e;
        };
        n = n * 10 + d;
    }
    return n;
}
fn measure(shape: Shape) f32 {
    return switch (shape) {
        .dot => 0,
        .circle => |c| c.r * c.r,
        .named => |s| @floatFromInt(s.len),
        .deep => |inner| 1 + measure(inner.*),
    };
}
fn largest(comptime T: type, all: []const T) ?T {
    if (all.len == 0) return null;
    var best = all[0];
    for (all[1..]) |x| best = @max(best, x);
    return best;
}
fn half(all: []i24) struct { low: []i24, high: []i24 } {
    const middle = all.len / 2;
    return .{ .low = all[0..middle], .high = all[middle..] };
}
fn less(_: void, a: u8, b: u8) std.math.Order {
    return std.math.order(a, b);
}
fn twice(x: i32) i32 {
    return x * 2;
}

fn containers(gpa: Allocator) !usize {
    var list: std.ArrayList(i32) = .empty;
    defer list.deinit(gpa);
    for (0..6) |i| try list.append(gpa, @as(i32, @intCast(i)) - 2);
    _ = list.orderedRemove(1);
    try list.insert(gpa, 0, 77);
    var map = std.AutoHashMap(u32, [2]u8).init(gpa);
    defer map.deinit();
    try map.put(7, .{ 1, 2 });
    try map.put(300, "ab".*);
    _ = map.remove(7);
    var words = std.StringHashMap(usize).init(gpa);
    defer words.deinit();
    var split = std.mem.splitScalar(u8, "one two one", ' ');
    while (split.next()) |word| {
        const spot = try words.getOrPutValue(word, 0);
        spot.value_ptr.* += 1;
    }
    var heap: std.PriorityQueue(u8, void, less) = .empty;
    defer heap.deinit(gpa);
    for ([_]u8{ 5, 1, 9 }) |x| try heap.push(gpa, x);
    const least = heap.pop();
    var ring: std.Deque(u8) = .empty;
    defer ring.deinit(gpa);
    for (0..5) |i| try ring.pushBack(gpa, @intCast(i));
    const front = ring.popFront();
    var seen: std.StaticBitSet(12) = .empty;
    seen.set(3);
    seen.set(11);
    return list.items.len + map.count() + words.count() + heap.items.len + (least orelse 0) + (front orelse 9) + seen.count();
}

fn numbers() i64 {
    var narrow: i3 = -4;
    narrow += 1;
    var bit: u1 = 0;
    bit ^= 1;
    const sign: i1 = -1;
    const wide: i47 = -(1 << 40);
    var huge: u200 = 1;
    huge <<= 150;
    const huger: i300 = -@as(i300, huge);
    const quad: f128 = 1.0 / 3.0;
    const eighty: f80 = -2.5;
    const tiny: f16 = 0.1;
    const level: Level = .high;
    const other: Level = @enumFromInt(7);
    var flags = Flags{ .on = true, .kind = .c, .level = -2, .rest = 200 };
    flags.level += 1;
    flags.rest -= 1;
    const mask: @Vector(8, bool) = .{ true, false, false, true, true, false, true, false };
    const many: [3]u5 = .{ 31, 0, 7 };
    const wrapped = @addWithOverflow(@as(u8, 250), 10);
    const joined = blk: {
        var out: u16 = 0;
        inline for (.{ 1, 2, 3 }) |x| out = out * 10 + x;
        break :blk out;
    };
    const total: f64 = @as(f64, @floatCast(quad)) * 3 + @as(f64, @floatCast(eighty)) + tiny;
    return narrow + sign + @as(i64, bit) + @as(i64, wide) + @as(i64, @intFromFloat(total)) + @intFromEnum(level) + @intFromEnum(other) + flags.level + flags.rest + @intFromBool(mask[3]) + many[0] + wrapped[0] + wrapped[1] + joined + @as(i64, @intCast(@popCount(huge))) + @intFromBool(huger < 0);
}

fn pointers() !usize {
    var storage = [_:0]u8{ 'a', 'b', 'c', 0, 'e' };
    const until: [*:0]u8 = &storage;
    const upto = std.mem.span(until);
    const raw: [*]u8 = &storage;
    raw[1] = 'X';
    const again: *[2]u8 = storage[3..5];
    again[0] = 'd';
    const text: [:0]const u8 = "zero ended";
    const lines = [_][]const u8{ "first", "", "third" };
    const none: ?[]const u8 = null;
    const some: ?[]const u8 = lines[2];
    const double: ??i32 = @as(?i32, null);
    const nothing: ??i32 = null;
    const call: *const fn (i32) i32 = &twice;
    const erased: *const anyopaque = @ptrCast(&lines);
    const c: [*c]const u8 = text.ptr;
    var values = [_]i24{ 1, -2, 3, -4, 5 };
    const parts = half(&values);
    parts.high[0] = 30;
    const empty: []i24 = values[2..2];
    const good = parse("1_2");
    const blank = parse("");
    const bad = parse("1x");
    const dot: Shape = .dot;
    const deep = Shape{ .deep = &.{ .circle = .{ .r = 2 } } };
    var changing: Shape = .{ .named = "n" };
    changing = .{ .circle = .{ .r = 0.5 } };
    const area = measure(dot) + measure(deep) + measure(changing);
    const config = Config{ .tries = 3, .inner = .{ .a = 2 } };
    const best = largest(u8, "hello");
    const least = largest(i32, &.{});
    const failed = if (bad) |_| @as(usize, 0) else |e| @errorName(e).len;
    return upto.len + (some orelse "").len + @intFromBool(none == null) + @intFromBool(double != null) + @intFromBool(nothing == null) + @as(usize, @intCast(call(4))) + @intFromBool(@intFromPtr(erased) != 0) + c[1] + parts.low.len + empty.len + ((try good) orelse 0) + ((try blank) orelse 1) + failed + @as(usize, @intFromFloat(area)) + config.name.len + (best orelse 0) + @as(usize, @intCast(least orelse 0));
}

fn stacks(gpa: Allocator) !u32 {
    var stack = Stack{ .gpa = gpa };
    for (1..4) |i| try stack.push(@intCast(i * i));
    stack.reverse();
    var sum: u32 = 0;
    while (stack.pop()) |x| {
        const before = sum;
        sum = before * 3 + x;
    }
    const matrix = try gpa.alloc([3]i8, 2);
    defer gpa.free(matrix);
    for (matrix, 0..) |*row, r| {
        for (row, 0..) |*cell, k| cell.* = @intCast(r * 3 + k);
    }
    return sum + @as(u32, @intCast(matrix[1][2]));
}

pub fn main() !void {
    var space: [8192]u8 = undefined;
    var fixed = std.heap.FixedBufferAllocator.init(&space);
    const a = try containers(fixed.allocator());
    const b = numbers();
    const c = try pointers();
    const d = try stacks(std.heap.page_allocator);
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    defer arena.deinit();
    const copy = try arena.allocator().dupe(u8, "copied");
    std.debug.print("{d} {d} {d} {d} {s}\n", .{ a, b, c, d, copy });
}
