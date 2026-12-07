// SPDX-License-Identifier: MIT
use novalogs_qualification::{disposition::{examiner, Erreur, Secteur}, origine::{Origine, OCTETS}};
use std::{collections::BTreeMap, process::Command, sync::OnceLock};
type Remise = [u8; OCTETS];

fn modele(blocs: u64) -> BTreeMap<u64, Secteur> {
    // Référence indépendante écrite par le générateur FAT/GPT historique, sans image sur disque.
    let script = "from implantation import creer\nfrom support import gpt\nimport sys,struct\nm=gpt(int(sys.argv[1])); m.update(creer()[0])\nfor lba,data in sorted(m.items()):\n for i in range(0,len(data),512): sys.stdout.buffer.write(struct.pack('<Q',lba+i//512)+data[i:i+512].ljust(512,b'\\0'))";
    let p = Command::new("python3").args(["-B","-c",script,&blocs.to_string()])
        .current_dir(env!("CARGO_MANIFEST_DIR")).output().unwrap();
    assert!(p.status.success(), "{}", String::from_utf8_lossy(&p.stderr));
    assert_eq!(p.stdout.len() % 520, 0);
    p.stdout.chunks_exact(520).map(|p| (u64::from_le_bytes(p[..8].try_into().unwrap()),
        p[8..].try_into().unwrap())).collect()
}
const NB: u64 = 68 << 11;
fn modele_min() -> &'static BTreeMap<u64, Secteur> {
    static M: OnceLock<BTreeMap<u64, Secteur>> = OnceLock::new();
    M.get_or_init(|| modele(NB))
}

fn remise(m: &BTreeMap<u64, Secteur>, blocs: u64, usb: &[u8]) -> Remise {
    let mut p = [0; OCTETS];
    p[..8].copy_from_slice(b"NVUSB001");
    p[11] = 0x10;
    p[12..16].copy_from_slice(&0x000d1b36u32.to_le_bytes());
    p[16..20].copy_from_slice(&0x0c033001u32.to_le_bytes());
    p[20..24].copy_from_slice(&512u32.to_le_bytes());
    p[24..32].copy_from_slice(&(blocs-1).to_le_bytes());
    let entree = &m[&2];
    let premier = u64::from_le_bytes(entree[32..40].try_into().unwrap());
    let fin = u64::from_le_bytes(entree[40..48].try_into().unwrap());
    p[32..40].copy_from_slice(&(fin-premier).to_le_bytes());
    let n = 56+usb.len();
    p[56..n].copy_from_slice(usb);
    let hd = &mut p[n..n+46];
    hd[..8].copy_from_slice(&[4,1,42,0,1,0,0,0]);
    hd[8..16].copy_from_slice(&premier.to_le_bytes());
    hd[16..24].copy_from_slice(&(1+fin-premier).to_le_bytes());
    hd[24..40].copy_from_slice(&entree[16..32]);
    hd[40..46].copy_from_slice(&[2,2,127,255,4,0]);
    p[48..50].copy_from_slice(&((usb.len()+46) as u16).to_le_bytes());
    p
}

const PORT: [u8; 6] = [3,5,6,0,0,0];

#[test]
fn route_lun_et_fonction() {
    let p = remise(modele_min(),NB,&PORT);
    let o = Origine::lire(&p).unwrap();
    assert_eq!((o.profondeur,o.lun),(1,None));
    let f = (0,0,0x10,o.ident,o.classe_revision);
    assert_eq!(o.fonction([f].into_iter()),Ok(0));
    assert!(o.fonction([f,f].into_iter()).is_err());
    assert!(o.fonction([(0,0,0x10,o.ident,o.classe_revision^1)].into_iter()).is_err());
    assert!(o.fonction(std::iter::empty()).is_err());
    let hub = [PORT.as_slice(), &[3,5,6,0,2,3], &[3,17,5,0,0]].concat();
    let o = Origine::lire(&remise(modele_min(),NB,&hub)).unwrap();
    assert_eq!((&o.route[..o.profondeur],o.lun),(&[(0,0),(2,3)][..],Some(0)));
    for invalide in [vec![], PORT.repeat(7), vec![3,15,6,0,0,0], [PORT.as_slice(), &[127,1,4,0]].concat()] {
        assert!(Origine::lire(&remise(modele_min(),NB,&invalide)).is_err());
    }
}

#[test]
fn remises_contradictoires() {
    let p = remise(modele_min(),NB,&PORT);
    for indice in [0,18,24,32,49,51,58,66+16,102,105,151,154] {
        let mut q = p;
        // Changer le dernier LBA d'un grand disque reste valide tant que la partition tient.
        if indice == 24 { q[24..32].fill(255); } else { q[indice] ^= 0x80; }
        assert!(Origine::lire(&q).is_err(),"octet {indice}");
    }
    for n in 0..OCTETS { assert!(Origine::lire(&p[..n]).is_err()); }
}

fn lire(m: &BTreeMap<u64,Secteur>, lba: u64, s: &mut Secteur) -> Result<(),Erreur> {
    *s = m.get(&lba).copied().unwrap_or([0;512]);
    Ok(())
}

