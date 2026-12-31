import hashlib, io, zipfile, struct
HASH='345c4b9aaaef2baa03240bf2732c389c11235dda4b6208811ebe82722445115d'
RECORD='71bcf6876885c104f998d010d59e73b8f325f90435e07c8629e6cca787a9ef9c'
NAMES={'product':'MosaicCalculator.exe','glyphs':'glyph-masks.bin','icon':'mosaic-rainbow-sun.ico'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def payload(files):
 b=files['product'];need(sha(b)==HASH and b[:2]==b'MZ','IMAGE')
 nt=struct.unpack_from('<I',b,60)[0]
 need(b[nt:nt+6]==b'PE\x00\x00\x64\x86' and b[nt+24:nt+26]==b'\x0b\x02' and b[nt+92:nt+94]==b'\x02\x00','ABI')
 with zipfile.ZipFile(io.BytesIO(files['archive'])) as z:
  need(sorted(z.namelist())==sorted(NAMES.values()),'ARCHIVE_MEMBERS')
  for k,n in NAMES.items():
   item=z.getinfo(n)
   need(item.file_size==len(files[k]) and z.read(item)==files[k],'ARCHIVE.'+k)
