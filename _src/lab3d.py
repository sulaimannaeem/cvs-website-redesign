"""CVS Lab 3D: three.js scenes showing every CVS product installed in context.

Text lives in the HTML (hidden data blocks) so i18n.py translates it like any other page;
the JS app in site/assets/js/lab3d/ reads it from the DOM. Scene geometry lives in JS.
"""
import hashlib, json, os, re

FLOORS = [('roof', 'Roof & plant room'), ('l7', 'Level 7 · Offices'), ('l6', 'Level 6 · Offices'), ('l5', 'Level 5 · Hotel corridor'),
          ('l4', 'Level 4 · Fire compartment'), ('l3', 'Level 3 · Offices'), ('l2', 'Level 2 · Offices'),
          ('l1', 'Level 1 · Restaurant & kitchen'), ('l0', 'Lobby'), ('b1', 'Basement plant')]

# slug -> (floor, where it goes). Floors match FLOORS ids used by tower.js.
TOWER = {
    'smoke-fans': ('roof', 'Roof-mounted smoke extract fan. During a fire it pulls smoke up the fire-rated riser and out of the building.'),
    'axial-fans': ('roof', 'Axial fan supplying fresh air to pressurise the escape stair, and for general supply and extract duty.'),
    'centrifugal-fans': ('roof', 'Centrifugal fan at the top of the kitchen extract riser, drawing grease-laden air from the kitchen hood.'),
    'backdraft-dampers': ('roof', 'Backdraft damper after the stair pressurisation fan, preventing reverse airflow when the fan stops.'),
    'pressure-relief-dampers': ('roof', 'Pressure relief damper on the stair core, venting excess pressure while the stair is pressurised.'),
    'rectangular-silencer': ('roof', 'Attenuator on the air handling unit outlet, cutting fan noise before it travels down the ductwork.'),
    'round-silencer': ('roof', 'Round silencer on the stair pressurisation fan, keeping fan noise off the roof and out of the stair.'),
    'fixed-louvers': ('roof', 'Fixed louver on the plant room fresh-air intake.'),
    'acoustical-louvers': ('roof', 'Acoustic louver screen around the plant deck, reducing equipment noise for neighbours.'),
    'sand-trap-louvers': ('roof', 'Fresh-air intake louver that separates sand and dust before it reaches the plant.'),
    'wind-driven-rain-louvers': ('roof', 'Intake louver that rejects wind-driven rain at the plant room wall.'),
    'adjustable-louvers': ('roof', 'Adjustable louver on the facade, controlling outside air for free cooling.'),
    'combination-louvers': ('roof', 'Combination louver on the plant room: weather protection and airflow control in one.'),
    'airfoil-blade-combination-fire-smoke-dampers': ('l7', 'Combination fire/smoke damper where the main duct leaves the riser shaft.'),
    'spiral-round-seamed-ductwork': ('l7', 'Spiral round ductwork distributing supply air across the open-plan office.'),
    'round-dampers': ('l7', 'Round control damper balancing airflow in the branch ducts.'),
    'bypass-vav-cav-boxes': ('l7', 'Bypass VAV box for zones served by constant-volume air handling units.'),
    'round-access-doors': ('l7', 'Round access door on the spiral duct for inspection.'),
    '3v-blade-combination-fire-smoke-dampers': ('l5', '3V-blade combination fire/smoke damper where the corridor duct crosses into the riser.'),
    'corridor-dampers': ('l5', 'UL-classified corridor damper in the corridor ceiling, part of the corridor smoke management system.'),
    'out-of-wall-front-access-combination-fire-smoke-dampers': ('l5', 'Combination fire/smoke damper with out-of-wall, front-access installation.'),
    '3v-blade-smoke-dampers': ('l5', '3V-blade smoke damper on the corridor branch duct.'),
    'out-of-wall-front-access-smoke-dampers': ('l5', 'Smoke damper installed out of the wall with front access, for tight corridor ceilings.'),
    'smoke-dampers': ('l5', 'Smoke damper controlling how smoke moves through the duct system during a fire.'),
    'out-of-wall-and-front-access-dampers': ('l5', 'Corridor smoke management damper serviced from the front where the wall itself cannot be reached.'),
    'rectangular-ductwork': ('l4', 'Main rectangular supply duct running through the ceiling void from the riser.'),
    'multi-blade-fire-dampers': ('l4', 'Multi-blade fire damper where the large supply main leaves the riser shaft.'),
    'square-rectangular-access-doors': ('l4', 'Access door in the duct for inspecting and cleaning dampers and coils.'),
    'rectangular-dampers': ('l4', 'Rectangular control damper balancing supply air to each office zone.'),
    'static-fire-dampers': ('l4', 'Static fire damper for systems that shut down on a fire alarm.'),
    'pressure-independent-vav-cav-boxes': ('l4', 'Pressure-independent VAV box delivering exactly the airflow each zone needs, whatever the duct pressure.'),
    'ceiling-dampers': ('l4', 'Ceiling radiation damper keeping the fire-rated ceiling intact at diffuser openings.'),
    'airfoil-blade-smoke-dampers': ('l4', 'Low-leakage airfoil-blade smoke damper that opens on the fire floor to extract smoke.'),
    'non-coated-fire-rated-ductwork': ('l4', 'SAFE4 fire-rated ductwork forming the smoke extract riser, crossing compartment walls without fire dampers and with no coating needed.'),
    'combination-fire-smoke-dampers': ('l1', 'Combination fire/smoke damper at the riser connection on this floor.'),
    'fire-dampers': ('l1', 'Fire damper where the duct passes through the compartment wall between restaurant and kitchen.'),
    'true-round-combination-fire-smoke-dampers': ('l1', 'True-round combination fire/smoke damper at a fire-rated wall on round duct.'),
    'true-round-smoke-dampers': ('l1', 'True-round smoke damper on round branch ducts in the restaurant.'),
    'kitchen-exhaust-grease-duct-insulation': ('l1', 'Grease duct insulation wrapped around the kitchen extract duct, to NFPA 96.'),
    'fire-rated-access-doors': ('l1', 'Fire-rated access door on the grease duct for cleaning and inspection.'),
    'dynamic-fire-dampers': ('l0', 'Dynamic fire damper, rated to close against airflow in systems that keep running during a fire.'),
}
TOWER_ROLES = {
    'fire': 'Fire scenario: closes as its fusible link melts at 74 °C.',
    'combo': 'Fire scenario: closes on the alarm signal so smoke cannot spread through the ductwork.',
    'smokeFire': 'Fire scenario: opens on the fire floor to extract smoke.',
    'smokeOther': 'Fire scenario: stays closed to protect this floor.',
    'vav': 'Fire scenario: closes when the air handling unit stops.',
    'ceiling': 'Fire scenario: closes to keep the fire-rated ceiling intact.',
    'corridor': 'Fire scenario: closes to protect the escape corridor.',
    'smokeFan': 'Fire scenario: runs at full speed to exhaust smoke.',
    'pressFan': 'Fire scenario: starts to pressurise the escape stair.',
    'backdraft': 'Fire scenario: opens as the pressurisation fan starts.',
    'relief': 'Fire scenario: opens to limit the stair pressure.',
    'kitchenFan': 'Fire scenario: stops with the kitchen extract system.',
    'control': 'Fire scenario: closes with the supply air system.',
    'louver': 'Fire scenario: closes as the air handling unit stops.',
}

