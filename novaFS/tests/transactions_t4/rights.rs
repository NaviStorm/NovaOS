// SPDX-License-Identifier: MPL-2.0
use super::*;

#[test]
fn identical_published_data_do_not_name_the_writer_or_restore_its_rights() {
    for sector in [512,4096] {
        let mut a = fixture(sector,false);
        let mut b = fixture(sector,false);
        let first = ready(&mut a,1);
        let second = ready(&mut b,2);
        assert_eq!(first, second);
        let receipt = a.ok(1,first,w::COMMIT,0,0,&[]);
        let other = b.ok(2,second,w::COMMIT,0,0,&[]);
        assert_eq!(w::body(&receipt),w::body(&other));
        assert_ne!(w::word(&receipt,8),w::word(&other,8));
        assert_eq!(a.ctl.snapshot().bytes().unwrap(),b.ctl.snapshot().bytes().unwrap());
        assert_eq!(b.call(1,first,w::QUERY,0,0,&[])[3],w::HISTORY);
        // The restored data include the old contents. Only the externally presented
        // current handle policy may authorize a new modification.
        let bytes = a.ctl.snapshot().bytes().unwrap();
        let medium = SimDevice::from_bytes(&bytes,sector).unwrap();
        b.ctl=medium.control();
        b.fs=Engine::mount_current(medium,IDS,Mode::ReadWrite).unwrap();
        let epoch=[9;32];
        b.a=Authority::new(epoch, Limits::default()).unwrap();
        assert_eq!(b.call(1,first,w::QUERY,0,0,&[])[3],w::HISTORY);
        b.caps.get_mut(&(1,1)).unwrap().rights=1;
        b.ctl.trace(None,None);
        let mut request=|op,id,key,flags| {
            let mut q=w::frame(1,&epoch,id,op);
            w::set(&mut q,24,key);
            w::set(&mut q,32,flags);
            b.raw(1,&q)
        };
        let issued=request(w::ID_NEW,0,0,0);
        assert_eq!(issued[3],0);
        let id=w::word(&issued,16);
        assert_eq!(request(w::BEGIN,id,0,0)[3],0);
        let decl=request(w::DECLARE,id,1,1);
        if decl[3]==0 {
            assert_eq!(request(w::RESERVE,id,0,0)[3],w::DENIED);
        } else {
            assert_eq!(decl[3],w::DENIED);
        }
        assert!(b.ctl.events().is_empty());
        assert_eq!(bytes,b.ctl.snapshot().bytes().unwrap());
    }
}

#[test]
fn failing_block_service_preserves_completed_and_uncertain_outcomes() {
    for sector in [512,4096] {
        for barrier in [1,2] {
            for persist in [0,usize::MAX] {
                let mut l=fixture(sector,false);
                let id=ready(&mut l,1);
                l.ctl.trace(None,None);
                l.ctl.inject(SimFault::Flush{ordinal:barrier,persist_newest:persist}).unwrap();
                let response=l.call(1,id,w::COMMIT,0,0,&[]);
                assert_ne!(response[3],0);
                let state=l.phase(1,id,w::QUERY);
                assert_eq!(state,if barrier==1 { w::ABORTED } else { w::UNKNOWN });
                l.a.forget_closed(1);
                assert_eq!(l.phase(1,id,w::QUERY),state);
                let completed=l.ctl.events();
                l.a.quarantine();
                assert_eq!(l.call(2,0,w::ID_NEW,0,0,&[])[3],w::UNCERTAIN);
                assert_eq!(l.ctl.events(),completed);
                l.ctl.power_cut(Persistence::None).unwrap();
                l.ctl.restart_service();
                let v=independent(&l.ctl.snapshot(),Mode::ReadOnly).unwrap();
                let new=barrier==2 && persist!=0;
                assert_eq!(v.files[0].2,if new { &b"alpha"[..] } else { b"old" });
                assert_eq!(v.files[1].2,if new { &b"bravo"[..] } else { b"old" });
                println!("T4_BLOCK sector={sector} F{barrier} persisted={} service={state} new={new}",persist!=0);
            }
        }
    }
}
