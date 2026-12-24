use std::cell::RefCell;
use std::collections::{BTreeMap, HashMap, HashSet, VecDeque};
use std::rc::Rc;

#[derive(Debug)]
struct Node { value: i32, next: Option<Box<Node>> }
struct Tree { key: i32, left: Option<Box<Tree>>, right: Option<Box<Tree>> }
enum Shape { Dot, Circle(f64), Rect { w: u32, h: u32 } }

fn push(head: Option<Box<Node>>, value: i32) -> Option<Box<Node>> {
    let n = Box::new(Node { value, next: head });
    Some(n)
}
fn insert(t: Option<Box<Tree>>, key: i32) -> Option<Box<Tree>> {
    match t {
        None => Some(Box::new(Tree { key, left: None, right: None })),
        Some(mut n) => {
            if key < n.key { n.left = insert(n.left.take(), key); } else { n.right = insert(n.right.take(), key); }
            Some(n)
        }
    }
}
fn area(s: &Shape) -> f64 {
    match s { Shape::Dot => 0.0, Shape::Circle(r) => r * r * 3.0, Shape::Rect { w, h } => (*w as f64) * (*h as f64) }
}
fn main() {
    let mut list = None;
    for i in 0..3 { list = push(list, i * 10); }
    let mut tree = None;
    for k in [5, 2, 8, 1] { tree = insert(tree, k); }
    let mut v = vec![3, 1, 2];
    v.sort();
    let name = String::from("ada");
    let part = &name[1..];
    let slice = &v[1..];
    let shapes = [Shape::Dot, Shape::Circle(2.0), Shape::Rect { w: 2, h: 5 }];
    let total: f64 = shapes.iter().map(area).sum();
    let mut ages: HashMap<String, u32> = HashMap::new();
    ages.insert("bob".to_string(), 7);
    let seen: HashSet<i32> = [4].into_iter().collect();
    let sorted: BTreeMap<i32, char> = (0..40).rev().map(|i| (i, (b'a' + (i % 26) as u8) as char)).collect();
    let queue: VecDeque<i32> = [1, 2, 3].into_iter().collect();
    let shared = Rc::new(RefCell::new(5));
    let again = Rc::clone(&shared);
    *again.borrow_mut() += 1;
    let maybe: Option<i32> = Some(4);
    let nothing: Option<i32> = None;
    let fine: Result<i32, String> = Ok(3);
    let words = vec!["x".to_string(), "yy".to_string()];
    let pair = (1, 'z', true);
    let nested = vec![vec![1], vec![2, 3]];
    println!("{} {} {} {:?} {}", total, part, v.len(), maybe, words.len());
    let _ = (&list, &tree, &ages, &seen, &sorted, &queue, &nothing, &fine, &pair, &nested, slice, shared);
}
