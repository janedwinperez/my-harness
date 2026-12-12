I have successfully completed the MEP coordination and overhead routing for the data hall (`dc_model__hall_seed000_d000__mep_routing`) in accordance with the seven drawing sheets and strict modeling/compliance constraints.

### Delivered Files
1. **`output/solution.py`**: Self-contained Python script utilizing `ifcopenshell` and `numpy` to build the complete data hall room, structural grid, architectural fit-out (128 racks, 6 CRAH units, 4 PDUs, access floor, sprinkler grid), and route all three overhead MEP services (telecom cable tray, power busway, chilled-water pipe network) clash-free.
2. **`output/model.ifc`**: Coordinated IFC4 BIM model containing the full spatial structure, physical elements, and MEP routing networks.
3. **`output/reconciliation.json`**: Drawing-note reconciliation log detailing design parameters and code compliance rules extracted from the drawing set.

### Verified Metrics & Quality Gates
- **Schema Validation**: Passed `ifcopenshell.validate` express rules with **0 violations**.
- **Clash Detection**: Programmatic AABB spatial audit confirmed **0 hard clashes** (`clashes == 0`) between any MEP segment, support, column, rack, CRAH, PDU, or sprinkler head (incorporating 25.4 mm pipe insulation rules and 2 mm tolerance thresholds).
- **Connectivity & Coverage**:
  - Telecom cable tray and power busway successfully serve 100% of the 128 rack rows along raised floor corridors.
  - Chilled-water pipe network successfully reaches every row and directly connects to all 6 perimeter CRAH units.
- **Code Compliance**:
  - Minimum headroom maintained at **3200 mm** (exceeding the 2600 mm requirement).
  - Vertical separation between cable tray ($Z = 3.2\text{ m}$) and power busway ($Z = 3.5\text{ m}$) verified at **300 mm**.
  - Sprinkler head clearance maintained at **450–460 mm** below ceiling/deflectors.
  - PDU dedicated space zones kept completely free of chilled water piping.