#[test]
fn geometries_et_controle_integral() {
    for blocs in [NB, 4_005_560_320 / 512] {
        let m = modele(blocs);
        let p = remise(&m,blocs,&PORT);
        let e = examiner(&p, |lba,s| {assert!(lba<blocs); lire(&m,lba,s)}).unwrap();
        assert_eq!(e.numero,1);
        assert!(e.fichiers.windows(2).all(|p|p[0].0+p[0].1<=p[1].0));
        for (cible, attendu) in [(0,Erreur::Mbr),(1,Erreur::EnteteGpt),(2,Erreur::EntreesGpt),
            (blocs-1,Erreur::EnteteGpt),(blocs-33,Erreur::EntreesGpt),(69632,Erreur::Fat),
            (69632+32+500,Erreur::Fat),(e.fichiers[0].0-1,Erreur::Fat)] {
            let r = examiner(&p,|lba,s| { lire(&m,lba,s)?; if lba == cible {s[511]^=1} Ok(()) });
            assert_eq!(r,Err(attendu),"LBA {cible}");
        }
        let mut q = p;
        q[56+PORT.len()+24] ^= 1;
        assert_eq!(examiner(&q,|_,_|panic!("lecture sans origine")),Err(Erreur::PartitionEfi));
    }
}

#[test]
fn interruption_occupation_et_refus_de_reemploi() {
    let m = modele_min();
    let p = remise(m,NB,&PORT);
    let mut occupes = Vec::new();
    for attendu in 1..=8 {
        let r = examiner(&p,|lba,s| {
            lire(m,lba,s)?;
            if occupes.contains(&lba) { s[511]=1; }
            Ok(())
        }).unwrap();
        assert_eq!(r.numero,attendu);
        // Une seule trace à la fin du dernier secteur suffit à condamner le slot.
        let (lba,n) = r.fichiers[4];
        occupes.push(lba+n-1);
    }
    assert_eq!(examiner(&p,|lba,s| {
        lire(m,lba,s)?; if occupes.contains(&lba) {s[511]=1;} Ok(())
    }),Err(Erreur::Plein));
    assert_eq!(examiner(&p,|lba,s| {
        if lba == occupes[0] {Err(Erreur::Lecture)} else {lire(m,lba,s)}
    }),Err(Erreur::Lecture));
}

/// Contrelecture du fichier ordinaire exécuté. L'origine EFI de ce test est une fixture hôte.
#[test]
#[ignore]
fn image_de_la_campagne() {
    use std::{fs::File, io::{Read, Seek, SeekFrom}, path::PathBuf, time::Instant};
    let p = PathBuf::from(std::env::var_os("NOVA_IMAGE_Q35").expect("image ordinaire Q35"));
    assert_eq!(p.canonicalize().unwrap(),p);
    assert!(p.symlink_metadata().unwrap().is_file());
    let mut f = File::open(p).unwrap();
    let n = f.metadata().unwrap().len();
    assert_eq!(n,NB*512);
    let r = remise(modele_min(),NB,&PORT);
    let mut lectures = 0;
    let debut = Instant::now();
    let libre = examiner(&r, |lba,s| {
        assert!(lba<NB);
        f.seek(SeekFrom::Start(lba*512)).map_err(|_|Erreur::Lecture)?;
        f.read_exact(s).map_err(|_|Erreur::Lecture)?;
        lectures += 1;
        Ok(())
    }).unwrap();
    assert_eq!(libre.numero,1);
    println!("profil FAT/GPT BOOT{:04} secteurs_lus={} microsecondes={}",libre.numero,lectures,debut.elapsed().as_micros());
}

#[test]
fn remise_v2_population_dynamique_et_frontiere_de_version() {
    use novalogs_qualification::origine::{OCTETS_BAR,taille_remise};
    let ancienne = remise(modele_min(),NB,&PORT);
    let mut p = ancienne.to_vec();
    p.resize(OCTETS_BAR+4*novalogs_qualification::origine::MOTS_PAIR,0);
    p[..8].copy_from_slice(b"NVUSB002");
    p[232..236].copy_from_slice(&1u32.to_le_bytes());
    p[240..244].copy_from_slice(&16u32.to_le_bytes());
    p[244..248].copy_from_slice(&0x12348086u32.to_le_bytes());
    let o=Origine::lire(&p).unwrap();
    assert_eq!(o.pairs[0][0],16);
    assert_eq!(taille_remise(&p[..OCTETS_BAR]),Ok(p.len()));
    assert!(o.producteur.is_none());
    assert!(Origine::lire(&p[..p.len()-1]).is_err());
    let ligne=p[240..].to_vec();
    p.extend_from_slice(&ligne);
    p[232..236].copy_from_slice(&2u32.to_le_bytes());
    assert!(Origine::lire(&p).is_err());
    p[232..236].copy_from_slice(&257u32.to_le_bytes());
    assert!(taille_remise(&p).is_err());
    assert!(taille_remise(&ancienne).is_err());
    assert!(Origine::lire(&ancienne).is_ok());
}
