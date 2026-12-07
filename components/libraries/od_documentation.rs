//! Consultation pure des documents OD, avant capacités, fichiers ou lancement.
use alloc::{format, vec::Vec};
#[allow(dead_code)]
#[path = "../od/src/args.rs"]
mod args;
#[allow(dead_code)]
#[path = "../od/src/engine.rs"]
mod engine;
#[allow(dead_code)]
#[path = "../od/src/float.rs"]
mod float;
#[path = "../od/src/docs.rs"]
pub mod docs;

pub struct Reply { pub stdout: &'static str, pub stderr: Vec<u8>, pub status: u64 }
/// None signifie une invocation métier : aucune autorité n'est alors accordée ici.
pub fn query(argv: &[&str], french: bool, posix: bool) -> Option<Reply> {
    let raw = argv.iter().map(|s| args::Arg(s.as_bytes().to_vec())).collect();
    let result = args::parse_with(raw, |b| (32..127).contains(&b), posix, args::quote_number);
    let (stdout, messages, status) = match result {
        Ok(args::Action::Run(_)) => return None,
        Ok(args::Action::Help(messages)) => (docs::help(french), messages, 0),
        Ok(args::Action::Version(messages)) => (docs::version(french), messages, 0),
        Err(message) => {
            let mut stderr = args::diagnostic_bytes(&format!("od: {message}\n"));
            if args::usage_hint(&message) { stderr.extend_from_slice(b"Try 'od --help' for more information.\n"); }
            return Some(Reply { stdout: "", stderr, status: 1 });
        }
    };
    let mut stderr = Vec::new();
    for message in messages { stderr.extend_from_slice(&args::diagnostic_bytes(&format!("od: {message}\n"))); }
    Some(Reply { stdout, stderr, status })
}

pub fn manual(french: bool) -> &'static str {
    if french { include_str!("../../livraison-od-0240/man-od.md") }
    else { include_str!("../../livraison-od-0240/man-od.en.md") }
}
