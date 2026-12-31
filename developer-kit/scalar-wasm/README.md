# R007 native scalar WASM builder

Build the R007 developer kit first. Open Windows PowerShell from this folder and run the following command with your kit and a fresh output path.

```powershell
.\Build-Scalar-Wasm.ps1 -KitDirectory C:\path\to\R007 -OutputDirectory C:\path\to\new-output
```

This generates five Universal UI policy modules from their editable MCCT files. MoMeCom reconstructs the included source adapter through the kit's native partitioner and evaluator. The native MCCT frontend generates SH2. The adapter resolves names and emits the lexical tape and export metadata. The rebuilt W010 admission, W005 lowering, W010 layout and native assembler produce WebAssembly. PowerShell transports the stage bytes. No retained instruction, plan, or module bytes are read as compiler input.

Pass `-InputSource` to compile a single closed scalar MCCT module. This profile admits pure modules with explicit exports and native W010's scalar body and call limits. It covers the five source policies and their admitted scalar edits. Arena, imported provider, pixel, browser renderer and general Wasm profiles have separate requirements. The older hosted post-assembly expanded-code check is outside this bounded use. Compilation supplies no installation or network authority.
