const fs=require('fs'); const [wasm,request]=process.argv.slice(2);
const inp=JSON.parse(fs.readFileSync(request,'utf8'));
(async()=>{
 const mod=await WebAssembly.compile(fs.readFileSync(wasm));
 if(WebAssembly.Module.imports(mod).length) throw Error('unexpected imports');
 const {exports:e}=await WebAssembly.instantiate(mod,{});
 const a=(Number(e.__heap_base.value)+3)&~3, b=a+4*(inp.input_words+1);
 const end=b+4*(inp.output_words+1); if(end>e.memory.buffer.byteLength)e.memory.grow(Math.ceil((end-e.memory.buffer.byteLength)/65536));
 let words=new Uint32Array(e.memory.buffer), ans=[];
 for(const v of inp.rows){words.set(v,a/4);words.fill(0xdeadbeef,b/4,b/4+inp.output_words);let s=e.mcct_entry(a,inp.input_words,b,inp.output_words);ans.push([s,Array.from(words.slice(b/4,b/4+inp.output_words))]);}
 console.log(JSON.stringify(ans));
})().catch(e=>{console.error(e);process.exit(2)});
