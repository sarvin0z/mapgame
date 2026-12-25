# Building measurements from the USGS laser scan

These scripts turn the public-domain USGS 3DEP point cloud (survey TX_Pecos_Dallas_B3_2018) into roof heights and plan edges. The results are typed into `blender/campus_forms.py`; the game does not use the scan itself.

- The `.laz` tiles go in `data/raw/lidar/` (git-ignored, about 78 MB).
- Reading them needs the `laz-perf` package, which is not a project dependency. Install it in `<work>/laz`, where `<work>` is any folder outside the repo.
- Run in this order: `lidar.mjs <repo> <work>` (height grid), `heights.mjs` (height of each building), `relief.mjs <repo> <work> <out.png> <names...>` (roof maps), `prof.mjs <work> base,axis,fixed,from,to` (edge positions along a line).
- Buildings finished after 2018 are missing: Student Success Center, Athenaeum, Performance Hall, Davidson, Northside Plus.
