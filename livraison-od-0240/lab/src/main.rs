//! Provisionnement hors ligne de copies fictives par les API existantes.
use novafs::{Engine, Ids, Kind, Mode, device::FileImage};
use novaos_identity::{
    Authority, Registry, created_user,
    distribution::{Action, Machine, public_key},
    lab::Ledger,
    policy::{Origin, READ},
};
use std::{
    env,
    fs::{self, OpenOptions},
    path::Path,
};
fn main() {
    let a: Vec<_> = env::args().collect();
    let repeat: usize = a.get(7).map(|s| s.parse().unwrap()).unwrap_or(1);
    assert!(matches!(repeat, 1 | 12));
    let input = include_bytes!("../../corpus-native.bin").repeat(repeat);
    let root = Path::new(&a[1]);
    let sector = a[2].parse().unwrap();
    let machine = if a[3] == "aarch64" {
        Machine::Aarch64
    } else {
        Machine::X86_64
    };
    let open = |name, n| {
        FileImage::from_file(
            OpenOptions::new()
                .read(true)
                .write(true)
                .open(root.join(name))
                .unwrap(),
            n,
            sector,
        )
        .unwrap()
    };
    let mut ledger = Ledger::new(open("autorite.raw", 12));
    let mut volume = Engine::mount_current(
        open("identites.p9", 512),
        Ids {
            fs: [8; 16],
            lv: [9; 16],
        },
        Mode::ReadWrite,
    )
    .unwrap();
    assert_eq!(
        ledger.current().unwrap().generation,
        6,
        "genèse attendue avant dossier de test"
    );
    let root_id = volume.root_id();
    let directory = volume
        .create_at(root_id, "travail", Kind::Directory)
        .unwrap()
        .id;
    let data = volume
        .create_at(directory, "donnees.tsv", Kind::File)
        .unwrap()
        .id;
    volume
        .prepare_write_id(data, 0, &input)
        .unwrap()
        .commit()
        .unwrap();
    assert_eq!(volume.read_id(data, 0, input.len()).unwrap(), input);
    let owner = {
        let registry = Registry::open(&mut volume, &mut ledger, [7; 16]).unwrap();
        created_user(&registry.outcome([1; 16]).unwrap().unwrap())
    };
    let mut seal = Vec::from(*b"NXScope1");
    seal.extend_from_slice(&owner);
    seal.extend_from_slice(&directory.to_le_bytes());
    seal.extend_from_slice(&data.to_le_bytes());
    let marker = volume
        .create_at(root_id, "\u{1f}NXScope", Kind::File)
        .unwrap()
        .id;
    volume
        .prepare_write_id(marker, 0, &seal)
        .unwrap()
        .commit()
        .unwrap();
    let key = public_key(&fs::read(&a[4]).unwrap().try_into().unwrap()).unwrap();
    let head = ledger.current().unwrap();
    let mut registry = Registry::open(&mut volume, &mut ledger, [7; 16]).unwrap();
    registry
        .bind_folder(head, owner, directory, &seal, [200; 16])
        .unwrap();
    for (request, path) in [(201, &a[5]), (202, &a[6])] {
        let grant = registry.grant_attested(owner).unwrap();
        registry
            .publish_package(
                grant,
                [request; 16],
                Action::Install,
                &key,
                machine,
                &fs::read(path).unwrap(),
            )
            .unwrap();
    }
    for (request, name) in [(203, "od"), (204, "cat")] {
        let grant = registry.grant_attested(owner).unwrap();
        let app = registry
            .load_package(grant, &key, machine, name)
            .unwrap()
            .principal
            .unwrap();
        registry
            .set_permission(
                grant,
                owner,
                directory,
                app,
                Origin::Direct,
                READ,
                [request; 16],
            )
            .unwrap();
    }
    drop(registry);
    assert_eq!(ledger.current().unwrap().generation, 11);
    volume.unmount().unwrap();
    println!("OD et cat vérifiés ; dossier fictif en lecture seule, génération 11");
}
