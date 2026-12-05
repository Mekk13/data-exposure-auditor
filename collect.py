import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from auditor.collect import main, more_main

if "more" in sys.argv:
    more_main()
else:
    main()