# step id, camera preset, products featured, title, text
TOWER_STEPS = [
    ('detect', 'fire', ['static-fire-dampers'], 'Fire detected on Level 4',
     'A fire starts in the office compartment. Smoke detectors signal the fire alarm panel and the life safety sequence begins.'),
    ('hvac', 'fire', ['pressure-independent-vav-cav-boxes', 'bypass-vav-cav-boxes', 'combination-louvers'], 'Normal ventilation stops',
     'The air handling unit stops and the VAV boxes close, so the building no longer feeds fresh air to the fire.'),
    ('fire', 'fireDampers', ['static-fire-dampers', 'multi-blade-fire-dampers', 'ceiling-dampers'], 'Fire dampers close',
     'Fusible links melt at 74 °C: the curtain fire damper drops in the compartment wall, the multi-blade fire damper seals the riser and ceiling dampers close.'),
    ('isolate', 'overview', ['combination-fire-smoke-dampers', 'airfoil-blade-combination-fire-smoke-dampers', '3v-blade-combination-fire-smoke-dampers', 'corridor-dampers'], 'Smoke isolation on every floor',
     'Combination fire & smoke dampers and corridor dampers close on the other floors, so smoke cannot travel through the ductwork.'),
    ('extract', 'extract', ['airfoil-blade-smoke-dampers', 'non-coated-fire-rated-ductwork'], 'Smoke extraction opens',
     'On the fire floor the airfoil-blade smoke damper opens. Smoke is drawn into SAFE4 fire-rated ductwork, which crosses the compartment wall without a damper.'),
    ('fans', 'roof', ['smoke-fans'], 'Smoke exhaust fans at full speed',
     'The roof smoke exhaust fans ramp up and discharge hot smoke above the roof, keeping the floor below tenable.'),
    ('stair', 'stair', ['axial-fans', 'round-silencer', 'backdraft-dampers', 'pressure-relief-dampers'], 'Escape stair pressurised',
     'The axial fan pushes fresh air through the round silencer and backdraft damper into the stair. Pressure relief dampers keep the doors easy to open.'),
    ('safe', 'overview', [], 'Escape routes stay clear',
     'Smoke is contained and extracted, the stair is smoke-free and people can evacuate safely.'),
]

