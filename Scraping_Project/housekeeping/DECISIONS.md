## Decisions (and why)

### Screenshot-first instead of site Print
- **Decision**: Capture each paginated page via screenshot of the reader’s page container.
- **Why**: Print flows are modal-heavy, rate-limited, and brittle. “Next → wait → screenshot” is more stable and easier to resume/throttle.

### Module-wise output
- **Decision**: Export one module at a time (by page range) into `o/p/<module>/...` and produce `<module>.pdf`.
- **Why**: More restartable for ~600 pages; simpler failure recovery; supports natural chunking.

### Manual login with persistent session
- **Decision**: Use a persistent browser profile and have the user login manually once.
- **Why**: Avoids handling/storing credentials; reduces risk of secret leakage; more likely to work with MFA/SSO.

### “Human pace” throttling
- **Decision**: Add jitter delays per page and periodic longer rests.
- **Why**: Reduce the chance of triggering anti-bot mechanisms; more closely matches intended interactive usage.

