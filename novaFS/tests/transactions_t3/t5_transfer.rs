// SPDX-License-Identifier: MPL-2.0
use super::*;

fn descriptor(source: u64, offset: u64, destination: u64, length: u64) -> [u8; 32] {
    let mut bytes = [0; 32];
    for (field, value) in bytes.chunks_exact_mut(8).zip([source,offset,destination,length]) {
        field.copy_from_slice(&value.to_le_bytes());
    }
    bytes
}

#[test]
fn private_source_requires_both_claims_and_both_current_capabilities() {
    for sector in [512,4096] {
        let mut lab = Lab::new(sector, Limits::default());
        let bytes = descriptor(1,0,0,3);
        let dst_only = lab.begin(1, &[(2,1)]);
        lab.phase(1,dst_only,w::RESERVE);
        assert_eq!(lab.call(1,dst_only,w::WRITE_FROM,1,2,&bytes)[3], w::REPLAN);
        assert_eq!(lab.phase(1,dst_only,w::QUERY),w::ABORTED);
        let id = lab.begin(1,&[(1,1),(2,1)]);
        lab.phase(1,id,w::RESERVE);
        lab.write(1,id,1,1,b"new");
        lab.ok(1,id,w::WRITE_FROM,2,2,&bytes);
        lab.ok(1,id,w::WRITE_FROM,2,2,&bytes);
        lab.phase(1,id,w::PREPARE);
        assert_eq!(lab.published("/b"),b"old");
        assert_eq!(lab.call(2,id,w::COMMIT,0,0,&[])[3],w::HISTORY);
        lab.caps.get_mut(&(1,1)).unwrap().rights=0;
        assert_eq!(lab.call(1,id,w::COMMIT,0,0,&[])[3],w::DENIED);
        assert_eq!(lab.published("/a"),b"old");
        assert_eq!(lab.published("/b"),b"old");
        lab.a.revoke(1);
        let other = lab.begin(2,&[(1,1),(2,1)]);
        assert_eq!(lab.phase(2,other,w::RESERVE),w::ACTIVE);
        lab.write(2,other,1,1,b"new");
        lab.ok(2,other,w::WRITE_FROM,2,2,&bytes);
        lab.phase(2,other,w::PREPARE);
        lab.phase(2,other,w::COMMIT);
        assert_eq!(lab.published("/b"),b"new");
    }
}

#[test]
fn forged_ranges_aliases_and_handles_never_publish() {
    for bytes in [descriptor(1,u64::MAX,0,2), descriptor(1,0,u64::MAX,2),
                  descriptor(1,0,0,4), descriptor(2,0,0,1), descriptor(999,0,0,1)] {
        let mut lab=Lab::new(512,Limits::default());
        let before=lab.fs.receipt();
        let id=lab.begin(1,&[(1,0),(2,1)]);
        lab.phase(1,id,w::RESERVE);
        assert_ne!(lab.call(1,id,w::WRITE_FROM,1,2,&bytes)[3],0);
        assert_eq!(before,lab.fs.receipt());
        assert_eq!(lab.published("/b"),b"old");
    }
}
