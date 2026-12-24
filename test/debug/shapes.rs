use std::collections::HashMap;

#[derive(Debug)]
enum Shape { Circle(f64), Rect { w: f64, h: f64 }, Empty }

struct Point { x: i32, y: i32 }

fn area(s: &Shape) -> f64 {
    match s {
        Shape::Circle(r) => 3.14 * r * r,
        Shape::Rect { w, h } => w * h,
        Shape::Empty => 0.0,
    }
}

fn main() {
    let word = String::from("hello");
    let slice = &word[1..3];
    let v = vec![1, 2, 3];
    let mut ages: HashMap<String, u32> = HashMap::new();
    ages.insert("ada".to_string(), 36);
    let maybe: Option<i32> = Some(4);
    let none: Option<Box<i32>> = None;
    let shapes = [Shape::Circle(1.0), Shape::Rect { w: 2.0, h: 3.0 }, Shape::Empty];
    let p = Point { x: 1, y: -2 };
    let mut total = 0.0;
    for s in shapes.iter() {
        total += area(s);
    }
    println!("{word} {slice} {} {} {:?} {:?} {total} {}", v.len(), ages["ada"], maybe, none, p.x + p.y);
    let i = v.len();
    println!("{}", v[i]);
}
