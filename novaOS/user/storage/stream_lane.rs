// SPDX-License-Identifier: MIT
use crate::runtime::*;
/// Only a full inbox or a page not yet present can wait. All authority and
/// transport errors are terminal. No data is re-submitted after successful PUT.
pub(crate) fn wait(retry: u64, mut operation: impl FnMut() -> Result<()>) -> Result<()> {
    for _ in 0..2048 {
        match operation() {
            Err(status) if status == retry => {
                value(call(THREAD_YIELD, 0, 0, 0))?;
            }
            result => return result,
        }
    }
    Err(TIMED_OUT)
}
