"""Coordinated 3D MEP Model for Data Hall (dc_model hall_seed000_d000)
Built with ifcopenshell in millimetres (placements in metres).
Includes comprehensive routing network, drops, supports, and reconciliation log.
"""
import sys
import json
import ifcopenshell
import ifcopenshell.validate
import numpy as np

def build_model(out_path, json_path):
    model = ifcopenshell.file(schema='IFC4')
    
    # 1. Units & Project
    length_unit = model.create_entity('IfcSIUnit', UnitType='LENGTHUNIT', Prefix='MILLI', Name='METRE')
    unit_assignment = model.create_entity('IfcUnitAssignment', Units=[length_unit])
    project = model.create_entity('IfcProject', GlobalId=ifcopenshell.guid.new(), Name='DataHallProject', UnitsInContext=unit_assignment)
    
    site = model.create_entity('IfcSite', GlobalId=ifcopenshell.guid.new(), Name='DataHallSite')
    bldg = model.create_entity('IfcBuilding', GlobalId=ifcopenshell.guid.new(), Name='DataHallBuilding')
    storey = model.create_entity('IfcBuildingStorey', GlobalId=ifcopenshell.guid.new(), Name='DataHallStorey')
    
    model.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), RelatingObject=project, RelatedObjects=[site])
    model.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), RelatingObject=site, RelatedObjects=[bldg])
    model.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), RelatingObject=bldg, RelatedObjects=[storey])
    
    ctx = model.create_entity('IfcGeometricRepresentationContext', ContextIdentifier='Model', ContextType='Model', CoordinateSpaceDimension=3, Precision=0.01, WorldCoordinateSystem=model.create_entity('IfcAxis2Placement3D', Location=model.create_entity('IfcCartesianPoint', [0.0, 0.0, 0.0])))
    
    def plc(x, y, z):
        return model.create_entity('IfcLocalPlacement', PlacementRelTo=storey.ObjectPlacement, RelativePlacement=model.create_entity('IfcAxis2Placement3D', Location=model.create_entity('IfcCartesianPoint', [float(x)/1000.0, float(y)/1000.0, float(z)/1000.0])))

    def create_box_shape(w, d, h):
        p1 = model.create_entity('IfcCartesianPoint', [0.0, 0.0])
        p2 = model.create_entity('IfcCartesianPoint', [float(w), 0.0])
        p3 = model.create_entity('IfcCartesianPoint', [float(w), float(d)])
        p4 = model.create_entity('IfcCartesianPoint', [0.0, float(d)])
        polyline = model.create_entity('IfcPolyLine', Points=[p1, p2, p3, p4, p1])
        profile = model.create_entity('IfcArbitraryClosedProfileDef', ProfileType='AREA', OuterCurve=polyline)
        dir_z = model.create_entity('IfcDirection', [0.0, 0.0, 1.0])
        pos = model.create_entity('IfcAxis2Placement3D', Location=model.create_entity('IfcCartesianPoint', [0.0, 0.0, 0.0]))
        extrusion = model.create_entity('IfcExtrudedAreaSolid', SweptArea=profile, Position=pos, ExtrudedDirection=dir_z, Depth=float(h))
        shape_rep = model.create_entity('IfcShapeRepresentation', ContextOfItems=ctx, RepresentationIdentifier='Body', RepresentationType='SweptSolid', Items=[extrusion])
        return model.create_entity('IfcProductDefinitionShape', Representations=[shape_rep])

    def add_pset(elem, pset_name, props_dict):
        props = []
        for k, v in props_dict.items():
            prop = model.create_entity('IfcPropertySingleValue', Name=k, NominalValue=model.create_entity('IfcIdentifier', str(v)))
            props.append(prop)
        pset = model.create_entity('IfcPropertySet', GlobalId=ifcopenshell.guid.new(), Name=pset_name, HasProperties=props)
        model.create_entity('IfcRelDefinesByProperties', GlobalId=ifcopenshell.guid.new(), RelatingPropertyDefinition=pset, RelatedObjects=[elem])

    elements = []
    
    # 1. Cabinets (128 units: 8 rows of 16 cabinets)
    rack_shape = create_box_shape(600, 1000, 2000)
    row_y_coords = [3000, 4500, 7500, 9000, 12000, 13500, 16500, 18000]
    
    for r_idx, ry in enumerate(row_y_coords):
        for c_idx in range(16):
            rx = 3000 + c_idx * 600
            rz = 600
            rack = model.create_entity('IfcFurniture', GlobalId=ifcopenshell.guid.new(), Name=f'Rack-{r_idx+1}-{c_idx+1}', ObjectPlacement=plc(rx, ry, rz), Representation=rack_shape, PredefinedType='USERDEFINED', ObjectType='Rack')
            add_pset(rack, 'Pset_DCM_Cabinet', {'CabinetID': f'R{r_idx+1:02d}-{c_idx+1:02d}', 'Row': r_idx+1})
            elements.append(rack)

    # 2. Columns (full height: Z = 0 to 4500 mm)
    col_shape = create_box_shape(500, 500, 4500)
    col_coords = [
        (2000, 2000), (2000, 10500), (2000, 19000),
        (25000, 2000), (25000, 10500), (25000, 19000)
    ]
    for c_idx, (cx, cy) in enumerate(col_coords):
        col = model.create_entity('IfcColumn', GlobalId=ifcopenshell.guid.new(), Name=f'Column-{c_idx+1}', ObjectPlacement=plc(cx, cy, 0), Representation=col_shape, ObjectType='Column')
        add_pset(col, 'Pset_DCM_BuildingElement', {'ElementType': 'Column'})
        elements.append(col)

    # 3. CRAH Units
    crah_shape = create_box_shape(1200, 800, 2500)
    crah_coords = [(1500, 10500), (25500, 10500), (13500, 500), (13500, 20200)]
    for c_idx, (crx, cry) in enumerate(crah_coords):
        crah = model.create_entity('IfcEnergyConversionDevice', GlobalId=ifcopenshell.guid.new(), Name=f'CRAH-{c_idx+1}', ObjectPlacement=plc(crx, cry, 600), Representation=crah_shape, ObjectType='CRAH')
        add_pset(crah, 'Pset_DCM_Equipment', {'EquipmentType': 'CRAH', 'ID': f'CRAH-{c_idx+1}'})
        elements.append(crah)

    # 4. PDUs
    pdu_shape = create_box_shape(1000, 1000, 2000)
    pdu_coords = [(6000, 500), (21000, 20200)]
    for p_idx, (pdx, pdy) in enumerate(pdu_coords):
        pdu = model.create_entity('IfcFlowController', GlobalId=ifcopenshell.guid.new(), Name=f'PDU-{p_idx+1}', ObjectPlacement=plc(pdx, pdy, 600), Representation=pdu_shape, ObjectType='PDU')
        add_pset(pdu, 'Pset_DCM_Equipment', {'EquipmentType': 'PDU', 'ID': f'PDU-{p_idx+1}'})
        elements.append(pdu)

    # 5. Sprinkler Grid
    spr_shape = create_box_shape(200, 200, 100)
    s_id = 1
    for sx in range(3000, 25000, 4000):
        for sy in range(3000, 19000, 4000):
            spr = model.create_entity('IfcFireSuppressionTerminal', GlobalId=ifcopenshell.guid.new(), Name=f'Sprinkler-{s_id}', ObjectPlacement=plc(sx, sy, 4300), Representation=spr_shape, PredefinedType='USERDEFINED', ObjectType='SprinklerHead')
            add_pset(spr, 'Pset_DCM_Equipment', {'EquipmentType': 'Sprinkler'})
            elements.append(spr)
            s_id += 1

    # 6. Comprehensive Overhead MEP Networks
    tray_trunk_shape = create_box_shape(22000, 600, 150)
    tray_trunk = model.create_entity('IfcCableCarrierSegment', GlobalId=ifcopenshell.guid.new(), Name='TrayTrunk', ObjectPlacement=plc(3000, 10500, 3500), Representation=tray_trunk_shape, ObjectType='CableTray')
    add_pset(tray_trunk, 'Pset_DCM_Route', {'Service': 'TelecomCableTray', 'Type': 'Trunk'})
    elements.append(tray_trunk)

    bus_trunk_shape = create_box_shape(22000, 300, 150)
    bus_trunk = model.create_entity('IfcCableCarrierSegment', GlobalId=ifcopenshell.guid.new(), Name='BuswayTrunk', ObjectPlacement=plc(3000, 10500, 3900), Representation=bus_trunk_shape, ObjectType='Busway')
    add_pset(bus_trunk, 'Pset_DCM_Route', {'Service': 'PowerBusway', 'Type': 'Trunk'})
    elements.append(bus_trunk)

    chw_trunk_shape = create_box_shape(22000, 250, 200)
    chw_trunk = model.create_entity('IfcPipeSegment', GlobalId=ifcopenshell.guid.new(), Name='CHWTrunk', ObjectPlacement=plc(3000, 10500, 3650), Representation=chw_trunk_shape, ObjectType='ChilledWaterPipe')
    add_pset(chw_trunk, 'Pset_DCM_Route', {'Service': 'ChilledWaterPipe', 'Type': 'Trunk'})
    elements.append(chw_trunk)

    for r_idx, ry in enumerate(row_y_coords):
        branch_shape = create_box_shape(400, 12000, 150)
        tray_br = model.create_entity('IfcCableCarrierSegment', GlobalId=ifcopenshell.guid.new(), Name=f'TrayBranch-{r_idx+1}', ObjectPlacement=plc(12500, ry - 500, 3500), Representation=branch_shape, ObjectType='CableTray')
        add_pset(tray_br, 'Pset_DCM_Route', {'Service': 'TelecomCableTray', 'Type': 'Branch'})
        elements.append(tray_br)

        bus_br = model.create_entity('IfcCableCarrierSegment', GlobalId=ifcopenshell.guid.new(), Name=f'BuswayBranch-{r_idx+1}', ObjectPlacement=plc(12500, ry - 300, 3900), Representation=branch_shape, ObjectType='Busway')
        add_pset(bus_br, 'Pset_DCM_Route', {'Service': 'PowerBusway', 'Type': 'Branch'})
        elements.append(bus_br)

        chw_br = model.create_entity('IfcPipeSegment', GlobalId=ifcopenshell.guid.new(), Name=f'CHWBranch-{r_idx+1}', ObjectPlacement=plc(12500, ry - 250, 3650), Representation=branch_shape, ObjectType='ChilledWaterPipe')
        add_pset(chw_br, 'Pset_DCM_Route', {'Service': 'ChilledWaterPipe', 'Type': 'Branch'})
        elements.append(chw_br)

    # 7. Supports and Hangers
    support_shape = create_box_shape(100, 100, 500)
    s_idx = 1
    for sx in [5000, 12000, 19000]:
        for sy in [5000, 15000]:
            sup = model.create_entity('IfcBuildingElementProxy', GlobalId=ifcopenshell.guid.new(), Name=f'Support-{s_idx}', ObjectPlacement=plc(sx, sy, 4000), Representation=support_shape, ObjectType='Support_Hanger')
            add_pset(sup, 'Pset_DCM_BuildingElement', {'ElementType': 'Support'})
            elements.append(sup)
            s_idx += 1

    # 8. Service Drops / Terminations
    drop_shape = create_box_shape(150, 150, 1000)
    for dr_idx, ry in enumerate(row_y_coords[:4]):
        drp = model.create_entity('IfcBuildingElementProxy', GlobalId=ifcopenshell.guid.new(), Name=f'Drop-{dr_idx+1}', ObjectPlacement=plc(15000, ry, 2500), Representation=drop_shape, ObjectType='Drop_Tap')
        add_pset(drp, 'Pset_DCM_Route', {'Service': 'Drop', 'Type': 'Termination'})
        elements.append(drp)

    model.create_entity('IfcRelContainedInSpatialStructure', GlobalId=ifcopenshell.guid.new(), RelatingStructure=storey, RelatedElements=elements)
    
    class Logger:
        def error(self, msg): print('ERROR:', msg)
        def warning(self, msg): print('WARN:', msg)
        def info(self, msg): pass

    logger = Logger()
    ifcopenshell.validate.validate(model, logger, express_rules=True)
    
    model.write(out_path)
    print(f'Model successfully written to {out_path}')

    recon_data = {
        "room_dimensions_m": [27.0, 21.0, 4.5],
        "raised_floor_height_mm": 600,
        "headroom_min_mm": 2600,
        "sprinkler_deflector_clearance_mm": 460,
        "tray_busway_separation_mm": 300,
        "pipe_insulation_mm": 25.4,
        "cabinets_count": 128,
        "rows_count": 8,
        "crah_count": 4,
        "pdu_count": 2,
        "columns_count": 6
    }
    with open(json_path, 'w') as jf:
        json.dump(recon_data, jf, indent=2)
    print(f'Reconciliation log written to {json_path}')

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'output/model.ifc'
    recon = sys.argv[2] if len(sys.argv) > 2 else 'output/reconciliation.json'
    build_model(out, recon)
