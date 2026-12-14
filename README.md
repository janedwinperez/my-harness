# Agent Harness — Physical-Engineering's Last Exam (PLEBench)

Custom agent harness configured for `google-cloud/gemini-3.8-flash` to solve physical-engineering and 3D BIM/MEP routing tasks (`IFC4`).

## Key Capabilities

- **Multimodal Drawing Preloading:** Automatically encodes reference engineering drawings (`input/*.png`) into base64 image payloads in the initial turn and supports on-demand image inspection via `read_file`.
- **Deterministic Geometric & Compliance Audit (`AUDIT_SCRIPT`):** Validates generated `IFC4` models before completion using `ifcopenshell.geom`, enforcing:
  - Zero 3D bounding-box hard clashes across structural, architectural, and MEP elements.
  - Minimum `>= 300 mm` separation between telecom cable trays and power busways (TIA-942).
  - Continuous service connectivity from entry coordinates (`(200, 3360)`) across equipment rows (`A–F`).
- **Parallel Tool Execution & Resilience:** Encourages batched `write_file` + `bash` execution per turn and implements extended exponential backoff (`RETRY_WAITS`) for transient API/server spikes.

## Local Validation

```bash
uv run python -m kit validate ../my-harness
uv run python -m kit check ../my-harness
