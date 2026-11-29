#![no_std]

/// FR : l'appelant traite le statut natif. EN: the caller handles the native status.
pub fn current_process_id() -> nova_system::Result<u64> {
    nova_system::process::id()
}
