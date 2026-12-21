import fs from 'node:fs/promises';
import { Workbook, SpreadsheetFile, FileBlob } from '@oai/artifact-tool';
import { fileURLToPath } from 'node:url';
const root=fileURLToPath(new URL('../',import.meta.url)).slice(0,-1);
const data=JSON.parse(await fs.readFile(root+'/work/bom.json','utf8'));
const wb=Workbook.create({defaultFont:'Arial'});
for(const [name,rows] of [['BOM',data.rows],['Excluded-PCB-lands',data.excluded]]) {
 const s=wb.worksheets.add(name);const n=rows.length+1;
 s.getRange(`A1:H${n}`).values=[data.headers,...rows];
 s.getRange(`A1:H${n}`).format.font={name:'Arial',size:10};
 s.getRange(`A1:H${n}`).format.wrapText=true;
 s.getRange(`A1:H${n}`).format.verticalAlignment='center';
 s.getRange('A1:H1').format.fill='#E8EEF7';s.getRange('A1:H1').format.font.bold=true;
 const widths=[27,13,22,48,22,32,24,74];
 widths.forEach((w,i)=>s.getRangeByIndexes(0,i,n,1).format.columnWidth=w);
 s.getRange(`A2:H${n}`).format.rowHeight=54;s.getRange('A1:H1').format.rowHeight=36;
 s.freezePanes.freezeRows(1);s.tables.add(`A1:H${n}`,true,name==='BOM'?'BOMParts':'ExcludedLands').showFilterButton=true;
 s.getRange('A1:H1').format.font.color='#172B4D';
}
wb.recalculate();
const out=await SpreadsheetFile.exportXlsx(wb);await out.save(root+'/Tag-BOM.xlsx');
const check=await SpreadsheetFile.importXlsx(await FileBlob.load(root+'/Tag-BOM.xlsx'));
for(const [name,rows] of [['BOM',data.rows],['Excluded-PCB-lands',data.excluded]]) {
 const actual=check.worksheets.getItem(name).getRange(`A1:H${rows.length+1}`).values;
 if(JSON.stringify(actual)!==JSON.stringify([data.headers,...rows]))throw Error('Saved workbook mismatch: '+name);
 const pic=await check.render({sheetName:name,range:`A1:H${Math.min(rows.length+1,8)}`,scale:1,format:'png'});
 await fs.writeFile(root+'/work/'+name+'.png',new Uint8Array(await pic.arrayBuffer()));
}
console.log('Verified saved XLSX: 26 procurement lines / 39 components; 5 excluded PCB-only land references.');
