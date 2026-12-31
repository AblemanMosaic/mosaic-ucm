import hashlib, io, zipfile, struct
HASH='e7734869f41ab22171cc9bb6594418b76fafbab88e38f108845fb0f85e1d9fef'
RECORD='6dffba1d3efd02c3fafa6fcbee33491a4dbbf9e1cea1df7d2b4f6bdfdd31e5a1'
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
