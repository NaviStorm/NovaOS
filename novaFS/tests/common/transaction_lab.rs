// SPDX-License-Identifier: MPL-2.0
const IDS: Ids = Ids {
    fs: [1; 16],
    lv: [2; 16],
};
const EPOCH: [u8; 32] = [7; 32];
struct Fixed;
impl Clock for Fixed {
    fn now(&self) -> Timestamp {
        Timestamp::utc(123456, 0).unwrap()
    }
}
struct Lab {
    a: Authority,
    fs: Engine<SimDevice>,
    ctl: SimControl,
    caps: BTreeMap<(u64, u64), Cap>,
    pinned: Vec<u64>,
}
impl Lab {
    fn new(sector: u32, limits: Limits) -> Self {
        let d = SimDevice::new(384, sector).unwrap();
        let ctl = d.control();
        let mut fs = Engine::format_p9(d, IDS, Atime::No, Some(Arc::new(Fixed))).unwrap();
        fs.mkdir("/dir").unwrap();
        for n in ["/a", "/b", "/dir/n"] {
            fs.create(n).unwrap();
            fs.write(n, 0, b"old").unwrap();
        }
        let mut caps = BTreeMap::new();
        for owner in 1..=16 {
            for (key, path, dir) in [
                (1, "/a", false),
                (2, "/b", false),
                (3, "/dir/n", false),
                (4, "/dir", true),
                (5, "/", true),
                (6, "/dir/./n", false),
            ] {
                caps.insert(
                    (owner, key),
                    Cap {
                        id: fs.stat(path).unwrap().id,
                        rights: if dir { 127 } else { 3 },
                        directory: dir,
                    },
                );
            }
        }
        ctl.trace(None, None);
        Self {
            a: Authority::new(EPOCH, limits).unwrap(),
            fs,
            ctl,
            caps,
            pinned: vec![],
        }
    }
    fn raw(&mut self, owner: u64, q: &w::Frame) -> w::Frame {
        let caps = &self.caps;
        let pinned = &self.pinned;
        self.a.request(
            &mut self.fs,
            owner,
            q,
            |k| caps.get(&(owner, k)).copied(),
            |v| pinned.contains(&v),
        )
    }
    fn call(&mut self, owner: u64, id: u64, op: u8, a: u64, b: u64, body: &[u8]) -> w::Frame {
        let mut q = w::frame(owner, &EPOCH, id, op);
        w::set(&mut q, 24, a);
        w::set(&mut q, 32, b);
        assert!(w::put(&mut q, body));
        self.raw(owner, &q)
    }
    fn ok(&mut self, o: u64, id: u64, op: u8, a: u64, b: u64, body: &[u8]) -> w::Frame {
        let r = self.call(o, id, op, a, b, body);
        assert_eq!(r[3], 0, "owner={o} id={id} op={op}");
        r
    }
    fn begin(&mut self, o: u64, claims: &[(u64, u64)]) -> u64 {
        let id = w::word(&self.ok(o, 0, w::ID_NEW, 0, 0, &[]), 16);
        self.ok(o, id, w::BEGIN, 0, 0, &[]);
        for &(key, flags) in claims {
            self.ok(o, id, w::DECLARE, key, flags, &[]);
        }
        id
    }
    fn phase(&mut self, o: u64, id: u64, op: u8) -> u8 {
        w::word(&self.ok(o, id, op, 0, 0, &[]), 24) as u8
    }
    fn write(&mut self, o: u64, id: u64, seq: u64, key: u64, value: &[u8]) -> w::Frame {
        let mut body = vec![0; 8];
        body.extend_from_slice(value);
        self.call(o, id, w::WRITE, seq, key, &body)
    }
    fn published(&self, path: &str) -> Vec<u8> {
        let fs = Engine::mount_current(self.ctl.snapshot().device(), IDS, Mode::ReadOnly).unwrap();
        fs.verify().unwrap();
        fs.inspect_id(fs.stat(path).unwrap().id, 0, 64).unwrap()
    }
}
