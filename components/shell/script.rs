use super::{
    aliases::Aliases,
    builtins, executor, glob,
    lexer::{self, Word},
    parser::{self, Command, List},
    paths,
};
use alloc::{
    collections::BTreeMap,
    string::{String, ToString},
    vec::Vec,
};
use nova_cli::{command::Program, console, fileapi::Client, protocol as w, runtime as rt, tty};

const STEPS: usize = 1024;
const FRAMES: usize = 4;
const VAR_BYTES: usize = 4096;

#[derive(Default)]
pub struct Frame {
    vars: BTreeMap<String, (String, bool)>,
    pub(super) aliases: Aliases,
    pub status: u64,
}
impl Frame {
    pub fn language(&self) -> nova_cli::documentation::Language {
        nova_cli::documentation::Language::from_tag(self.vars.get("LANG").map(|(v, _)| v.as_str()))
    }
    pub fn set_language(&mut self, fr: bool) -> rt::Result<()> {
        self.set("LANG", if fr { "fr" } else { "en" }, true)
    }
    fn child(&self) -> Self {
        Self {
            vars: self
                .vars
                .iter()
                .filter(|(_, (_, export))| *export)
                .map(|(k, v)| (k.clone(), v.clone()))
                .collect(),
            ..Self::default()
        }
    }
    fn set(&mut self, name: &str, value: &str, export: bool) -> rt::Result<()> {
        if !lexer::identifier(name) {
            return Err(rt::BAD_ARGUMENT);
        }
        let prev = self.vars.get(name);
        let used: usize = self.vars.iter().map(|(k, (v, _))| k.len() + v.len()).sum();
        if (prev.is_none() && self.vars.len() >= 32)
            || used - prev.map_or(0, |(v, _)| name.len() + v.len()) + name.len() + value.len()
                > VAR_BYTES
        {
            return Err(rt::LIMIT);
        }
        let inherit = export || prev.is_some_and(|(_, e)| *e);
        self.vars.insert(name.into(), (value.into(), inherit));
        Ok(())
    }
    fn word(&self, raw: &str, pid: &str) -> rt::Result<Word> {
        let status = self.status.to_string();
        lexer::expand(raw, |s| match s {
            "?" => &status,
            "$" => pid,
            name => self.vars.get(name).map_or("", |(v, _)| v.as_str()),
        })
    }
}
#[derive(Clone, Copy)]
pub enum Flow {
    Status(u64),
    Exit(u64),
    Return(u64),
    Break,
    Continue,
}
pub struct Engine<'a> {
    fs: &'a mut Client,
    test: bool,
    pid: String,
    left: usize,
    history: &'a super::history::History,
    #[cfg(feature = "nsh-hid-6e")]
    pub input: Option<&'a mut super::input::Input>,
}
impl<'a> Engine<'a> {
    pub fn new(
        fs: &'a mut Client,
        test: bool,
        history: &'a super::history::History,
    ) -> rt::Result<Self> {
        Ok(Self {
            fs,
            test,
            pid: rt::value(rt::call(rt::PROCESS_ID, 0, 0, 0))?.to_string(),
            left: STEPS,
            history,
            #[cfg(feature = "nsh-hid-6e")]
            input: None,
        })
    }
    fn focused(&self) -> bool {
        #[cfg(feature = "nsh-hid-6e")]
        if self.input.is_some() { return true; }
        !self.fs.has_ports()
    }

