# Risk Register (Mock)

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R1 | Analytics service down | Medium | Medium | Use async events and graceful fallback to local counts |
| R2 | Read replicas stale | Medium | Low | Route auth reads to primary, document eventual consistency |
| R3 | Demo data conflicts | Low | Low | Provide seed command and reset instructions |
| R4 | RabbitMQ startup race | Medium | Medium | Add wait-for-db script and retries |
| R5 | Scope creep | Medium | Medium | Lock MVP feature list and defer extras |

