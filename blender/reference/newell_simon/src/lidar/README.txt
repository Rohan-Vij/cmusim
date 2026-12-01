Lidar analysis helpers used for the NSH massing (plain python + numpy, run from this folder):
  python fit.py        robust plane fits per roof slope -> pitch, eave edges, ridge lines
  python vcheck.py w   numpy replica of verify_against_lidar.py on spec.py (roof function only) + worst cells
  python treeness.py   classifies lidar-only cells (tree = raw-point p90-p10 spread > 1.5 m in the cell)
  python stacks.py     points > 1 m above the roof planes, clustered -> rooftop stacks / vents
  python sect.py v <u0> <u1> <v0> <v1> <z0> <z1>   ASCII vertical section (wall faces, eaves)
  python tab.py / dtab.py   point p90 / DSM tables in the grid frame (TH = -15.6)
spec.py mirrors massing.py's roof heights (keep both in sync if you change numbers).
