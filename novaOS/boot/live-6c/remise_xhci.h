/* SPDX-License-Identifier: BSD-2-Clause-Patent
 * Inclus uniquement dans XhciSched.c du banc. Publication après arrêt du moteur
 * et restauration des attributs PCI, sur l'événement ExitBootServices.
 */
VOID
NovaRemise6C (USB_XHCI_INSTANCE *Xhc, EFI_STATUS Halt, EFI_STATUS Restore)
{
  volatile UINT64 *B = QBox ();
  EVENT_RING *R = &Xhc->EventRing;
  if (B == NULL || B[192] != 0 || EFI_ERROR (Halt) || EFI_ERROR (Restore) ||
      Busy || B[10] || B[8] == 0 || B[8] != B[9] ||
      R->EventRingEnqueue != R->EventRingDequeue || R->EventRingCCS > 1 ||
      R->TrbNumber == 0 || R->EventRingDequeue == NULL) {
    return;
  }
  B[193] = B[8];
  B[194] = B[9];
  B[195] = QTranslate ((UINTN)R->EventRingDequeue, sizeof (TRB_TEMPLATE), TRUE);
  B[196] = R->EventRingCCS;
  B[197] = R->TrbNumber;
  MemoryFence ();
  B[192] = 0x31434553424f4eULL;
}
