#[path = "../../../../../abi/input.rs"] mod input;
fn main() {
    let bytes = [1, 1, 4, 2, 9, 0, 0, 0];
    let (generation, event) = input::Event::decode(&bytes).unwrap();
    assert!(input::Route::default().accept(generation));
    assert_eq!(event.edge, input::Edge::Down);
}
