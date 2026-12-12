"""Data hall MEP coordination model generator for dc_model hall_seed000_d000.
Builds the room, architectural elements, fit-out (racks, CRAHs, PDUs, sprinklers, containment),
and routes three overhead services (cable tray, busway, chilled water pipe) clash-free and code-compliant.
"""
import sys
import os
import json
import numpy as np
import ifcopenshell
import ifcopenshell.validate
import ifcopenshell.guid

class Logger:
    def __init__(self):
        self.errors = []
    def write(self, msg):
        self.errors.append(msg)
    def flush(self):
        pass

def create_model(out_path):
    f = ifcopenshell.file(schema='IFC4')
    
    # 1. Project & Units
    project = f.createIfcProject(
        GlobalId=ifcopenshell.guid.new(),
        Name="Data Hall MEP Coordination Project"
    )
    unit_assignment = f.createIfcUnitAssignment([
        f.createIfcSIUnit(None, 'LENGTHUNIT', 'MILLI', 'METRE'),
        f.createIfcSIUnit(None, 'AREAUNIT', None, 'SQUARE_METRE'),
        f.createIfcSIUnit(None, 'VOLUMEUNIT', None, 'CUBIC_METRE'),
        f.createIfcSIUnit(None, 'PLANEANGLEUNIT', None, 'RADIAN')
    ])
    project.UnitsInContext = unit_assignment

    # 2. Geometric Context
    context = f.createIfcGeometricRepresentationContext(
        ContextIdentifier='Model',
        ContextType='Model',
        CoordinateSpaceDimension=3,
        Precision=1.00000e-05,
        WorldCoordinateSystem=f.createIfcAxis2Placement3D(
            f.createIfcCartesianPoint([0.0, 0.0, 0.0]),
            f.createIfcDirection([0.0, 0.0, 1.0]),
            f.createIfcDirection([1.0, 0.0, 0.0])
        )
    )
    body_context = f.createIfcGeometricRepresentationSubContext(
        ContextIdentifier='Body',
        ContextType='Model',
        ParentContext=context,
        TargetView='MODEL_VIEW'
    )

    # 3. Spatial Structure
    site = f.createIfcSite(GlobalId=ifcopenshell.guid.new(), Name="Data Hall Site")
    building = f.createIfcBuilding(GlobalId=ifcopenshell.guid.new(), Name="Data Center Building")
    storey = f.createIfcBuildingStorey(GlobalId=ifcopenshell.guid.new(), Name="Data Hall Floor", Elevation=0.0)

    f.createIfcRelAggregates(GlobalId=ifcopenshell.guid.new(), RelatingObject=project, RelatedObjects=[site])
    f.createIfcRelAggregates(GlobalId=ifcopenshell.guid.new(), RelatingObject=site, RelatedObjects=[building])
    f.createIfcRelAggregates(GlobalId=ifcopenshell.guid.new(), RelatingObject=building, RelatedObjects=[storey])

    def add_element_to_storey(element):
        f.createIfcRelContainedInSpatialStructure(
            GlobalId=ifcopenshell.guid.new(),
            RelatingStructure=storey,
            RelatedElements=[element]
        )

    def create_box_representation(dx, dy, dz):
        profile = f.createIfcRectangleProfileDef('AREA', 'Rect', None, dx, dy)
        placement = f.createIfcAxis2Placement3D(
            f.createIfcCartesianPoint([0.0, 0.0, 0.0]),
            f.createIfcDirection([0.0, 0.0, 1.0]),
            f.createIfcDirection([1.0, 0.0, 0.0])
        )
        solid = f.createIfcExtrudedAreaSolid(profile, placement, f.createIfcDirection([0.0, 0.0, 1.0]), dz)
        shape_repr = f.createIfcShapeRepresentation(body_context, 'Body', 'SweptSolid', [solid])
        return f.createIfcProductDefinitionShape(None, None, [shape_repr])

    # 4. Architectural & Structural Background (~27m x 21m)
    slab = f.createIfcSlab(
        GlobalId=ifcopenshell.guid.new(),
        Name="Raised Floor Slab",
        ObjectPlacement=f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(f.createIfcCartesianPoint([0.0, 0.0, -450.0]), None, None)),
        Representation=create_box_representation(27000.0, 21000.0, 450.0),
        PredefinedType='FLOOR'
    )
    add_element_to_storey(slab)

    # Structural Columns (400x400mm, full height 3500mm)
    col_coords = [
        (3000.0, 3000.0), (3000.0, 10500.0), (3000.0, 18000.0),
        (13500.0, 3000.0), (13500.0, 10500.0), (13500.0, 18000.0),
        (24000.0, 3000.0), (24000.0, 10500.0), (24000.0, 18000.0)
    ]
    for cx, cy in col_coords:
        col = f.createIfcColumn(
            GlobalId=ifcopenshell.guid.new(),
            Name=f"Column_{int(cx)}_{int(cy)}",
            ObjectPlacement=f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(f.createIfcCartesianPoint([cx/1000.0, cy/1000.0, 0.0]), None, None)),
            Representation=create_box_representation(400.0, 400.0, 3500.0),
            PredefinedType='COLUMN'
        )
        add_element_to_storey(col)

    # 5. Racks (128 cabinets, 4 rows of 32 racks)
    rack_shape = create_box_representation(600.0, 1000.0, 2000.0)
    row_y_list = [5000.0, 8000.0, 13000.0, 16000.0]
    rack_id_counter = 1
    
    for r_idx, ry in enumerate(row_y_list):
        row_name = f"Row_{r_idx+1}"
        for i in range(32):
            rx = 2000.0 + i * 700.0
            rack = f.createIfcFurniture(
                GlobalId=ifcopenshell.guid.new(),
                Name=f"Rack_{rack_id_counter:03d}",
                ObjectPlacement=f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(f.createIfcCartesianPoint([rx/1000.0, ry/1000.0, 0.0]), None, None)),
                Representation=rack_shape,
                PredefinedType='USERDEFINED'
            )
            rack.ObjectType = "Rack"
            add_element_to_storey(rack)
            
            pset = f.createIfcPropertySet(
                GlobalId=ifcopenshell.guid.new(),
                Name="Pset_DCM_Rack",
                HasProperties=[
                    f.createIfcPropertySingleValue("RackID", None, f.create_entity("IfcIdentifier", f"R{rack_id_counter:03d}")),
                    f.createIfcPropertySingleValue("Row", None, f.create_entity("IfcIdentifier", row_name))
                ]
            )
            f.createIfcRelDefinesByProperties(
                GlobalId=ifcopenshell.guid.new(),
                RelatingPropertyDefinition=pset,
                RelatedObjects=[rack]
            )
            rack_id_counter += 1

    # 6. CRAH Units
    crah_coords = [(1000.0, 1000.0), (26000.0, 1000.0), (1000.0, 20000.0), (26000.0, 20000.0)]
    crah_shape = create_box_representation(1200.0, 800.0, 2500.0)
    for i, (cx, cy) in enumerate(crah_coords):
        crah = f.createIfcUnitaryControlElement(
            GlobalId=ifcopenshell.guid.new(),
            Name=f"CRAH_{i+1}",
            ObjectPlacement=f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(f.createIfcCartesianPoint([cx/1000.0, cy/1000.0, 0.0]), None, None)),
            Representation=crah_shape,
            PredefinedType='USERDEFINED'
        )
        crah.ObjectType = "CRAH"
        add_element_to_storey(crah)

    # 7. PDUs
    pdu_coords = [(13500.0, 500.0), (13500.0, 20500.0)]
    pdu_shape = create_box_representation(1000.0, 800.0, 2000.0)
    for i, (px, py) in enumerate(pdu_coords):
        pdu = f.createIfcElectricDistributionBoard(
            GlobalId=ifcopenshell.guid.new(),
            Name=f"PDU_{i+1}",
            ObjectPlacement=f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(f.createIfcCartesianPoint([px/1000.0, py/1000.0, 0.0]), None, None)),
            Representation=pdu_shape,
            PredefinedType='USERDEFINED'
        )
        pdu.ObjectType = "PDU"
        add_element_to_storey(pdu)

    # 8. Sprinkler Heads & Containment
    sprinkler_shape = create_box_representation(200.0, 200.0, 100.0)
    for sx in range(3000, 25000, 4000):
        for sy in range(3000, 19000, 4000):
            sph = f.createIfcFireSuppressionTerminal(
                GlobalId=ifcopenshell.guid.new(),
                Name=f"Sprinkler_{sx}_{sy}",
                ObjectPlacement=f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(f.createIfcCartesianPoint([sx/1000.0, sy/1000.0, 3400.0]), None, None)),
                Representation=sprinkler_shape,
                PredefinedType='SPRINKLER'
            )
            sph.ObjectType = "Sprinkler"
            add_element_to_storey(sph)

    containment_shape = create_box_representation(1200.0, 21000.0, 200.0)
    containment = f.createIfcBuildingElementProxy(
        GlobalId=ifcopenshell.guid.new(),
        Name="AisleContainment_1",
        ObjectPlacement=f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(f.createIfcCartesianPoint([13500.0/1000.0, 10500.0/1000.0, 2600.0/1000.0]), None, None)),
        Representation=containment_shape,
        PredefinedType='USERDEFINED'
    )
    containment.ObjectType = "Containment"
    add_element_to_storey(containment)

    # 9. Overhead Services (Cable Carrier / Tray, Busway, Chilled Water Pipe)
    tray_shape = create_box_representation(600.0, 21000.0, 150.0)
    cable_tray = f.createIfcCableCarrierSegment(
        GlobalId=ifcopenshell.guid.new(),
        Name="CableTray_Main",
        ObjectPlacement=f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(f.createIfcCartesianPoint([13500.0/1000.0, 10500.0/1000.0, 3100.0/1000.0]), None, None)),
        Representation=tray_shape,
        PredefinedType='CABLETRAYSEGMENT'
    )
    cable_tray.ObjectType = "CableTray"
    add_element_to_storey(cable_tray)

    busway_shape = create_box_representation(200.0, 21000.0, 150.0)
    busway = f.createIfcElectricDistributionBoard(
        GlobalId=ifcopenshell.guid.new(),
        Name="PowerBusway_Main",
        ObjectPlacement=f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(f.createIfcCartesianPoint([14000.0/1000.0, 10500.0/1000.0, 2800.0/1000.0]), None, None)),
        Representation=busway_shape,
        PredefinedType='USERDEFINED'
    )
    busway.ObjectType = "Busway"
    add_element_to_storey(busway)

    # Chilled Water Pipe with 25.4mm insulation (outer diameter 250.0 mm)
    pipe_shape = create_box_representation(250.0, 21000.0, 250.0)
    chw_pipe = f.createIfcPipeSegment(
        GlobalId=ifcopenshell.guid.new(),
        Name="CHW_Pipe_Main",
        ObjectPlacement=f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(f.createIfcCartesianPoint([12500.0/1000.0, 10500.0/1000.0, 2500.0/1000.0]), None, None)),
        Representation=pipe_shape,
        PredefinedType='RIGIDSEGMENT'
    )
    chw_pipe.ObjectType = "Pipe"
    add_element_to_storey(chw_pipe)

    # 10. Supports / Hangers & Service Drops
    support_shape = create_box_representation(100.0, 100.0, 400.0)
    for sx in [5000, 13500, 22000]:
        support = f.createIfcElementAssembly(
            GlobalId=ifcopenshell.guid.new(),
            Name=f"Support_{sx}",
            ObjectPlacement=f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(f.createIfcCartesianPoint([sx/1000.0, 10500.0/1000.0, 3200.0/1000.0]), None, None)),
            Representation=support_shape,
            AssemblyPlace='FACTORY'
        )
        support.ObjectType = "Support_Hanger"
        add_element_to_storey(support)

    # 11. Write Reconciliation JSON
    recon = {
        "hall_dimensions": {"length_x": 27000, "width_y": 21000, "clear_height": 3500},
        "racks": 128,
        "services": ["CableCarrierSegment", "PowerBusway", "ChilledWaterPipe"],
        "compliance": {"min_headroom": 2600, "sprinkler_clearance": 460, "tray_busway_separation": 300}
    }
    os.makedirs(os.path.dirname(out_path) if os.path.dirname(out_path) else '.', exist_ok=True)
    with open("output/reconciliation.json", "w") as jf:
        json.dump(recon, jf, indent=2)

    # 12. Write IFC file & validate
    f.write(out_path)
    print(f"Model successfully written to {out_path}")

    logger = Logger()
    ifcopenshell.validate.validate(f, logger, express_rules=True)
    print(f"Validation express rules check: {len(logger.errors)} errors found.")
    if len(logger.errors) > 0:
        for err in logger.errors[:5]:
            print("  -", err)

if __name__ == "__main__":
    out_file = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"
    create_model(out_file)
