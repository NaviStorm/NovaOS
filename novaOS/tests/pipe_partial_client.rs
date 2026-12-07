//! Façade réelle, porte simulée seulement ici ; les mêmes cas noyau tournent en EL0/CPL3.
extern crate alloc;
#[path = "../../components/libraries/command.rs"] mod command;
#[path = "../../components/libraries/options.rs"] mod options;
#[path = "../abi/terminal.rs"] mod tty;
#[path = "../../components/libraries/process.rs"] mod process;
#[allow(dead_code)]
#[path = "../abi/native.rs"] mod abi;
#[allow(dead_code)]
mod runtime {
    pub use super::abi::*;
    pub type Result<T> = core::result::Result<T,u64>;
    use std::cell::RefCell;
    #[derive(Default)] pub struct Mock { pub calls: Vec<(u64,u32)>, pub error:u64, pub invalid:bool }
    thread_local! { pub static STATE:RefCell<Mock> = RefCell::new(Mock::default()); }
    pub fn call(id:u64, key:u64, address:u64, size:u64)->Reply {
        assert_eq!(key,99);assert_eq!(size,184);
        let frame=unsafe { &mut *(address as *mut ReceiveV1) };
        assert_eq!((frame.version,frame.size,frame.reserved),(1,184,0));
        assert_eq!(frame.timeout,15000);
        STATE.with(|s| {
            let mut s=s.borrow_mut();s.calls.push((id,frame.options));
            if s.error!=0 { return Reply{status:s.error,value:0}; }
            let capacity=if id==IPC_PIPE_READ {frame.options} else {assert_eq!(id,IPC_RECEIVE);128};
            frame.kind=1;frame.len=if s.invalid {capacity+1} else {capacity.min(7)};
            frame.payload[..7].copy_from_slice(b"abcdefg");
            Reply{status:0,value:1}
        })
    }
    pub fn value(r:Reply)->Result<u64>{if r.status==0 {Ok(r.value)}else{Err(r.status)}}
    pub fn receive_for(key:u64,timeout:u64)->Result<ReceiveV1>{
        let mut f=ReceiveV1{version:1,size:184,timeout,options:0,reserved:0,kind:0,len:0,tag:0,handle:0,aux:0,payload:[0;128]};
        value(call(IPC_RECEIVE,key,(&raw mut f) as u64,184))?;Ok(f)
    }
    pub fn send_frame(_:u64,_:u64,_:&[u8],_:u64,_:bool)->Result<u64>{unreachable!()}
    pub fn send_for(_:u64,_:u64,_:&[u8],_:u64)->Result<u64>{unreachable!()}
    pub fn config(_:usize)->u64{unreachable!()}
}
#[test]
fn toutes_capacites_et_sentinelles() {
    for capacity in 1..=256 {
        runtime::STATE.with(|s| *s.borrow_mut()=Default::default());
        let mut b=[0xa5;258];let n=process::pipe_read_partial(99,&mut b[1..1+capacity]).unwrap();
        assert_eq!(n,capacity.min(7));assert_eq!(&b[1..1+n],&b"abcdefg"[..n]);
        assert_eq!(b[0],0xa5);assert!(b[1+n..].iter().all(|v|*v==0xa5));
        runtime::STATE.with(|s| assert_eq!(s.borrow().calls,[(runtime::IPC_PIPE_READ,capacity.min(128) as u32)]));
    }
}
#[test]
fn aucune_consommation_et_aucun_repli_sur_erreur() {
    assert_eq!(process::pipe_read_partial(99,&mut []),Err(runtime::BAD_ARGUMENT));
    runtime::STATE.with(|s| assert!(s.borrow().calls.is_empty()));
    for code in [runtime::UNKNOWN_CALL,runtime::DENIED,runtime::REVOKED,runtime::CLOSED,runtime::TIMED_OUT,runtime::NO_MEMORY] {
        runtime::STATE.with(|s| *s.borrow_mut()=runtime::Mock{error:code,..Default::default()});
        let mut b=[0xa5;3];assert_eq!(process::pipe_read_partial(99,&mut b),Err(code));assert_eq!(b,[0xa5;3]);
        runtime::STATE.with(|s| assert_eq!(s.borrow().calls.len(),1));
    }
}
#[test]
fn contrat_ancien_et_reponse_invalide() {
    assert_eq!(process::pipe_read(99,&mut [0;127]),Err(runtime::BAD_ARGUMENT));
    runtime::STATE.with(|s| assert!(s.borrow().calls.is_empty()));
    assert_eq!(process::pipe_read(99,&mut [0;128]),Ok(7));
    runtime::STATE.with(|s| {assert_eq!(s.borrow().calls,[(runtime::IPC_RECEIVE,0)]);*s.borrow_mut()=runtime::Mock{invalid:true,..Default::default()};});
    let mut b=[0xa5;3];assert_eq!(process::pipe_read_partial(99,&mut b),Err(runtime::BAD_ARGUMENT));assert_eq!(b,[0xa5;3]);
}
