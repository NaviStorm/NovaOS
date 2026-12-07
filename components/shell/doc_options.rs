//! Traitement local avant la résolution des chemins et le choix des capacités.
use nova_cli::{command::Program, console, documentation, options, runtime as rt, tty};

fn invalid(option: &str, lang: documentation::Language, focused: bool) -> rt::Result<Option<u64>> {
    if focused {
        // A rejected value may be confidential, including on a hidden continuation.
        console::write(tty::ERROR, lang.select("invalid argument\n", "argument invalide\n"))?;
        return Ok(Some(rt::BAD_ARGUMENT));
    }
    console::printable(
        tty::ERROR,
        &alloc::format!("{} {option}\n", lang.select("invalid argument, unsupported option or value:", "argument invalide, option ou valeur non prise en charge :")),
    )?;
    Ok(Some(rt::BAD_ARGUMENT))
}

pub fn answer(name: &str, args: &[&str], lang: documentation::Language, focused: bool) -> rt::Result<Option<u64>> {
    if name == "od" {
        let Some(reply) = nova_cli::od_documentation::query(args, matches!(lang, documentation::Language::French), false) else { return Ok(None); };
        if !reply.stderr.is_empty() {
            if focused { console::write(tty::ERROR, lang.select("invalid argument\n", "argument invalide\n"))?; }
            else { console::write(tty::ERROR, &alloc::string::String::from_utf8_lossy(&reply.stderr))?; }
        }
        console::write(tty::OUTPUT, reply.stdout)?;
        return Ok(Some(reply.status));
    }
    let error_language = if focused { lang } else { documentation::Language::French };
    let Some(page) = documentation::lookup(name) else {
        return Ok(None);
    };
    let end = args.iter().position(|a| *a == "--").unwrap_or(args.len());
    let flags = &args[..end];
    let (help, version, topic) = if let Some(p) = Program::named(name, false) {
        let parsed = match options::parse(p, args) {
            Ok(o) => o,
            Err(_) => return invalid(options::invalid_option(p, args).unwrap_or(name), error_language, focused),
        };
        (parsed.help, parsed.version, &args[..0])
    } else {
        // Le texte qui suit -c appartient au langage de scripts.
        if name == "nsh" && args.first() == Some(&"-c") {
            return Ok(None);
        }
        // Les arguments d’une expression complète sont des données, même si un
        // chemin ou une chaîne porte le nom d’une option documentaire.
        if name == "[" && args.last() == Some(&"]") {
            return Ok(None);
        }
        if name == "test"
            && matches!(
                args,
                ["-n" | "-z" | "-e" | "-f" | "-d", _]
                    | [
                        _,
                        "=" | "==" | "!=" | "-lt" | "-le" | "-eq" | "-ne" | "-ge" | "-gt",
                        _
                    ]
            )
        {
            return Ok(None);
        }
        if (name == "echo" || name == "test" && args.len() == 1)
            && args.first().is_some_and(|word| word.parse::<i64>().is_ok())
        {
            return Ok(None);
        }
        // Après le premier opérande d’echo, tous les mots sont du texte.
        let flags = if name == "echo" {
            &flags[..flags.len().min(1)]
        } else {
            flags
        };
        for &arg in flags {
            let journal_option = name == "journal"
                && matches!(
                    arg,
                    "--level" | "--boot" | "--limit" | "--service" | "--follow"
                );
            let literal_dash = arg == "-" && matches!(name, "echo" | "test");
            if arg.starts_with('-')
                && !literal_dash
                && !matches!(arg, "--help" | "--version")
                && !journal_option
            {
                return invalid(arg, error_language, focused);
            }
        }
        let alias = matches!(name, "service" | "journal") && args == ["help"];
        let topic = if alias || page.topics.is_empty() {
            &args[..0]
        } else {
            &flags[..flags
                .iter()
                .position(|a| a.starts_with('-'))
                .unwrap_or(flags.len())]
        };
        (
            alias || flags.contains(&"--help"),
            flags.contains(&"--version"),
            topic,
        )
    };
    let text = if help {
        let Some(text) = page.render(topic, false, lang) else {
            return invalid(error_language.select("unknown subcommand", "sous-commande inconnue"), error_language, focused);
        };
        text
    } else if version {
        page.version(lang)
    } else {
        return Ok(None);
    };
    console::write(tty::OUTPUT, &text)?;
    Ok(Some(0))
}