    fn step(&mut self) -> rt::Result<()> {
        #[cfg(feature = "nsh-hid-6e")]
        if let Some(input) = &mut self.input { input.interrupt()?; }
        self.left = self.left.checked_sub(1).ok_or(rt::LIMIT)?;
        Ok(())
    }
    pub fn list(
        &mut self,
        frame: &mut Frame,
        list: &List,
        depth: usize,
        loops: usize,
    ) -> rt::Result<Flow> {
        for chain in list {
            for term in chain {
                if term.when.is_some_and(|ok| ok != (frame.status == 0)) {
                    continue;
                }
                self.step()?;
                let result = match self.command(frame, &term.command, depth, loops) {
                    Err(e)
                        if !matches!(e, rt::LIMIT | rt::REVOKED | rt::CLOSED | rt::NO_MEMORY | rt::CANCELLED) =>
                    {
                        console::write(
                            tty::ERROR,
                            &super::error_text(frame.language(), e, !self.focused()),
                        )?;
                        Flow::Status(e)
                    }
                    other => other?,
                };
                let Flow::Status(s) = result else {
                    return Ok(result);
                };
                frame.status = if term.negate { u64::from(s == 0) } else { s };
            }
        }
        Ok(Flow::Status(frame.status))
    }
    fn command(
        &mut self,
        f: &mut Frame,
        cmd: &Command,
        depth: usize,
        loops: usize,
    ) -> rt::Result<Flow> {
        match cmd {
            Command::Pipe(left, right) => {
                if !self.fs.has_ports() { return Err(rt::DENIED); }
                let consumer = match right[0] {
                    "head" => executor::PipeReader::FirstLine,
                    "wc" => executor::PipeReader::Count,
                    _ => return Err(rt::BAD_ARGUMENT),
                };
                let (_, reader_name, options) = consumer.spec();
                let mut stages = Vec::new();
                for (raw, expected) in [(left, "cat"), (right, reader_name)] {
                    let name = f.word(raw[0], &self.pid)?.text;
                    let mut words = self.words(f, &raw[1..])?;
                    let name = f.aliases.expand(name, &mut words, |s| f.word(s, &self.pid))?;
                    if name != expected { return Err(rt::BAD_ARGUMENT); }
                    stages.push(words);
                }
                // L'aide publique et les options invalides précèdent les accès P9.
                let lang = nova_cli::documentation::Language::from_tag(
                    f.vars.get("LANG").map(|(tag, _)| tag.as_str()));
                for (name, words) in ["cat", reader_name].into_iter().zip(&stages) {
                    let literal: Vec<_> = words.iter().map(|w| {
                        if glob::has_pattern(w) { "0" } else { w.text.as_str() }
                    }).collect();
                    if let Some(code) = super::doc_options::answer(name, &literal, lang, !self.fs.has_ports())? {
                        return Ok(Flow::Status(code));
                    }
                }
                if !stages[1].iter().map(|w| w.text.as_str()).eq(options.iter().copied()) {
                    return Err(rt::BAD_ARGUMENT);
                }
                let args = glob::arguments(self.fs, &stages[0])?;
                executor::pipeline(self.fs, &args, consumer, self.test, executor::PipeTrial::Normal).map(Flow::Status)
            }
            Command::Simple(words) => self.simple(f, words, depth, loops),
            Command::If(arms, other) => {
                for (cond, body) in arms {
                    match self.list(f, cond, depth, loops)? {
                        Flow::Status(0) => return self.list(f, body, depth, loops),
                        Flow::Status(_) => (),
                        flow => return Ok(flow),
                    }
                }
                if other.is_empty() {
                    Ok(Flow::Status(0))
                } else {
                    self.list(f, other, depth, loops)
                }
            }
            Command::While(cond, body) => {
                let mut last = 0;
                loop {
                    match self.list(f, cond, depth, loops + 1)? {
                        Flow::Status(0) => (),
                        Flow::Status(_) => break,
                        Flow::Break => return Ok(Flow::Status(0)),
                        Flow::Continue => {
                            last = 0;
                            continue;
                        }
                        flow => return Ok(flow),
                    }
                    match self.list(f, body, depth, loops + 1)? {
                        Flow::Status(n) => last = n,
                        Flow::Break => return Ok(Flow::Status(0)),
                        Flow::Continue => {
                            last = 0;
                            continue;
                        }
                        flow => return Ok(flow),
                    }
                }
                Ok(Flow::Status(last))
            }
            Command::For(name, raw, body) => {
                let words = self.words(f, raw)?;
                let mut last = 0;
                for val in glob::arguments(self.fs, &words)? {
                    f.set(name, &val, false)?;
                    match self.list(f, body, depth, loops + 1)? {
                        Flow::Status(n) => last = n,
                        Flow::Break => return Ok(Flow::Status(0)),
                        Flow::Continue => {
                            last = 0;
                            continue;
                        }
                        flow => return Ok(flow),
                    }
                }
                Ok(Flow::Status(last))
            }
        }
    }
    fn words(&self, f: &Frame, raw: &[&str]) -> rt::Result<Vec<Word>> {
        let mut bytes = 1;
        raw.iter()
            .map(|s| {
                let w = f.word(s, &self.pid)?;
                bytes += w.text.len() + 2;
                if bytes > tty::ARG_MAX {
                    return Err(rt::LIMIT);
                }
                Ok(w)
            })
            .collect()
    }
    fn simple(
        &mut self,
        f: &mut Frame,
        raw: &[&str],
        depth: usize,
        loops: usize,
    ) -> rt::Result<Flow> {
        if let Some((name, value)) = raw[0].split_once('=')
            && lexer::identifier(name)
        {
            if raw.len() != 1 {
                return Err(rt::BAD_ARGUMENT);
            }
            f.set(name, &f.word(value, &self.pid)?.text, false)?;
            return Ok(Flow::Status(0));
        }
        let name = f.word(raw[0], &self.pid)?.text;
        let mut words = self.words(f, &raw[1..])?;
        let name = f
            .aliases
            .expand(name, &mut words, |s| f.word(s, &self.pid))?;
        // Les consultations OD sont résolues avant sélection de capacités ou accès P9.
        if name == "od" {
            let literal: Vec<_> = words.iter().map(|w| w.text.as_str()).collect();
            if let Some(code) = super::doc_options::answer(&name, &literal, f.language(), self.focused())? {
                return Ok(Flow::Status(code));
            }
        }
        #[cfg(feature = "nsh-hid-6e")]
        if !self.fs.has_ports() && let Some(program) = Program::named(&name, false)
            && let [word] = words.as_slice() && matches!(word.text.as_str(), "--help" | "--version")
        {
            return executor::document(program, word.text == "--help", f.language()).map(Flow::Status);
        }
        if !self.fs.has_ports() && !builtins::FOCUSED_COMMANDS.split_whitespace().any(|n| n == name) {
            if builtins::COMMANDS.split_whitespace().any(|n| n == name) || name.starts_with('@') || name.contains('/') {
                return Err(rt::DENIED);
            }
            console::write(tty::ERROR, f.language().select("unknown command\n", "commande inconnue\n"))?;
            return Ok(Flow::Status(127));
        }
        let page = nova_cli::documentation::lookup(&name);
        let probe = self.test && option_env!("NOVA_DOC_TRACE") == Some("1") && name == "@probe";
        if page.is_some() || probe {
            let language = nova_cli::documentation::Language::from_tag(
                f.vars.get("LANG").map(|(tag, _)| tag.as_str()),
            );
            let expand_operand = Program::named(&name, false).is_some() || name == "echo";
            // Un motif actif peut produire un fichier ou un compte numérique.
            // Vérifier les options explicites avant toute résolution sur NovaFS.
            // execute valide ensuite les vrais arguments développés.
            let literal: Vec<_> = words.iter().map(|word| {
                if expand_operand && glob::has_pattern(word) { "0" } else { word.text.as_str() }
            }).collect();
            if probe && let ["documentation", app, option @ ("--help" | "--version")] = literal.as_slice()
                && let Some(program) = Program::named(app, false)
                && nova_cli::documentation::lookup(app).is_some()
            {
                return executor::document(program, *option == "--help", language).map(Flow::Status);
            }
            let focused = self.focused();
            if let Some(code) = super::doc_options::answer(&name, &literal, language, focused)? {
                if !self.fs.has_ports() && code == 0 && name == "nsh" && literal == ["--help"] {
                    builtins::focused_help(language)?;
                }
                if self.test && Program::named(&name, false).is_some() {
                    console::write(tty::OUTPUT, &alloc::format!("[statut sortie {code}]\n"))?;
                }
                return Ok(Flow::Status(code));
            }
            if name == "df" {
                if !literal.is_empty() && literal != ["--"] { return Err(rt::BAD_ARGUMENT); }
                if !self.fs.has_ports() { return Err(rt::DENIED); }
                let info = self.fs.info()?;
                if w::length(&info) != 83 { return Err(w::CORRUPT); }
                let p = w::PAYLOAD;
                let block_size = u32::from_le_bytes(info[p+36..p+40].try_into().unwrap());
                let capacity = w::word(&info, p+40);
                let available = w::word(&info, p+48);
                if block_size == 0 || available > capacity { return Err(w::CORRUPT); }
                let labels = language.select("Volume Block_bytes Total_blocks Available_blocks", "Volume Octets_bloc Blocs_totaux Blocs_disponibles");
                console::write(tty::OUTPUT, &alloc::format!("{labels}\nNovaFS {block_size} {capacity} {available}\n"))?;
                return Ok(Flow::Status(0));
            }
            if name == "man" {
                let args = literal.strip_prefix(&["--"]).unwrap_or(&literal);
                if focused {
                    let Some((name, topic)) = args.split_first() else { return Err(rt::BAD_ARGUMENT); };
                    let page = nova_cli::documentation::lookup(name)
                        .and_then(|page| page.render(topic, true, language)).ok_or(w::NOT_FOUND)?;
                    console::write(tty::OUTPUT, &page)?;
                    if *name == "nsh" && !self.fs.has_ports() { builtins::focused_help(language)?; }
                    return Ok(Flow::Status(0));
                }
                return super::manual::open(args, language)
                    .map(Flow::Status);
            }
        }
        if matches!(name.as_str(), "help" | "history" | "clear" | "ps" | "top" | "true" | "false"
            | "exit" | "return" | "break" | "continue" | "echo" | "test" | "["
            | "export" | "unset" | "alias" | "unalias")
            && words.first().is_some_and(|w| w.text == "--")
        {
            words.remove(0);
        }
        if self.test && name == "@probe" && words.len() == 2 {
            let probe = words[0].text.as_str();
            let (reader, probe) = match probe.strip_prefix("pipe-head-") {
                Some(name) => (executor::PipeReader::FirstLine, name),
                None => (executor::PipeReader::Count, probe.strip_prefix("pipe-").unwrap_or("")),
            };
            let trial = match probe {
                "lecteur" if matches!(reader, executor::PipeReader::FirstLine) => Some(executor::PipeTrial::ReaderWait),
                "retrait-lecteur" if matches!(reader, executor::PipeReader::FirstLine) => Some(executor::PipeTrial::ReaderRevoke),
                "acquitte" if matches!(reader, executor::PipeReader::FirstLine) => Some(executor::PipeTrial::Pressure),
                "pression" => Some(executor::PipeTrial::Pressure),
                "fermeture" => Some(executor::PipeTrial::Early),
                "revocation" => Some(executor::PipeTrial::Revoke),
                "sortie" if matches!(reader, executor::PipeReader::FirstLine) => Some(executor::PipeTrial::OutputDenied),
                "admission" => Some(executor::PipeTrial::Admission),
                _ => None,
            };
            if let Some(trial) = trial {
                return executor::pipeline(self.fs, core::slice::from_ref(&words[1].text), reader, true, trial).map(Flow::Status);
            }
        }
        match name.as_str() {
            "alias" => {
                f.aliases.define(&words, depth != 0)?;
                return Ok(Flow::Status(0));
            }
            "unalias" => {
                f.aliases.remove(&words)?;
                return Ok(Flow::Status(0));
            }
            "export" | "unset" => {
                if words.is_empty() || words.iter().any(|word| {
                    let key = if name == "export" {
                        word.text.split('=').next().unwrap_or("")
                    } else {
                        &word.text
                    };
                    !lexer::identifier(key)
                }) {
                    return Err(rt::BAD_ARGUMENT);
                }
                for word in &words {
                    if name == "unset" {
                        f.vars.remove(&word.text);
                    } else if let Some((key, value)) = word.text.split_once('=') {
                        f.set(key, value, true)?
                    } else if let Some((_, export)) = f.vars.get_mut(&word.text) {
                        *export = true
                    } else {
                        f.set(&word.text, "", true)?
                    }
                }
                return Ok(Flow::Status(0));
            }
            _ => (),
        }
        let args = glob::arguments(self.fs, &words)?;
        let argv: Vec<_> = args.iter().map(String::as_str).collect();
        let code = match name.as_str() {
            "resolve" => {
                let mut cmd=Vec::with_capacity(argv.len()+1);
                cmd.push("resolve");cmd.extend_from_slice(&argv);
                super::netctl::command(&cmd,f.language()==nova_cli::documentation::Language::French)?
            }
            "netctl" => super::netctl::command(&argv,f.language()==nova_cli::documentation::Language::French)?,
            "journal" => super::journal::command(&argv)?,
            "service" => super::services::command(&argv)?,
            "@services" if depth == 0 => {
                super::services::run(&argv)?;
                0
            }
            "@services" => return Err(rt::DENIED),
            "exit" | "return" => {
                let n = match argv.as_slice() {
                    [] if depth == 0 => 0,
                    [] => f.status,
                    [s] => s.parse::<u8>().map_err(|_| rt::BAD_ARGUMENT)? as u64,
                    _ => return Err(rt::BAD_ARGUMENT),
                };
                return match name.as_str() {
                    "exit" => Ok(Flow::Exit(n)),
                    _ if depth > 0 => Ok(Flow::Return(n)),
                    _ => Err(rt::BAD_ARGUMENT),
                };
            }
            "break" | "continue" => {
                if loops == 0 || !args.is_empty() {
                    return Err(rt::BAD_ARGUMENT);
                }
                f.status = 0;
                return Ok(if name == "break" {
                    Flow::Break
                } else {
                    Flow::Continue
                });
            }
            "clear" | "history" | "help" | "ps" | "top" => {
                if !args.is_empty() {
                    return Err(rt::BAD_ARGUMENT);
                }
                match name.as_str() {
                    "clear" => builtins::console_action(tty::CLEAR_SCREEN)?,
                    "help" => {
                        console::write(tty::OUTPUT, builtins::available(self.fs))?;
                        console::write(tty::OUTPUT, "\n")?;
                        if !self.fs.has_ports() { builtins::focused_help(f.language())?; }
                    }
                    "history" if depth == 0 => {
                        for i in 0..self.history.len() {
                            console::printable(
                                tty::OUTPUT,
                                &alloc::format!("{}  {}\n", i + 1, self.history.get(i).unwrap()),
                            )?;
                        }
                    }
                    "history" => return Err(rt::DENIED),
                    "ps" | "top" => builtins::monitor(name == "top")?,
                    _ => unreachable!(),
                }
                0
            }
            "echo" => {
                console::printable(tty::OUTPUT, &args.join(" "))?;
                console::write(tty::OUTPUT, "\n")?;
                0
            }
            "test" | "[" => {
                let operands = if name == "[" {
                    argv.strip_suffix(&["]"]).ok_or(rt::BAD_ARGUMENT)?
                } else {
                    &argv
                };
                u64::from(!self.test_expr(operands)?)
            }
            "true" | "false" if args.is_empty() => u64::from(name == "false"),
            "cd" => {
                builtins::cd(self.fs, &args)?;
                0
            }
            "nsh" => match argv.as_slice() {
                ["-c", src] => self.script(f, src, depth)?,
                ["--", path] => self.file(f, path, depth, false)?,
                [path] if !path.starts_with('-') => self.file(f, path, depth, false)?,
                _ => return Err(rt::BAD_ARGUMENT),
            },
            _ if let Some(p) = Program::named(&name, self.test) => {
                executor::execute(self.fs, p, &args, self.test)?
            }
            _ if name.contains('/') && args.is_empty() => match self.file(f, &name, depth, true) {
                Err(w::NOT_FOUND) => {
                    console::write(tty::ERROR, "commande inconnue\n")?;
                    127
                }
                v => v?,
            },
            _ => {
                console::write(tty::ERROR, "commande inconnue\n")?;
                127
            }
        };
        Ok(Flow::Status(code))
    }
    fn test_expr(&mut self, words: &[&str]) -> rt::Result<bool> {
        let num = |s: &str| s.parse::<i64>().map_err(|_| rt::BAD_ARGUMENT);
        Ok(match words {
            [] => false,
            [s] => !s.is_empty(),
            ["-n", s] => !s.is_empty(),
            ["-z", s] => s.is_empty(),
            [kind @ ("-e" | "-f" | "-d"), path] => {
                let st = paths::resolve(self.fs, path)
                    .and_then(|p| self.fs.at(w::LOOKUP_AT, 0, p.as_bytes(), 0));
                match st {
                    Err(w::NOT_FOUND | w::NOT_DIR) => false,
                    Err(e) => return Err(e),
                    Ok(st) => {
                        *kind == "-e" || st[w::PAYLOAD + 24] == if *kind == "-d" { 2 } else { 1 }
                    }
                }
            }
            [a, op, b] => match *op {
                "=" | "==" => a == b,
                "!=" => a != b,
                "-lt" => num(a)? < num(b)?,
                "-le" => num(a)? <= num(b)?,
                "-eq" => num(a)? == num(b)?,
                "-ne" => num(a)? != num(b)?,
                "-ge" => num(a)? >= num(b)?,
                "-gt" => num(a)? > num(b)?,
                _ => return Err(rt::BAD_ARGUMENT),
            },
            _ => return Err(rt::BAD_ARGUMENT),
        })
    }
    fn file(&mut self, f: &Frame, path: &str, depth: usize, direct: bool) -> rt::Result<u64> {
        if depth >= FRAMES {
            return Err(rt::LIMIT);
        }
        let path = paths::resolve(self.fs, path)?;
        let source = paths::read_text(self.fs, &path, lexer::SOURCE_MAX)?;
        if direct || source.starts_with("#!") {
            if source.lines().next() != Some("#!/bin/nsh") {
                return Err(rt::BAD_ARGUMENT);
            }
        }
        self.script(f, &source, depth)
    }
    fn script(&mut self, outer: &Frame, src: &str, depth: usize) -> rt::Result<u64> {
        if depth >= FRAMES {
            return Err(rt::LIMIT);
        }
        let program = parser::parse(src).map_err(|e| e.status())?;
        let cwd = if self.fs.has_ports() { Some(self.fs.directory(0, b".", w::DIR_ALL)?) } else { None };
        let result = self.list(&mut outer.child(), &program, depth + 1, 0);
        if let Some(cwd) = cwd {
            let restore = self.fs.simple(w::CHDIR, cwd);
            self.fs.simple(w::DIR_CLOSE, cwd)?;
            restore?;
        }
        match result? {
            Flow::Status(n) | Flow::Return(n) | Flow::Exit(n) => Ok(n),
            _ => Err(rt::BAD_ARGUMENT),
        }
    }
}