TUNNEL = {
    'tunnel-ventilation-fans': ('bore', 'Reversible jet fans hung in pairs at the tunnel crown. They set the airflow direction and push smoke downstream, away from people held upstream of a fire.'),
    'tunnel-dampers': ('vent', 'Heavy-duty tunnel dampers at the foot of the ventilation shaft, isolating the shaft in normal operation and opening for smoke extraction.'),
    'smoke-fans': ('vent', 'High-temperature axial fan in the ventilation building, extracting hot smoke from the tunnel through the shaft.'),
    'rectangular-silencer': ('vent', 'Splitter attenuators either side of the extraction fan, keeping fan noise inside the ventilation building.'),
    'sand-trap-louvers': ('vent', 'Sand trap louvers on the ventilation building intake, separating sand and dust before air reaches the plant.'),
    'axial-fans': ('xp', 'Axial fan pressurising the cross passage, so smoke cannot enter the escape route to the parallel bore.'),
    'backdraft-dampers': ('xp', 'Backdraft damper after the pressurisation fan, preventing reverse airflow when the fan is off.'),
}
TUNNEL_STEPS = [
    ('detect', 'fire', [], 'Vehicle fire in the tunnel',
     'A car catches fire. Linear heat detection raises the alarm, the portals close to traffic and vehicles upstream come to a stop.'),
    ('jets', 'jets', ['tunnel-ventilation-fans'], 'Jet fans set the airflow',
     'The jet fans ramp up in the direction of traffic. The airflow pushes smoke downstream, away from the queue of vehicles and people upstream of the fire.'),
    ('shaft', 'shaft', ['tunnel-dampers'], 'Shaft dampers open',
     'Tunnel dampers at the foot of the ventilation shaft open, connecting the tunnel to the extraction fan.'),
    ('fans', 'fans', ['smoke-fans', 'rectangular-silencer'], 'Extraction fan runs',
     'The high-temperature axial fan draws smoke up the shaft and out of the stack. Attenuators either side of the fan keep the noise inside the building.'),
    ('escape', 'escape', ['axial-fans', 'backdraft-dampers'], 'Cross passage pressurised',
     'The axial fan pressurises the cross passage and the backdraft damper opens. People walk through the fire door into the smoke-free parallel bore.'),
    ('safe', 'overview', [], 'Upstream stays clear',
     'Smoke is held downstream of the fire and extracted at the shaft, so people upstream can escape and firefighters can approach.'),
]

CARPARK = {
    'car-park-jet-fans': ('b1', 'Jet fans under the car park soffit. They push exhaust fumes and, in a fire, smoke towards the extract point, with no ductwork needed.'),
    'smoke-fans': ('plant', 'High-temperature axial extract fans, duty and standby, drawing air and smoke out of the car park.'),
    'rectangular-silencer': ('plant', 'Attenuator ahead of each extract fan, cutting fan noise before it reaches the car park and the street.'),
    'backdraft-dampers': ('plant', 'Backdraft damper on each fan outlet, so air cannot flow back through the fan that is not running.'),
    'non-coated-fire-rated-ductwork': ('plant', 'SAFE4 fire-rated ductwork carrying hot smoke from the extract fans up to street level.'),
    'fire-rated-access-doors': ('plant', 'Fire-rated access door on the smoke extract riser for inspection and cleaning.'),
    'axial-fans': ('intake', 'Axial supply fan at the foot of the fresh-air shaft, bringing in make-up air.'),
    'fixed-louvers': ('street', 'Fixed louver on the fresh-air intake at street level.'),
    'rectangular-ductwork': ('elec', 'Galvanised rectangular ductwork ventilating the electrical room.'),
    'fire-dampers': ('elec', 'Fire damper where the ventilation duct enters the fire-rated electrical room.'),
    'square-rectangular-access-doors': ('elec', 'Access door beside the fire damper for inspecting and resetting its fusible link.'),
}
CARPARK_STEPS = [
    ('detect', 'fire', [], 'Car fire on level B1',
     'A parked car catches fire. Heat detectors raise the alarm and the ventilation switches from fume control to fire mode.'),
    ('jets', 'jets', ['car-park-jet-fans'], 'Jet fans drive the smoke',
     'The jet fans run at full speed, pushing smoke along the soffit towards the extract point and keeping the approach from the ramp clear.'),
    ('extract', 'extract', ['smoke-fans', 'rectangular-silencer', 'backdraft-dampers'], 'Smoke fans extract',
     'The high-temperature extract fans run at full speed and their backdraft dampers open. Smoke is drawn through the attenuators into the plant room.'),
    ('riser', 'riser', ['non-coated-fire-rated-ductwork', 'fire-rated-access-doors'], 'Fire-rated riser to street level',
     'Hot smoke rises through SAFE4 fire-rated ductwork and discharges at street level, well away from the fresh-air intake.'),
    ('supply', 'supply', ['axial-fans', 'fixed-louvers'], 'Make-up air from the intake shaft',
     'The axial supply fan draws fresh air through the street-level louver and down the intake shaft, replacing the air that is extracted.'),
    ('isolate', 'elec', ['fire-dampers', 'square-rectangular-access-doors'], 'Electrical room sealed',
     'The fire damper on the electrical room duct closes when its fusible link melts, keeping the fire-rated room intact.'),
    ('safe', 'overview', [], 'Clear approach for firefighters',
     'Smoke is confined between the fire and the extract point, so firefighters can reach the fire from the ramp side.'),
]

