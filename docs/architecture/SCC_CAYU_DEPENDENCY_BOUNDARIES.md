# Architecture and dependency boundaries

```mermaid
flowchart LR
  U[User / Operator] -->|request and decision| SCC[SCC Governance]
  SCC -->|authorized scoped dispatch| CAYU[CAYU 0.28.0]
  CAYU -->|native task lifecycle| W[Native CAYU Workers]
  W -->|result and evidence references| CAYU
  CAYU -->|receipt / status / digest| SCC
  SCC -->|governance decision and acceptance| U
  OPC[OPC Agents: contracts and adapters] -.-> SCC
  OPC -.-> CAYU
  SCC --> SS[(SCC canonical stores)]
  CAYU --> CS[(CAYU native stores)]
```

## Authority and persistence

- SCC owns governance decisions, identity, policy, authorization and acceptance.
- CAYU 0.28.0 owns native tasks, workers, runtime state and execution lifecycle.
- OPC Agents provides shared contracts and adapters; it is not a second task engine.
- SCC and CAYU retain separate persistence ownership. Cross-boundary references are exchanged through authenticated contracts, not direct database access.
- Cockpit is not an authority or source of truth. It must use authenticated read adapters and must not display prototype data as live state.

## Call direction

SCC may authorize and dispatch work to CAYU. CAYU may call SCC only through authenticated, narrowly scoped callbacks. These calls must not create a synchronous wait cycle: the SCC HTTP service must be able to serve callbacks while dispatch is in progress.
