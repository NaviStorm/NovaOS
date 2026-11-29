//! Editing actions shared by byte-stream and focused IPC terminals.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Key {
    Home,
    End,
    Up,
    Down,
    Delete,
    Left,
    Right,
    Erase,
    Tab,
    Enter,
    Char(char),
    Cancel,
    Eof,
    Clear,
    Private,
    Remember,
    Invalid,
    Ignore,
}