WAREHOUSE = {
    'smoke-fans': ('roof', 'Roof-mounted smoke exhaust fans over the high-bay racks, venting smoke and heat in a fire.'),
    'sand-trap-louvers': ('store', 'Low-level sand trap louvers letting in make-up air while keeping desert sand away from the stock.'),
    'atex-ex': ('roof', 'ATEX-certified extract fans for the solvent store, safe to run in a potentially explosive atmosphere.'),
    'industrial-dampers': ('atex', 'Heavy-duty industrial damper isolating the solvent store extract duct.'),
    'spiral-round-seamed-ductwork': ('atex', 'Spiral ductwork collecting heavy solvent vapours at low level and carrying them to the ATEX fans.'),
    'wind-driven-rain-louvers': ('atex', 'Make-up air louver on the solvent store wall that keeps out wind-driven rain.'),
    'backdraft-dampers': ('atex', 'Backdraft damper behind the make-up louver, closing if the extract stops.'),
    'rectangular-ductwork': ('office', 'Supply ductwork from the rooftop air handling unit to the offices.'),
    'rectangular-silencer': ('roof', 'Attenuator on the air handling unit outlet, keeping plant noise out of the offices.'),
    'pressure-relief-dampers': ('office', 'Pressure relief damper on the office wall, venting excess supply air so doors open easily.'),
}
WAREHOUSE_STEPS = [
    ('detect', 'fire', [], 'Fire in the high-bay racks',
     'A fire starts in the pallet racking. Smoke rises to the roof and the fire alarm starts the smoke control sequence.'),
    ('hvac', 'office', ['rectangular-ductwork', 'rectangular-silencer', 'pressure-relief-dampers'], 'Office air handling stops',
     'The rooftop air handling unit shuts down and the pressure relief damper closes, so the offices are not fed smoky outside air.'),
    ('vent', 'roof', ['smoke-fans'], 'Roof smoke fans start',
     'Smoke exhaust fans on the roof ramp up, venting smoke and heat and keeping a clear layer above the floor.'),
    ('makeup', 'makeup', ['sand-trap-louvers'], 'Make-up air at low level',
     'Sand trap louvers low in the wall let fresh air in to replace the extracted smoke, keeping the escape routes clear.'),
    ('atex', 'atex', ['atex-ex', 'industrial-dampers', 'spiral-round-seamed-ductwork', 'wind-driven-rain-louvers', 'backdraft-dampers'], 'Solvent store stays safe',
     'In the fire-rated solvent store the ATEX fans keep extracting through the industrial damper, holding vapours below the explosive limit. Make-up air enters through the louver and backdraft damper.'),
    ('safe', 'overview', [], 'Escape routes stay clear',
     'Smoke is vented at the roof and the hazardous area stays ventilated while people leave and firefighters tackle the fire.'),
]

DATACENTRE = {
    'fire-dampers': ('hallB', 'Fire damper where the fresh-air duct passes through the data hall wall.'),
    'smoke-dampers': ('hallB', 'Smoke damper on the purge extract duct, kept shut while the extinguishing gas holds and opened afterwards to clear the hall.'),
    'pressure-relief-dampers': ('hallB', 'Pressure relief damper venting the overpressure of the clean-agent gas discharge, protecting the hall walls and ceiling.'),
    'rectangular-ductwork': ('roof', 'Fresh-air ductwork from the rooftop air handling unit to the data halls.'),
    'rectangular-dampers': ('roof', 'Motorised control damper modulating outside air into the air handling unit.'),
    'rectangular-silencer': ('roof', 'Attenuator on the air handling unit outlet.'),
    'combination-louvers': ('roof', 'Combination louver on the air handling unit intake: weather protection and shut-off in one.'),
    'acoustical-louvers': ('roof', 'Acoustic louver screen around the rooftop condensers, reducing plant noise at the site boundary.'),
    'axial-fans': ('roof', 'Axial purge fan that extracts smoke and spent extinguishing gas after the hold time.'),
    'spiral-round-seamed-ductwork': ('noc', 'Spiral ductwork supplying the operations room.'),
    'pressure-independent-vav-cav-boxes': ('noc', 'Pressure-independent VAV box giving the operations room exactly the airflow it needs.'),
}
DATACENTRE_STEPS = [
    ('detect', 'fire', [], 'Smoke detected in data hall B',
     'Aspirating smoke detection picks up an overheating server rack before the fire can spread. The alarm sounds and the countdown to gas discharge starts.'),
    ('isolate', 'isolate', ['fire-dampers', 'rectangular-dampers', 'smoke-dampers'], 'Dampers isolate the hall',
     'Fresh air to the hall stops and the fire and smoke dampers close, sealing the room so the extinguishing gas can reach its design concentration.'),
    ('discharge', 'discharge', ['pressure-relief-dampers'], 'Gas suppression discharges',
     'Clean-agent gas floods the hall and the pressure relief damper opens to vent the brief overpressure. Nobody may enter the hall during discharge.'),
    ('hold', 'hold', ['fire-dampers', 'smoke-dampers'], 'Hold time',
     'The dampers stay closed while the gas holds and puts out the fire. The cooling units keep recirculating air inside the hall.'),
    ('purge', 'purge', ['smoke-dampers', 'axial-fans'], 'Smoke and gas extracted',
     'After the hold time the purge smoke damper opens and the axial purge fan clears smoke and spent gas from the hall.'),
    ('safe', 'overview', ['pressure-independent-vav-cav-boxes'], 'Hall B back in service',
     'The hall is clear. Data hall A kept running throughout and the operations room stayed fully ventilated.'),
]

