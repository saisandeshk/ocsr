// Rust's collections while they change, enums whose empty case hides in the contents, traits, closures and iterators.
use std::cell::{Cell, RefCell};
use std::collections::{BTreeMap, BTreeSet, BinaryHeap, HashMap, HashSet, LinkedList, VecDeque};
use std::cmp::Reverse;
use std::fmt::Display;
use std::rc::{Rc, Weak};
use std::sync::{Arc, Mutex, RwLock, mpsc};

#[derive(Debug, Clone, PartialEq)]
enum Shape { Dot, Circle(f64), Rect { w: u16, h: u16 }, Named(String), Deep(Box<Shape>) }
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
enum Suit { Hearts = 3, Spades = 7 }
#[derive(Debug, Default, Clone)]
struct Config { name: Option<String>, retries: Option<u8>, on: bool, ratio: f32, tags: Vec<&'static str> }
struct List { head: Option<Box<Item>>, len: usize }
struct Item { value: i32, next: Option<Box<Item>> }
#[derive(Debug)]
enum Fault { Empty, Bad(std::num::ParseIntError) }
trait Area { fn area(&self) -> f64; fn name(&self) -> String { String::from("thing") } }
struct Square(f64);
struct Disc { r: f64 }
impl Area for Square { fn area(&self) -> f64 { self.0 * self.0 } }
impl Area for Disc { fn area(&self) -> f64 { 3.0 * self.r * self.r } fn name(&self) -> String { "disc".into() } }

impl List {
    fn push(&mut self, value: i32) {
        let old = self.head.take();
        self.head = Some(Box::new(Item { value, next: old }));
        self.len += 1;
    }
    fn reverse(&mut self) {
        let mut done = None;
        let mut rest = self.head.take();
        while let Some(mut item) = rest {
            rest = item.next.take();
            item.next = done;
            done = Some(item);
        }
        self.head = done;
    }
}

fn collections() -> usize {
    let mut v: Vec<i64> = Vec::new();
    for i in 0..9 {
        v.push(i * i);
    }
    v.retain(|x| x % 2 == 0);
    v.insert(1, -7);
    v.truncate(4);
    let mut ring: VecDeque<u8> = VecDeque::with_capacity(4);
    for i in 0..11 {
        ring.push_back(i);
        if i % 2 == 1 {
            ring.pop_front();
        }
    }
    ring.push_front(99);
    let mut words: HashMap<String, usize> = HashMap::new();
    for word in "one two one three two one".split(' ') {
        *words.entry(word.to_string()).or_insert(0) += 1;
    }
    words.remove("two");
    let mut order: BTreeMap<i32, char> = BTreeMap::new();
    for i in 0..20 {
        order.insert(i * 7 % 20, (b'a' + i as u8) as char);
    }
    order.remove(&3);
    let unique: BTreeSet<Suit> = [Suit::Spades, Suit::Hearts, Suit::Spades].into();
    let odd: HashSet<u16> = (0..8).filter(|x| x % 2 == 1).collect();
    let mut heap = BinaryHeap::from(vec![Reverse(4), Reverse(1), Reverse(9)]);
    let least = heap.pop();
    let mut chain: LinkedList<&str> = LinkedList::new();
    chain.push_back("b");
    chain.push_front("a");
    let grid = vec![vec![0u8; 3]; 2];
    let pairs: Vec<(usize, char)> = "héy".char_indices().collect();
    v.len() + ring.len() + words.len() + order.len() + unique.len() + odd.len() + heap.len() + chain.len() + grid.len() + pairs.len() + least.map_or(0, |x| x.0)
}

fn shapes() -> f64 {
    let mut all = vec![Shape::Dot, Shape::Circle(1.5), Shape::Rect { w: 2, h: 3 }];
    all.push(Shape::Named("a name".to_string()));
    all.push(Shape::Deep(Box::new(Shape::Deep(Box::new(Shape::Rect { w: 1, h: 1 })))));
    let mut sum = 0.0;
    for shape in &all {
        sum += match shape {
            Shape::Dot => 0.0,
            Shape::Circle(r) => r * r,
            Shape::Rect { w, h } if w == h => 1.0,
            Shape::Rect { w, .. } => f64::from(*w),
            Shape::Named(text) => text.len() as f64,
            Shape::Deep(inner) => if let Shape::Deep(x) = &**inner { if **x == Shape::Dot { 0.0 } else { 9.0 } } else { 1.0 },
        };
    }
    all[0] = Shape::Named(String::new());
    let first = all.swap_remove(1);
    let config = Config { name: Some("x".into()), retries: None, tags: vec!["a", "b"], ..Default::default() };
    let other = Config { retries: Some(0), ratio: 0.1, ..config.clone() };
    let areas: Vec<Box<dyn Area>> = vec![Box::new(Square(2.0)), Box::new(Disc { r: 1.0 })];
    let widest = areas.iter().max_by(|a, b| a.area().total_cmp(&b.area())).unwrap();
    sum + widest.area() + widest.name().len() as f64 + areas[0].name().len() as f64 + if first == Shape::Dot { 0.0 } else { 1.0 } + f64::from(other.retries.unwrap_or(9)) + config.tags.len() as f64
}

fn parse(text: &str) -> Result<i32, Fault> {
    if text.is_empty() {
        return Err(Fault::Empty);
    }
    let n = text.trim().parse::<i32>().map_err(Fault::Bad)?;
    Ok(n)
}
fn largest<T: PartialOrd + Copy + Display>(all: &[T]) -> Option<T> {
    let mut best = *all.first()?;
    for &x in all {
        if x > best {
            best = x;
        }
    }
    Some(best)
}

fn owners() -> i32 {
    let mut list = List { head: None, len: 0 };
    for i in 1..4 {
        list.push(i);
    }
    list.reverse();
    let cell = Cell::new(5);
    cell.set(cell.get() + 1);
    let shared = Rc::new(RefCell::new(vec![1, 2]));
    let again = Rc::clone(&shared);
    again.borrow_mut().push(3);
    let weak: Weak<_> = Rc::downgrade(&shared);
    let locked = {
        let look = shared.borrow();
        look.len() as i32
    };
    drop(again);
    let alive = weak.upgrade().is_some();
    let mut count = 0;
    let mut tick = |by: i32| { count += by; count };
    tick(2);
    let ticked = tick(3);
    let name = String::from("moved in");
    let owned = move || name.len() as i32;
    let table: [fn(f64) -> f64; 2] = [f64::sqrt, f64::abs];
    let good = parse(" 12 ");
    let bad = parse("1x");
    let empty = parse("");
    let top = largest(&[1.5, 9.25, -3.0]);
    let none = largest::<i32>(&[]);
    let deadline = std::time::Duration::from_millis(1500);
    list.head.as_ref().map_or(0, |x| x.value) + list.len as i32 + cell.get() + locked + alive as i32 + ticked + owned() + table[0](16.0) as i32
        + good.unwrap_or(0) + bad.is_err() as i32 + matches!(empty, Err(Fault::Empty)) as i32 + top.unwrap_or(0.0) as i32 + none.unwrap_or(1) + deadline.as_secs() as i32
}

fn shared_state() -> i32 {
    let total = Arc::new(Mutex::new(0));
    let mine = Arc::clone(&total);
    std::thread::spawn(move || *mine.lock().unwrap() += 5).join().unwrap();
    let (send, receive) = mpsc::channel();
    send.send(3).unwrap();
    let got: i32 = receive.recv().unwrap();
    let book = RwLock::new(String::from("page"));
    book.write().unwrap().push('s');
    let length = book.read().unwrap().len() as i32;
    *total.lock().unwrap() + got + length
}

fn loops() -> i32 {
    let mut sum = 0;
    for i in 0..3 {
        let kept;
        if i % 2 == 0 {
            kept = i * 10;
        } else {
            kept = -1;
        }
        let label = "fixed";
        let kept = kept + label.len() as i32;
        sum += kept;
    }
    let found = 'outer: loop {
        for i in 0.. {
            if i * i > 50 {
                break 'outer i;
            }
        }
    };
    let text: String = ["a", "b"].iter().map(|x| x.to_uppercase()).collect::<Vec<_>>().join("-");
    sum + found + text.len() as i32
}

fn main() {
    let a = collections();
    let b = shapes();
    let c = owners();
    let d = shared_state();
    let e = loops();
    println!("{a} {b} {c} {d} {e}");
}
