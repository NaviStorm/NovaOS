// Ce fragment est inclus uniquement dans la copie privée du noyau de test.
// Le superviseur QEMU lit la liste via la série. Aucun processus ne reçoit de GPA.
impl UserSpace {
    pub(crate) fn page_temoin_pci(&self, m: &Memory) -> u64 {
        self.frame_for(m, DATA, true)
            .expect("page privée du relais")
    }
}
pub(crate) fn epingler_pci(m: &mut Memory) {
    // Sept tables du NIC (dont la racine commune), 258 cadres DMA et
    // deux tables du domaine SATA témoin qui refuse toute traduction.
    for i in 0..267 {
        let f = m.take_kernel_frame().expect("cadre de laboratoire");
        crate::hal::log(format_args!("BANC PCI cadre {i} {:x}", f.physical));
        // take_kernel_frame transfère la propriété. Aucun retour à l'allocateur
        // avant la destruction de l'invité de qualification, même sur le chemin d'échec.
    }
}
