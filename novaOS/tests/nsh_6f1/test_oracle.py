import unittest
from oracle import checked_queue, inspect_trace

class Queue(unittest.TestCase):
    def setUp(self):
        self.status=0x100007000
        self.words=[0x1000000000|6<<16|0x31,0,6<<16|0xe2,0,1<<32|0x25,self.status]+[0]*506

    def check(self, words=None, head=48, tail=48, cookie=1):
        return checked_queue(self.words if words is None else words,head,tail,cookie,self.status,16,48)

    def test_selective_context_and_read_write_drain(self):
        self.assertEqual(self.check(),[{"sequence":1,"owner":"hid","operations":["cc","iotlb-dr"]}])

    def test_no_global_alias_or_wider_scope(self):
        for pos,value in ((0,1),(0,0x1000000000|1<<16|0x31),(2,6<<16|0x22),
                          (2,1<<16|0xe2),(1,1),(5,self.status+4096),(6,1)):
            with self.subTest(position=pos,value=value),self.assertRaises(ValueError):
                words=self.words.copy();words[pos]=value
                self.check(words)

    def test_no_absent_late_or_replayed_wait(self):
        for head,tail,cookie in ((32,48,0),(32,32,0),(48,48,2),(64,48,1)):
            with self.subTest(head=head,tail=tail,cookie=cookie),self.assertRaises(ValueError):
                self.check(head=head,tail=tail,cookie=cookie)
        words=self.words.copy();words[4]=2<<32|0x25
        with self.assertRaises(ValueError):self.check(words)

    def test_selective_interrupt_handle(self):
        for handle,owner in ((4,"disk"),(5,"hid")):
            words=[handle<<32|0x14,0,1<<32|0x25,self.status]+[0]*508
            self.assertEqual(self.check(words,32,32)[0]["owner"],owner)
            for value in (4,handle<<32|0x8000014,6<<32|0x14):
                words[0]=value
                with self.assertRaises(ValueError):self.check(words,32,32)

    def test_negative_hardware_observations(self):
        mounted={"hid_rid":16,"disk_rid":48,"hid_pages":{"report":(40960,0x10001a000,2)},"disk_pages":[0x200000],
                 "disk_rights":[1]}
        final={"root":0x100000000}
        cases=[
            (b"vtd_reg_write addr 0x18 size 0x4 value 0x0","reconfiguration"),
            (b"vtd_ir_irte_get index 5 low 0x40030 high 0x540001","IRTE source"),
            (b"vtd_ir_remap index 4 trigger 0 vector 84 deliver 0 dest 0x0 mode 0","wrong LAPIC"),
            (b"vtd_iotlb_page_hit IOTLB page hit sid 0x10 iova 0xa000 slpte 0x10001a003 domain 0x6","permissions"),
            (b"vtd_iotlb_page_update IOTLB page update sid 0x30 iova 0x8000000 slpte 0x200001 domain 0x6","domain"),
            (b"vtd_dmar_translate dev 00:06.0 iova 0x8000000 -> gpa 0x10001a000 mask 0xfff","frame"),
            (b"vtd_dmar_translate dev 00:0b.0 iova 0x8000000 -> gpa 0x200000 mask 0xfff","unleased"),
            (b"vtd_inv_desc_iotlb_global iotlb invalidate global","global"),
        ]
        for line,msg in cases:
            with self.subTest(msg=msg),self.assertRaisesRegex(ValueError,msg):
                inspect_trace(line+b"\n",mounted,final)
        with self.assertRaisesRegex(ValueError,"after retirement"):
            inspect_trace(b"vtd_ir_remap index 5 trigger 0 vector 84 deliver 0 dest 0x0 mode 0\n",
                          mounted,final,retired=16,peer_offset=0)

if __name__=="__main__":unittest.main()