ROLE_TEXT = {
    'jetFanTunnel': 'Fire scenario: ramps to full speed to push smoke downstream.',
    'jetFanCar': 'Fire scenario: switches to full speed to drive smoke to the extract point.',
    'shaftDamper': 'Fire scenario: opens so smoke can be extracted up the shaft.',
    'extractFan': 'Fire scenario: runs at full speed to extract smoke.',
    'xpFan': 'Fire scenario: starts to pressurise the cross passage.',
    'fanBackdraft': 'Fire scenario: opens as its fan starts.',
    'supplyFan': 'Fire scenario: supplies make-up air for the extract fans.',
    'atexFan': 'Fire scenario: keeps running so solvent vapours stay below the explosive limit.',
    'industrial': 'Fire scenario: stays open for the ATEX extract.',
    'officeRelief': 'Fire scenario: closes when the office supply air stops.',
    'isoFire': 'Fire scenario: closes on the suppression signal to keep the gas in the hall.',
    'purgeDamper': 'Fire scenario: stays shut during the hold time, then opens to purge the hall.',
    'gasRelief': 'Fire scenario: opens briefly to vent the discharge overpressure.',
    'outsideAir': 'Fire scenario: shuts off outside air to the hall.',
    'purgeFan': 'Fire scenario: runs after the hold time to purge smoke and gas.',
    'vavNoc': 'Fire scenario: keeps serving the operations room.',
}

