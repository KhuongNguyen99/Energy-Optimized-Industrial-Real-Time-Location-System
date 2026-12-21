import fs from 'node:fs/promises';
import {Workbook,SpreadsheetFile,FileBlob} from '@oai/artifact-tool';
import { fileURLToPath } from 'node:url';
const root=fileURLToPath(new URL('./',import.meta.url)).slice(0,-1);
const data=JSON.parse(await fs.readFile(`${root}/checks/bom.json`,'utf8'));
const workbook=Workbook.create({defaultFont:'Helvetica Neue'});
const sheet=workbook.worksheets.add('BOM');
const values=[data.header,...data.rows];
sheet.getRange('A1').write(values);
sheet.getRange('A1:J12').format.font={name:'Helvetica Neue',size:10};
sheet.getRange('A1:J1').format={fill:'#E7EEF4',font:{bold:true,color:'#18334B'},wrapText:true};
sheet.getRange('A1:J12').format.verticalAlignment='center';
sheet.getRange('A1:J12').format.wrapText=true;
sheet.getRange('A1:J1').format.rowHeight=32;
sheet.getRange('A2:J12').format.rowHeight=48;
for(const [col,width] of Object.entries({A:7,B:12,C:34,D:16,E:28,F:44,G:25,H:18,I:9,J:56})) sheet.getRange(`${col}1:${col}12`).format.columnWidth=width;
sheet.getRange('A2:B12').format.numberFormat='0';
sheet.getRange('A2:B12').format.horizontalAlignment='right';
sheet.tables.add('A1:J12',true,'AssemblyBOM').showFilterButton=true;
sheet.freezePanes.freezeRows(1);
const notes=workbook.worksheets.add('Quote scope');
notes.getRange('A1:B10').values=[
 ['Item','Requirement'],
 ['Status','RFQ ONLY. No production release or purchase authorization.'],
 ['Quantity',5],
 ['Assembly','21 fitted parts per PCB. 13 SMT and 8 THT. All components on top.'],
 ['Socket mapping','Six aliases in this BOM replace M1/M2 module entries. Use anchor_map.pdf and anchor_pins.csv.'],
 ['Excluded','Olimex ESP32-POE-ISO, Qorvo QM33120WDK1/QM33120WEVB/JL359, male module plugs, standoffs, screws and cables.'],
 ['Unfitted features','TP1-TP7 are empty plated test holes. H1-H4 are bare mounting holes. No test pins or hardware to buy.'],
 ['Fit release hold','Physical module, socket, tail-length and mechanical fit checks remain required before any fabrication release.'],
 ['Part substitutions','Quote the listed MPNs. Obtain approval for any proposed substitution.'],
 ['Source','R3 BOM.csv and Assembly-BOM.csv, reconciled to native KiCad geometry on 2026-12-20. RFQ copy adds mask openings to 67 THT pads.']
];
notes.getRange('A1:B10').format.font={name:'Helvetica Neue',size:10};
notes.getRange('A1:B10').format.wrapText=true;
notes.getRange('A1:B10').format.verticalAlignment='center';
notes.getRange('A1:A10').format.columnWidth=24;
notes.getRange('B1:B10').format.columnWidth=110;
notes.getRange('A1:B1').format.fill='#E7EEF4';
notes.getRange('A1:B1').format.font.bold=true;
notes.getRange('A1:B10').format.rowHeight=34;
notes.getRange('B3').format.numberFormat='0';
workbook.recalculate();
const output=await SpreadsheetFile.exportXlsx(workbook);
await output.save(`${root}/assembly/anchor_bom.xlsx`);
const reopened=await SpreadsheetFile.importXlsx(await FileBlob.load(`${root}/assembly/anchor_bom.xlsx`));
const rows=reopened.worksheets.getItem('BOM').getRange('A1:J12').values;
const normalized=a=>a.map(r=>r.map(v=>v===null?'':v));
if(JSON.stringify(normalized(rows))!==JSON.stringify(values)) {console.log(JSON.stringify(rows));throw new Error('Saved XLSX BOM differs from source rows');}
const inspect=await reopened.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!',options:{useRegex:true,maxResults:20}});
await fs.writeFile(`${root}/checks/bom_check.txt`,inspect.ndjson+'\nVerified 11 MPN rows and exact saved values.\n');
const preview=await workbook.render({sheetName:'BOM',range:'A1:J12',scale:1,format:'png'});
await fs.writeFile(`${root}/checks/bom.png`,new Uint8Array(await preview.arrayBuffer()));
console.log('Created and reopened 11-row BOM XLSX.');
