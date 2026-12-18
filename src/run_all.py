"""Run every scenario, one after the other.   python src/run_all.py"""

import importlib

for name in ["01_base_day", "02_hosting_capacity", "03_solutions",
             "04_electric_cars", "05_energy_community"]:
    importlib.import_module(name).main()
    print()