SCENES = [
    dict(key='tower', path='/product-lab/', icon='building', name='High-rise tower', h1='Inside a high-rise tower',
         intro='Every CVS product, installed where it works. Select a product to inspect it, follow the airflow, or run the fire scenario.',
         aria='3D cutaway of a high-rise tower showing where CVS products are installed',
         title='CVS Lab – Inside a high-rise tower in 3D | CVS',
         desc='An interactive 3D high-rise tower showing where CVS HVAC, fire and smoke dampers, fans, louvers, attenuators and passive fire protection products are installed, with live airflow and a fire-scenario demo.',
         zones=FLOORS, products=TOWER, steps=TOWER_STEPS, roles=TOWER_ROLES, fire='Fire scenario · Level 4', fly='Locate in tower',
         legend=[('#4da3ff', 'Supply air'), ('#6ff0ff', 'Fresh air'), ('#ffa24a', 'Kitchen exhaust'), ('#d0d3d8', 'Smoke extract'), ('#a9f0ff', 'Stair pressurisation')]),
    dict(key='tunnel', path='/product-lab/road-tunnel/', icon='tunnel', name='Road tunnel', h1='Inside a road tunnel',
         intro='Longitudinal ventilation with jet fans, a ventilation shaft and a pressurised cross passage. Select a product to inspect it, or run the fire scenario.',
         aria='3D cutaway of a road tunnel showing where CVS products are installed',
         title='CVS Lab – Inside a road tunnel in 3D | CVS',
         desc='An interactive 3D road tunnel with reversible jet fans, tunnel dampers, high-temperature extraction fans, attenuators and sand trap louvers, plus a vehicle-fire scenario.',
         zones=[('vent', 'Ventilation building'), ('bore', 'Tunnel bore'), ('xp', 'Cross passage')], products=TUNNEL, steps=TUNNEL_STEPS,
         roles={'jetFan': ROLE_TEXT['jetFanTunnel'], 'shaftDamper': ROLE_TEXT['shaftDamper'], 'extractFan': ROLE_TEXT['extractFan'], 'pressFan': ROLE_TEXT['xpFan'], 'backdraft': ROLE_TEXT['fanBackdraft']},
         fire='Fire scenario · Tunnel bore', fly='Locate in tunnel',
         legend=[('#6ff0ff', 'Longitudinal airflow'), ('#4da3ff', 'Plant room supply'), ('#d0d3d8', 'Smoke extract'), ('#a9f0ff', 'Cross-passage pressurisation')]),
    dict(key='carpark', path='/product-lab/car-park/', icon='car', name='Car park', h1='Inside a basement car park',
         intro='Jet fan ventilation, smoke extraction and fire-rated plant. Select a product to inspect it, or run the fire scenario.',
         aria='3D cutaway of a basement car park showing where CVS products are installed',
         title='CVS Lab – Inside a basement car park in 3D | CVS',
         desc='An interactive 3D basement car park with jet fans, smoke extract fans, attenuators, fire-rated ductwork, fire dampers and access doors, plus a car-fire scenario.',
         zones=[('street', 'Street level'), ('b1', 'Basement car park'), ('plant', 'Smoke extract plant room'), ('intake', 'Fresh-air intake shaft'), ('elec', 'Electrical room')],
         products=CARPARK, steps=CARPARK_STEPS,
         roles={'jetFan': ROLE_TEXT['jetFanCar'], 'extractFan': ROLE_TEXT['extractFan'], 'backdraft': ROLE_TEXT['fanBackdraft'], 'supplyFan': ROLE_TEXT['supplyFan'], 'fire': TOWER_ROLES['fire']},
         fire='Fire scenario · Level B1', fly='Locate in car park',
         legend=[('#6ff0ff', 'Fresh air'), ('#4da3ff', 'Jet fan airflow'), ('#ffa24a', 'Exhaust to extract'), ('#d0d3d8', 'Smoke extract')]),
    dict(key='warehouse', path='/product-lab/warehouse/', icon='grid', name='Warehouse', h1='Inside a warehouse',
         intro='High-bay storage with roof smoke exhaust, a hazardous-area solvent store and office HVAC. Select a product to inspect it, or run the fire scenario.',
         aria='3D cutaway of a warehouse showing where CVS products are installed',
         title='CVS Lab – Inside a warehouse in 3D | CVS',
         desc='An interactive 3D warehouse with roof smoke exhaust fans, ATEX fans and industrial dampers in a solvent store, large louvers, ductwork and attenuators, plus a rack-fire scenario.',
         zones=[('roof', 'Roof'), ('store', 'High-bay storage'), ('atex', 'Solvent store · ATEX zone'), ('office', 'Offices')],
         products=WAREHOUSE, steps=WAREHOUSE_STEPS,
         roles={'smokeFan': TOWER_ROLES['smokeFan'], 'atexFan': ROLE_TEXT['atexFan'], 'industrial': ROLE_TEXT['industrial'], 'relief': ROLE_TEXT['officeRelief'], 'backdraft': ROLE_TEXT['fanBackdraft']},
         fire='Fire scenario · High-bay store', fly='Locate in warehouse',
         legend=[('#4da3ff', 'Office supply air'), ('#6ff0ff', 'Make-up air'), ('#ffa24a', 'ATEX extract'), ('#d0d3d8', 'Smoke exhaust')]),
    dict(key='datacentre', path='/product-lab/data-centre/', icon='server', name='Data centre', h1='Inside a data centre',
         intro='Hot and cold aisle cooling, isolation dampers and gas suppression venting. Select a product to inspect it, or run the fire scenario.',
         aria='3D cutaway of a data centre showing where CVS products are installed',
         title='CVS Lab – Inside a data centre in 3D | CVS',
         desc='An interactive 3D data centre with hot and cold aisles, fire and smoke dampers, gas suppression pressure relief, control dampers, louvers, attenuators, ductwork and VAV boxes, plus a gas-suppression scenario.',
         zones=[('roof', 'Roof plant'), ('hallA', 'Data hall A'), ('hallB', 'Data hall B'), ('gallery', 'Cooling gallery'), ('noc', 'Operations room')],
         products=DATACENTRE, steps=DATACENTRE_STEPS,
         roles={'isoFire': ROLE_TEXT['isoFire'], 'purgeDamper': ROLE_TEXT['purgeDamper'], 'gasRelief': ROLE_TEXT['gasRelief'], 'outsideAir': ROLE_TEXT['outsideAir'], 'purgeFan': ROLE_TEXT['purgeFan'], 'vav': ROLE_TEXT['vavNoc']},
         fire='Fire scenario · Data hall B', fly='Locate in data centre',
         legend=[('#4da3ff', 'Cold aisle supply'), ('#ffa24a', 'Hot aisle return'), ('#6ff0ff', 'Fresh air'), ('#d0d3d8', 'Smoke purge'), ('#a9f0ff', 'Clean-agent discharge')]),
]
SCENE_BY = {s['key']: s for s in SCENES}

STRINGS = {
    'loading': 'Loading 3D scene…',
    'other': 'Featured in other scenes',
    'step': 'Step',
    'of': 'of',
    'run': 'Run fire scenario',
    'reset': 'Reset scenario',
    'running': 'Fire scenario running',
}

CERT_RE = re.compile(r'\b(UL ?555[CS]?|ULC|EN ?12101-3|EN ?1366(?:-\d+)?|BS ?476(?:-\d+)?|NFPA ?96|AMCA|ATEX|SMACNA|DW ?/?144|AHRI)\b')
CERT_TOP = {'life-safety-dampers': ['UL'], 'corridor-smoke-management-system-dampers': ['UL'], 'fans': ['AMCA'],
            'commercial-control-dampers': ['AMCA'], 'louvers': ['AMCA'], 'sound-attenuators': ['CERTIFIRE', 'INTERTEK'],
            'vav-boxes': ['AHRI (IN PROGRESS)'], 'hvac-ductwork': ['SMACNA', 'DW/144'],
            'non-coated-fire-rated-ductwork': ['CERTIFIRE', 'UL'], 'kitchen-exhaust-grease-duct-insulation': ['INTERTEK', 'UL', 'ULC']}


