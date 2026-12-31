"""Explicit external frozen corpus; never silently download it."""
import os
from pathlib import Path
def frozen_reference():
    location=os.environ.get("CGRE_LINEAGE_DIR")
    if not location:
        raise FileNotFoundError("CGRE_LINEAGE_DIR_REQUIRED: point at separate lineage archives directory")
    return Path(location).resolve()/"Mosaic_CGRE_0.2.0a1_Integration_Source_R001.zip"
