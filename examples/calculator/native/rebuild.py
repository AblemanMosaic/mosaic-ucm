from pathlib import Path
import hashlib,subprocess,sys,tempfile,json
base=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def build(out,law):
    if not __debug__:raise RuntimeError('enable verification')
    S=base/'inputs'
    out.mkdir(parents=True,exist_ok=True)
    H=out/'hosted';H.mkdir(exist_ok=True)
    def generate(tool,output,*inputs):
        b=subprocess.run([str(tool)],input=b''.join(x.read_bytes() for x in inputs),capture_output=True,check=True,timeout=120).stdout
        assert b
        output.write_bytes(b)
    boot=S/'MosaicCompiler-7548794.exe';kit=S/'MosaicCompiler-R014.exe'
    assert sha(boot.read_bytes())=='3e86d079d8276e23975114234cc70393b5b2e45940ca9adb7118b5ebbd96aeb3'
    assert sha(kit.read_bytes())=='5b760bd1e4c6b07352c6a15867fc8b2e06ab1994e0a87571b71459febb6ab423'
    for n in ('constructor','bind','archive','hostcompose'):
        generate(boot,out/(n+'.exe'),S/(n+'.hlir'))
    generate(kit,out/'hosted.exe',S/'win64-compiler.hlir')
    generate(out/'constructor.exe',out/'division.hlir',S/(law+'.json'))
    generate(out/'bind.exe',out/'shared.hlir',out/'division.hlir',S/'shared.template.hlir')
    generate(out/'hostcompose.exe',out/'hosted.hlir',S/'hosted.overlay',out/'shared.hlir')
    generate(out/'hosted.exe',H/'MosaicCalculator.exe',out/'hosted.hlir')
    for n in ['glyph-masks.bin','mosaic-rainbow-sun.ico']:(H/n).write_bytes((S/n).read_bytes())
    generate(out/'archive.exe',H/'Hosted.zip',S/'hosted.files',H/'MosaicCalculator.exe',H/'glyph-masks.bin',H/'mosaic-rainbow-sun.ico')
    return {p.relative_to(out).as_posix():sha(p.read_bytes()) for p in sorted(out.rglob('*')) if p.is_file()}
if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with tempfile.TemporaryDirectory() as tmp:
        for phase,law in [('build','original'),('changed','changed'),('restored','original')]:
            result=build(Path(tmp)/phase,law)
            assert result==json.loads((base/'outputs.json').read_bytes())[phase]
            print(phase,'PASS',result['hosted/MosaicCalculator.exe'])
