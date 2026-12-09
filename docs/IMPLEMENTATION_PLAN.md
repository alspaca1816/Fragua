# CLIForge v0.1 Implementation Plan

## 1. Execution Strategy for Kimi K3.1 Pro
* Work strictly **one Task Card at a time** in topological dependency order (`TC-001` → `TC-009`).
* Do not parallelize edits across shared modules (`core.py`, `errors.py`, `adapters/typer.py`).
* Pause at designated **Approval Checkpoints (`CP-0` through `CP-6`)** to verify all exit conditions before advancing.

---

## 2. Phases, Task Ordering, and Critical Path

```mermaid
flowchart LR
    TC001["TC-001<br/>Package Foundation<br/>(Phase A)"] --> TC002["TC-002<br/>Streams & TTY<br/>(Phase B)"]
    TC002 --> TC003["TC-003<br/>Output Contracts<br/>(Phase B)"]
    TC002 --> TC004["TC-004<br/>Errors & Exit Codes<br/>(Phase C)"]
    TC004 --> TC005["TC-005<br/>Confirmations<br/>(Phase C)"]
    TC003 --> TC006["TC-006<br/>Typer Adapter<br/>(Phase D)"]
    TC005 --> TC006
    TC006 --> TC007["TC-007<br/>Command Discovery<br/>(Phase E)"]
    TC007 --> TC008["TC-008<br/>Conformance Suite<br/>(Phase F)"]
    TC008 --> TC009["TC-009<br/>Example & Release<br/>(Phase G)"]