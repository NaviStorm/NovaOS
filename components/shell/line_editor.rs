use super::builtins::console_action;
use super::input::{Input, Key};
use alloc::string::String;
use nova_cli::{
    console::{edit, write},
    runtime as rt, tty,
};
// Fenêtre en octets : le rendu d'un scalaire imprimable occupe au plus sa taille UTF-8.
pub const END_OF_INPUT: u64 = u64::MAX; // Private editor outcome, never returned over the ABI.
const WINDOW: usize = 56;
fn start_at(s: &str, mut i: usize) -> usize {
    while !s.is_char_boundary(i) {
        i += 1
    }
    i
}
pub fn line(
    input: &mut Input,
    history: &super::history::History,
    fs: &mut nova_cli::fileapi::Client,
    aliases: &super::aliases::Aliases,
    prompt: &str,
    private: bool,
) -> rt::Result<String> {
    input.remember = false;
    input.private = private;
    let mut prompt = if private { "[*]> " } else { prompt };
    let window = if !fs.has_ports() {
        (rt::config(2) as usize).saturating_sub(prompt.len() + 1).max(4)
    } else { WINDOW };
    console_action(tty::FRESH_LINE)?;
    write(tty::OUTPUT, prompt)?;
    let mut s = String::new();
    let (mut pos, mut left) = (0, 0);
    let mut invalid = None;
    let mut index = history.len();
    let mut draft = (String::new(), 0);
    let mut last_tab = false;
    loop {
        let key = input.next()?;
        // A release or modifier-only report leaves the last editing action intact.
        if matches!(key, Key::Ignore) { continue; }
        let repeat = last_tab;
        last_tab = matches!(key, Key::Tab);
        match key {
            #[cfg(feature = "nsh-hid-6e")]
            Key::Cancel => { write(tty::OUTPUT, "^C\n")?; return Err(rt::CANCELLED); }
            #[cfg(feature = "nsh-hid-6e")]
            Key::Eof if s.is_empty() => { write(tty::OUTPUT, "\n")?; return Err(END_OF_INPUT); }
            #[cfg(feature = "nsh-hid-6e")]
            Key::Eof if pos < s.len() => { s.remove(pos); }
            #[cfg(feature = "nsh-hid-6e")]
            Key::Clear => {
                console_action(tty::CLEAR_SCREEN)?;
                if input.private { write(tty::OUTPUT, prompt)?; continue; }
            }
            #[cfg(feature = "nsh-hid-6e")]
            Key::Private if s.is_empty() => {
                input.private = true;
                input.remember = false;
                prompt = "[*]> ";
                edit(0)?;
                console_action(tty::ERASE_EOL)?;
                write(tty::OUTPUT, prompt)?;
                continue;
            }
            #[cfg(feature = "nsh-hid-6e")]
            Key::Remember if !input.private => { input.remember = true; continue; }
            Key::Tab if input.private => continue,
            Key::Tab => {
                if !super::completion::complete(fs, aliases, &mut s, &mut pos, repeat)
                    .unwrap_or(false)
                {
                    continue;
                }
            }
            Key::Enter => {
                write(tty::OUTPUT, "\n")?;
                return invalid.map_or(Ok(s), Err);
            }
            Key::Invalid => {
                invalid = Some(rt::BAD_ARGUMENT);
                continue;
            }
            Key::Char(c) => {
                if s.len() + c.len_utf8() > tty::LINE_MAX {
                    invalid = Some(rt::LIMIT);
                    continue;
                }
                s.try_reserve(c.len_utf8()).map_err(|_| rt::NO_MEMORY)?;
                s.insert(pos, c);
                pos += c.len_utf8();
                if input.private { continue; }
                if pos == s.len() && pos - left <= window {
                    write(tty::OUTPUT, &s[pos - c.len_utf8()..])?;
                    continue;
                }
            }
            Key::Home => pos = 0,
            Key::End => pos = s.len(),
            Key::Delete if pos < s.len() => {
                s.remove(pos);
            }
            Key::Up if !input.private && index > 0 => {
                if index == history.len() {
                    draft = (s.clone(), pos);
                }
                index -= 1;
                s = history.get(index).unwrap().clone();
                pos = s.len();
                left = 0;
            }
            Key::Down if !input.private && index < history.len() => {
                index += 1;
                if let Some(entry) = history.get(index) {
                    s = entry.clone();
                    pos = s.len();
                } else {
                    (s, pos) = draft.clone();
                }
                left = 0;
            }
            Key::Erase if pos > 0 => {
                let i = s[..pos].char_indices().next_back().unwrap().0;
                s.remove(i);
                pos = i;
            }
            Key::Left if pos > 0 => {
                pos = s[..pos].char_indices().next_back().unwrap().0;
            }
            Key::Right if pos < s.len() => {
                pos += s[pos..].chars().next().unwrap().len_utf8();
            }
            _ => continue,
        }
        if input.private { continue; }
        if pos < left || pos - left > window {
            left = start_at(&s, pos.saturating_sub(window / 2));
        }
        let mut right = (left + window).min(s.len());
        while !s.is_char_boundary(right) {
            right -= 1
        }
        // Récrire la fenêtre entière évite de compter les colonnes des accents et des idéogrammes.
        edit(0)?;
        console_action(tty::ERASE_EOL)?;
        write(tty::OUTPUT, prompt)?;
        write(tty::OUTPUT, &s[left..right])?;
        edit(0)?;
        write(tty::OUTPUT, prompt)?;
        write(tty::OUTPUT, &s[left..pos])?;
    }
}
