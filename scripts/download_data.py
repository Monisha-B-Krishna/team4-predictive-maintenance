"""Download NASA C-MAPSS into data/raw/CMAPSSData/. Owner: Navaneeth.

TODO (Navaneeth):
  1. Pick a source and write it here: the NASA Prognostics Data Repository
     ("Turbofan Engine Degradation Simulation Data Set") or a Kaggle mirror.
  2. Download the zip, unzip so these exist:
       data/raw/CMAPSSData/train_FD001.txt ... train_FD004.txt
       data/raw/CMAPSSData/test_FD001.txt  ... test_FD004.txt
       data/raw/CMAPSSData/RUL_FD001.txt   ... RUL_FD004.txt
  3. Print each file's size and line count.
If downloading in code is awkward, document the manual download steps in the README instead.
Then replace data/sample/ (currently SYNTHETIC) with the first 5 real engines of FD001.
"""
