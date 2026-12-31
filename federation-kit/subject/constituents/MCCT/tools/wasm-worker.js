'use strict';
const fs=require('fs');
(async()=>{let m=await WebAssembly.instantiate(fs.readFileSync(process.argv[2]));let req=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));for(let [sym,v] of req){let r=BigInt.asUintN(64,m.instance.exports[sym](...v));process.stdout.write(JSON.stringify([sym,r.toString()])+'\n');}})().catch(e=>{console.error(e);process.exit(1)});
