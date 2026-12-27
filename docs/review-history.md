# Review history

## v0.1.0 author checks

These are checks by the author side. None is a second-party review.

- The 125 frozen acceptance cases matched on the first run of the program.
- A separate AI agent with a fresh context audited the candidate. It wrote its own model of the rules and compared 150,000 random packets without a mismatch. It reported no behavior defect. It did find imprecise sentences in the README, gaps in the documentation tests and one unused example. All were corrected.
- A mutation spot-check ran 56 deliberate faults before those corrections. The tests caught 55. The other change cannot alter a result: it lets a later failure count as an early one, and any later failure opens the issue anyway.

On Linux, the tests ran on Python 3.11, 3.12 and 3.13 as root, and on 3.13 as an unprivileged user without network. One test is skipped in the unprivileged run, because that copy is not a Git checkout.

## Scope of this record

These results cover the implementation at handoff. For hosted Linux and Windows results, see the Actions run for the commit you are reviewing.
