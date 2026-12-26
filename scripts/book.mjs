// The full editable evidence workbook remains available when explicitly requested.
const full=process.argv.includes('--full');
process.argv=process.argv.filter(s=>s!=='--full');
await import(full?'./full.mjs':'./simple.mjs');
