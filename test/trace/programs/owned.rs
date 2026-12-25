// Rust as people write it in exercises: enums with and without room of their own, slices, closures, trait objects,
// generics, iterators, a hand-made future, and what the library gives back.
use std::cell::{Cell, RefCell};
use std::collections::{BTreeMap, BTreeSet, BinaryHeap, HashMap, VecDeque};
use std::fmt::Display;
use std::future::Future;
use std::pin::Pin;
use std::rc::{Rc, Weak};
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll, Waker};

#[derive(Debug, Clone, PartialEq)]
enum Token { Number(f64), Name(String), Op { sign: char, power: u8 }, End }
#[derive(Clone, Copy, PartialEq, Debug)]
enum Way { North, East = 5, South }
enum Tree { Leaf, Node(Box<Tree>, i32, Box<Tree>) }
struct Point<T> { x: T, y: T }
struct Unit;
struct Meters(f64);
union Bits { f: f32, u: u32 }
trait Shape { fn area(&self) -> f64; fn name(&self) -> String { String::from("shape") } }
struct Circle { r: f64 }
struct Square { side: f64, tag: &'static str }
impl Shape for Circle { fn area(&self) -> f64 { 3.0 * self.r * self.r } }
impl Shape for Square { fn area(&self) -> f64 { let a = self.side * self.side; a } fn name(&self) -> String { self.tag.to_string() } }
impl<T: Copy + std::ops::Add<Output = T>> Point<T> { fn sum(&self) -> T { let s = self.x + self.y; s } }
impl Drop for Meters { fn drop(&mut self) { self.0 = -1.0; } }
static LIMIT: i32 = 9;
static mut CALLS: u32 = 0;
const TABLE: [u8; 4] = [1, 2, 3, 4];

fn tokens(text: &str) -> Result<Vec<Token>, String> {
    let mut out = Vec::new();
    for word in text.split(' ') {
        let token = match word.chars().next() {
            Some(c) if c.is_ascii_digit() => Token::Number(word.parse().map_err(|_| format!("bad number {word}"))?),
            Some(c @ ('+' | '*')) => Token::Op { sign: c, power: if c == '*' { 2 } else { 1 } },
            Some(_) => Token::Name(word.to_owned()),
            None => Token::End,
        };
        out.push(token);
    }
    Ok(out)
}
fn grow(tree: Tree, v: i32) -> Tree {
    match tree {
        Tree::Leaf => Tree::Node(Box::new(Tree::Leaf), v, Box::new(Tree::Leaf)),
        Tree::Node(l, k, r) => {
            if v < k { Tree::Node(Box::new(grow(*l, v)), k, r) } else { Tree::Node(l, k, Box::new(grow(*r, v))) }
        }
    }
}
fn depth(tree: &Tree) -> usize {
    if let Tree::Node(l, _, r) = tree {
        let a = depth(l);
        let b = depth(r);
        1 + a.max(b)
    } else {
        0
    }
}
fn largest<T: PartialOrd + Copy>(all: &[T]) -> Option<T> {
    let mut best = *all.first()?;
    for &x in all {
        if x > best {
            best = x;
        }
    }
    Some(best)
}
fn show(x: &dyn Display, n: impl Into<i64>) -> usize {
    let n = n.into();
    let s = format!("{x}/{n}");
    s.len()
}
fn adder(k: i32) -> impl Fn(i32) -> i32 { move |x| x + k }
fn boxed(k: i32) -> Box<dyn FnMut(i32) -> i32> { let mut total = 0; Box::new(move |x| { total += x * k; total }) }
struct Later { left: u32 }
impl Future for Later {
    type Output = u32;
    fn poll(mut self: Pin<&mut Self>, _: &mut Context) -> Poll<u32> {
        if self.left == 0 { return Poll::Ready(7); }
        self.left -= 1;
        Poll::Pending
    }
}
async fn both(n: u32) -> u32 {
    let first = Later { left: n }.await;
    let second = first + 1;
    let third = Later { left: 1 }.await;
    second + third
}
struct Leaf { value: Cell<i32>, parent: RefCell<Weak<Leaf>>, kids: RefCell<Vec<Rc<Leaf>>> }

fn main() {
    let small: i8 = -5;
    let byte = b'z';
    let wide: i128 = -(1 << 100);
    let top = u128::MAX;
    let big = u64::MAX;
    let (letter, yes) = ('é', true);
    let half = 0.5f32;
    let text = "naïve";
    let owned = String::from(text) + "!";
    let cut = &owned[2..4];
    let all = tokens("12 + x * ").unwrap();
    let bad = tokens("1x");
    let mut tree = Tree::Leaf;
    for v in [5, 2, 8] {
        tree = grow(tree, v);
    }
    let deep = depth(&tree);
    let way = Way::East;
    let next = if way == Way::East { Way::South } else { Way::North };
    let p = Point { x: 1.5, y: 2.5 };
    let q = Point { x: small, y: 3 };
    let sum = p.sum();
    let shapes: Vec<Box<dyn Shape>> = vec![Box::new(Circle { r: 1.0 }), Box::new(Square { side: 2.0, tag: "sq" })];
    let mut area = 0.0;
    for s in &shapes {
        let a = s.area();
        area += a + s.name().len() as f64;
    }
    let shape: &dyn Shape = shapes[1].as_ref();
    let add = adder(3);
    let mut count = boxed(2);
    let made = add(4) + count(1) + count(2);
    let mut seen = Vec::new();
    let mut note = |x: i32| seen.push(x * made);
    note(1);
    note(2);
    let best = largest(&[1, 5, 3]);
    let none = largest::<i32>(&[]);
    let some_ref: Option<&i32> = seen.first();
    let boxed_none: Option<Box<i32>> = None;
    let flag: Option<bool> = Some(false);
    let nested: Option<Option<bool>> = Some(None);
    let letter_maybe: Option<char> = None;
    let array = [[1u8; 3]; 2];
    let slice = &array[1][..2];
    let mut change = [3, 1, 2];
    change.sort();
    let (left, right) = change.split_at_mut(1);
    left[0] += right[0];
    let unit = Unit;
    let nothing = ();
    let length = Meters(4.0);
    let raw = Bits { f: 1.0 };
    let bits = unsafe { raw.u };
    let pointer: *const i32 = &change[2];
    let words: HashMap<&str, i32> = [("a", 1)].into_iter().collect();
    let order: BTreeMap<String, Vec<i32>> = BTreeMap::from([("k".to_string(), vec![1, 2])]);
    let unique: BTreeSet<char> = "hello".chars().collect();
    let heap = BinaryHeap::from(vec![1, 5, 2]);
    let mut queue = VecDeque::from([1, 2, 3]);
    queue.push_front(0);
    queue.pop_back();
    let leaf = Rc::new(Leaf { value: Cell::new(3), parent: RefCell::new(Weak::new()), kids: RefCell::new(vec![]) });
    let branch = Rc::new(Leaf { value: Cell::new(5), parent: RefCell::new(Weak::new()), kids: RefCell::new(vec![Rc::clone(&leaf)]) });
    *leaf.parent.borrow_mut() = Rc::downgrade(&branch);
    leaf.value.set(4);
    let mut future = Box::pin(both(1));
    let mut context = Context::from_waker(Waker::noop());
    let mut polls = 0;
    let answer = loop {
        polls += 1;
        if let Poll::Ready(v) = future.as_mut().poll(&mut context) {
            break v;
        }
    };
    unsafe { CALLS += 1 };
    let shown = show(&12, 5i32) + show(&"x", 6i64);
    let evens: Vec<i32> = (1..10).filter(|n| n % 2 == 0).map(|n| n * n).collect();
    let range = 2..=LIMIT;
    let kids = branch.kids.borrow().len() + leaf.parent.borrow().upgrade().map_or(0, |p| p.value.get() as usize);
    println!("{} {} {} {} {}", top, big, byte, letter, half);
    println!("{} {} {:?} {:?} {} {:?} {}", cut, all.len(), bad, next, q.y, best, wide);
    println!("{} {:?} {:?} {:?} {:?} {:?}", yes, none, some_ref, boxed_none, flag, nested);
    println!("{:?} {:?} {} {} {} {}", letter_maybe, slice, bits, length.0, words["a"], unsafe { *pointer });
    println!("{} {} {:?} {} {} {}", order.len(), unique.len(), heap.peek(), queue.len(), answer, polls);
    println!("{} {} {:?} {} {} {} {} {}", shown, evens.len(), range, kids, sum, area, deep, shape.area() + TABLE[1] as f64);
    // Threads come last: whatever is allocated after them stands where it does by chance.
    let shared = Arc::new(Mutex::new(0));
    let threads: Vec<_> = (0..2).map(|i| { let s = Arc::clone(&shared); std::thread::spawn(move || { *s.lock().unwrap() += i; }) }).collect();
    for t in threads {
        t.join().unwrap();
    }
    let _ = (unit, nothing, shared);
}
