"""DWM3001CDK field harness definitions. Contact IDs belong to each module symbol."""
variants = [
 dict(code='Tag-300', number=1, model='HXJNLDC 602025', capacity=300,
      board='Micro-Lipo 4410', part='Adafruit 4410', library='MicroLipo_4410',
      pads=['JST +','JST -','BAT','GND'], ids=['JST2','JST1','H5','H4'],
      detail='JST-PH battery socket and BAT / GND breakout pads',
      setup=['Keep the 500 mA jumper open for 100 mA.',
             'Check the pack plug against the JST-PH socket.',
             'Use a matching adapter if the pitch differs.'],
      limits=['BAT connects directly to the battery socket.',
              'Keep 5V, D- and D+ open. No load sharing.',
              'Switch OFF before connecting charger USB-C.'],
      charge='100 mA',source='BAT is the cell rail',plug='JST-PH plug or adapter'),
 dict(code='Anchor-800', number=2, model='Liter 802535', capacity=800,
      board='bq25185 / 6091', part='Adafruit 6091', library='Bq25185_6091',
      pads=['BATT +','BATT -','LOAD +','LOAD -'],ids=['B2','B1','L2','L1'],
      detail='Separate BATT and LOAD sockets on the two-port charger',
      setup=['Use 250 mA only after verifying the pack.',
             'To change 500 mA, cut Rev B front IS trace.',
             'Bridge only the rear 250 mA current jumper.'],
      limits=['Keep VS on 4.2 V. Leave DCIN unused.',
              'LOAD can reach 4.5 V with USB power.',
              'Keep SW1 OFF while USB-C is connected.'],
      charge='250 mA',source='Use LOAD for the radio',plug='JST-PH plug or adapter'),
 dict(code='Anchor-2200', number=3, model='KBT 103450PL', capacity=2200,
      board='V1008', part='V1008', library='V1008',
      pads=['B+','B-','OUT+','OUT-'],ids=['B+','B-','OUT+','OUT-'],
      detail='Small black USB-C board with separate battery and output returns',
      setup=['Board marking is 4.2 V / 1 A. Verify both.',
             'Unpowered, check B+ to OUT+ continuity.',
             'If open or uncertain, stop. Verify pinout.'],
      limits=['Keep B- and OUT- separate. Leave IN+/- open.',
              'OUT follows the cell. No load sharing assumed.',
              'Switch OFF before connecting charger USB-C.'],
      charge='1 A',source='Use OUT for the radio',plug='Matching battery socket'),
]

def schedule(v):
    cp,cn,op,on=v['pads']
    p,m,s,r=v['ids']
    # Harness segments, not board-internal nets. Source, destination, wire purpose.
    return [
    ('W1','BT1','+','A1',p,'Pack +',cp,'Pack positive', 'Red'),
    ('W2','BT1','-','A1',m,'Pack -',cn,'Pack return','Black'),
    ('W3','A1',s,'SW1','1',op,'ON / 1','Feed to switch','Red'),
    ('W4','SW1','2','A2','1','COM / 2','J1 + / lower','Switched positive','Red'),
    ('W5','A1',r,'A2','2',on,'J1 - / upper','Radio return','Black')]

