import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from auditor.label_sheet import cnp_main, main, targeted_main

if "targeted" in sys.argv:
    targeted_main()
elif "cnp" in sys.argv:
    cnp_main()
else:
    main()