def certs(p, BY):
    txt = ' '.join([p['name'], p.get('teaser') or ''] + (p.get('desc') or []) + (p.get('bullets') or []))
    found = []
    for m in CERT_RE.findall(txt):
        m = re.sub(r'^(UL|EN|BS|NFPA) ?', r'\1 ', m).replace('DW ', 'DW').replace('DW144', 'DW/144')
        if m not in found: found.append(m)
    top = p['slug'] if not p['parent'] else p['parent']
    top = BY[top]['parent'] or top
    for c in CERT_TOP.get(p['slug'], CERT_TOP.get(top, [])):
        if c not in found and not (c == 'UL' and any(x.startswith('UL ') for x in found)): found.append(c)
    return found[:5]


def scenes_of(slug):
    return [s for s in SCENES if slug in s['products']]


def page(P, BY, e, cut, I, FAM_COLOR, layout, ROOT, VER):
    def names(slug):
        return ' · '.join(f'<span>{e(x["name"])}</span>' for x in scenes_of(slug))

    leaves = {p['slug'] for p in P if not p['children']}
    placed = {s for sc in SCENES for s in sc['products']}
    assert leaves == placed, leaves ^ placed
    fams = list(FAM_COLOR)

    mods = {}
    for fn in sorted(os.listdir(os.path.join(ROOT, 'assets/js/lab3d'))):
        if fn.endswith('.js'):
            h = hashlib.md5(open(os.path.join(ROOT, 'assets/js/lab3d', fn), 'rb').read()).hexdigest()[:10]
            mods['/assets/js/lab3d/' + fn] = f'/assets/js/lab3d/{fn}?v={h}'
    imap = json.dumps({'imports': {'three': '/assets/vendor/three/three.module.min.js', 'three/addons/': '/assets/vendor/three/addons/', **mods}}, separators=(',', ':'))

    json_out = []
    for slug in sorted(placed):
        p = BY[slug]
        json_out.append({'slug': slug, 'name': p['name'], 'family': p['family'], 'certifications': certs(p, BY),
                         'image': cut(p['image'] or p.get('cat_image')), 'url': f'/products/{slug}/',
                         'scenes': [{'scene': s['key'], 'url': s['path'] + f'#p={slug}', 'zone': s['products'][slug][0], 'where': s['products'][slug][1]} for s in scenes_of(slug)]})
    d = ROOT / 'assets' / 'data'; d.mkdir(parents=True, exist_ok=True)
    (d / 'lab-products.json').write_text(json.dumps(json_out, ensure_ascii=False, indent=1))

    for sc in SCENES:
        here = sc['products']
        zname = dict(sc['zones'])

        def row(p, sub, other=False):
            return (f'<button class="l3-row{" l3-off" if other else ""}" data-slug="{p["slug"]}" style="--c:{FAM_COLOR[p["family"]]}">'
                    f'<img src="{cut(p["image"] or p.get("cat_image"))}" alt="" loading="lazy" width="40" height="40">'
                    f'<span><b>{e(p["name"])}</b><small>{sub}</small></span></button>')

        order = [z for z, _ in sc['zones']]
        groups = ''
        for f in fams:
            ss = sorted((s for s in here if BY[s]['family'] == f), key=lambda s: order.index(here[s][0]))
            rows = ''.join(row(BY[s], e(zname[here[s][0]])) for s in ss)
            if rows: groups += f'<div class="l3-group" style="--c:{FAM_COLOR[f]}"><h4>{e(f)}</h4>{rows}</div>'
        others = sorted(placed - set(here), key=lambda s: (fams.index(BY[s]['family']), BY[s]['name']))
        groups += f'<div class="l3-group l3-group-other"><h4>{e(STRINGS["other"])}</h4>{"".join(row(BY[s], names(s), True) for s in others)}</div>'

        data = ''
        for s in sorted(placed, key=lambda s: (s not in here, s)):
            p = BY[s]
            homes = scenes_of(s)
            home = sc if s in here else homes[0]
            zone, where = home['products'][s]
            loc = e(zname[zone]) if s in here else names(s)
            nav = ''.join(f'<a data-s="{x["key"]}" href="{x["path"]}#p={s}">{e(x["name"])}</a>' for x in homes)
            data += (f'<div class="l3-pd" data-slug="{s}" data-scene="{home["key"]}" data-floor="{zone}" data-color="{FAM_COLOR[p["family"]]}" data-img="{cut(p["image"] or p.get("cat_image"))}">'
                     f'<b>{e(p["name"])}</b><i>{e(p["family"])}</i><em>{loc}</em><p class="w">{e(where)}</p><p class="t">{e(p.get("teaser") or "")}</p>'
                     f'{"".join(f"<s>{e(c)}</s>" for c in certs(p, BY))}<a class="u" href="/products/{s}/">{e(p["name"])}</a><nav>{nav}</nav></div>')
        data += ''.join(f'<span data-k="role_{k}">{e(v)}</span>' for k, v in sc['roles'].items())
        data += ''.join(f'<span data-k="{k}">{e(v)}</span>' for k, v in STRINGS.items())
        data += ''.join(f'<span data-k="floor_{k}">{e(v)}</span>' for k, v in sc['zones'])

        steps = ''.join(f'<li data-step="{sid}" data-cam="{cam}" data-p="{" ".join(ps)}"><b>{e(t)}</b><span>{e(x)}</span><div class="l3-chips"></div></li>'
                        for sid, cam, ps, t, x in sc['steps'])
        scenes = ''.join(
            f'<a class="l3-scene{" on" if s is sc else ""}" href="{s["path"]}"{" aria-current=page" if s is sc else ""} title="{e(s["name"])}">{I(s["icon"])}<span>{e(s["name"])}</span></a>'
            for s in SCENES)
        legend = ''.join(f'<span style="--c:{c}"><i></i>{e(t)}</span>' for c, t in sc['legend'])
        body = f'''<section class="l3" data-l3 data-scene="{sc["key"]}">
  <div class="l3-stage">
    <canvas class="l3-canvas" role="img" aria-label="{e(sc["aria"])}"></canvas>
    <div class="l3-pins" aria-hidden="true"></div>
    <div class="l3-intro"><span class="eyebrow">CVS Lab · 3D</span><h1>{e(sc["h1"])}</h1>
      <p>{e(sc["intro"])}</p></div>
    <nav class="l3-scenes" aria-label="Scenes">{scenes}</nav>
    <div class="l3-legend" aria-hidden="true">{legend}</div>
    <div class="l3-bar" role="toolbar" aria-label="Scene controls">
      <button class="l3-tb l3-tb-list" data-act="list" aria-label="Products">{I("grid")}<span>Products</span></button>
      <button class="l3-tb on" data-act="air" aria-pressed="true" aria-label="Airflow"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 8h11a3 3 0 1 0-3-3M3 12h16a3 3 0 1 1-3 3M3 16h8"/></svg><span>Airflow</span></button>
      <button class="l3-tb on" data-act="labels" aria-pressed="true" aria-label="Labels"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="17" r="2.5"/><path d="M12 14.5V4M12 4h7"/></svg><span>Labels</span></button>
      <button class="l3-tb" data-act="home" aria-label="Reset view"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg><span>Reset view</span></button>
      <button class="l3-firebtn" data-act="fire"><i></i><span class="l3-fire-run">{e(STRINGS["run"])}</span><span class="l3-fire-reset">{e(STRINGS["reset"])}</span></button>
    </div>
    <div class="l3-fire" hidden aria-live="polite">
      <div class="l3-fire-head"><span class="eyebrow">{e(sc["fire"])}</span><span class="l3-fire-n mono"></span></div>
      <ol class="l3-steps">{steps}</ol>
      <div class="l3-fire-bar"><i></i></div>
    </div>
    <div class="l3-load" role="status"><span></span>{e(STRINGS["loading"])}</div>
    <div class="l3-nogl" hidden><span class="eyebrow">CVS Lab</span><h2>3D view unavailable</h2><p>Your browser or device does not support WebGL, which the interactive 3D scene needs. You can still browse every product and its documents.</p><a class="btn btn-primary" href="/products/">Browse all products {I("arrow")}</a></div>
    <p class="l3-hint">Drag to orbit · scroll to zoom · right-drag to pan</p>
  </div>
  <aside class="l3-list" aria-label="Products in this scene">
    <div class="l3-list-head"><div><span class="eyebrow">In this scene</span><b class="l3-count">{len(here)} products</b></div><button class="l3-x" data-act="list" aria-label="Close">{I("x")}</button></div>
    <label class="l3-search">{I("search")}<input type="search" placeholder="Search products" aria-label="Search products"></label>
    <div class="l3-groups">{groups}<p class="l3-empty" hidden>No products match your search.</p></div>
  </aside>
  <aside class="l3-detail" aria-label="Product detail" hidden>
    <button class="l3-x l3-dclose" data-act="close" aria-label="Close">{I("x")}</button>
    <div class="l3-view"><canvas class="l3-vcanvas" aria-hidden="true"></canvas><img class="l3-photo" alt="" hidden>
      <div class="l3-vtabs" role="tablist"><button class="on" data-v="3d" role="tab" aria-selected="true">3D model</button><button data-v="photo" role="tab" aria-selected="false">Photo</button></div>
      <span class="l3-vhint mono">Drag to rotate</span></div>
    <div class="l3-dbody"><span class="l3-dfam eyebrow"></span><h2 class="l3-dname"></h2><span class="l3-dloc mono"></span><p class="l3-dwhere"></p>
      <div class="l3-dcerts"></div><p class="l3-dfire"></p><p class="l3-dteaser"></p>
      <div class="l3-din"><span class="mono">Featured in</span><div class="l3-dscenes"></div></div>
      <div class="l3-dact"><a class="btn btn-primary btn-sm l3-dlink" href="/products/">View product page {I("arrow")}</a><button class="btn btn-ghost btn-sm" data-act="locate">{e(sc["fly"])}</button></div></div>
  </aside>
  <div class="l3-data" hidden>{data}</div>
</section>
<script type="importmap">{imap}</script>
<script type="module" src="{mods['/assets/js/lab3d/main.js']}"></script>'''
        layout(sc['path'], sc['title'], sc['desc'], body, active='/product-lab/', scripts=('main',))
