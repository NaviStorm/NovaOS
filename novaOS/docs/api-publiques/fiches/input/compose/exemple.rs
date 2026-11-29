#[path = "../../../../../user/input/hid.rs"] mod hid;
#[path = "../../../../../user/input/layout.rs"] mod layout;
fn main() {
    let key = hid::Event { usage: 4, edge: hid::Edge::Down, modifiers: 0 };
    layout::Composer::default().text(layout::Layout::Fr, key, |c| assert_eq!(c, 'q'));
}
