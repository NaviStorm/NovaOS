// SPDX-License-Identifier: MIT
#[allow(dead_code)]
#[path="../../abi/block.rs"]
mod wire;

#[test]
fn scalar_portal_and_group_control_have_disjoint_grammars() {
    for op in [wire::READ,wire::WRITE] {
        for count in [1,2,511,512] {
            let frame=wire::stream_frame(op,count);
            assert!(wire::stream_shape(&frame));
            assert!(!wire::syntax(&frame));
            for index in [0,3,8,20,32,127] {
                let mut altered=frame;
                altered[index]^=0xff;
                assert!(!wire::stream_shape(&altered));
            }
        }
        for count in [0,513,1024] { assert!(!wire::stream_shape(&wire::stream_frame(op,count))); }
    }
    assert!(!wire::stream_shape(&wire::stream_frame(wire::FLUSH,1)));
    assert_eq!(wire::IMPLEMENTED,wire::FEATURE_PAGE);
}
#[test]
fn validate_the_whole_descriptor_before_page_one() {
    for ratio in [1,8] {
        let encode=|list:&[u64]| list.iter().flat_map(|n|n.to_le_bytes()).collect::<Vec<_>>();
        let sectors=12*ratio;
        assert!(wire::stream_bounds(&encode(&[2*ratio,11*ratio]),ratio,sectors));
        for bad in [0,ratio,2*ratio,sectors,u64::MAX] {
            assert!(!wire::stream_bounds(&encode(&[2*ratio,bad]),ratio,sectors));
        }
        if ratio>1 {assert!(!wire::stream_bounds(&encode(&[2*ratio+1]),ratio,sectors));}
        for malformed in [vec![],vec![0;7],vec![0;4097]] {
            assert!(!wire::stream_bounds(&malformed,ratio,sectors));
        }
    }
    assert!(wire::stream_tag(u64::MAX,1).is_none());
    assert!(wire::stream_tag(1,513).is_none());
    assert!(wire::stream_tag(1,512)<wire::stream_tag(2,0));
}
